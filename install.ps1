<#
.SYNOPSIS
    Scargox one-command installer for Windows x86_64. By Vihan Labs.

.DESCRIPTION
    DRAFT: not published yet. After a maintainer publishes the
    release zip + this script, the one-command form is:

        irm https://raw.githubusercontent.com/vihan-giri/scargox/main/install.ps1 | iex

    Options with irm|iex go through environment variables, e.g.:
        $env:SCARGOX_VERSION = '5.0'; irm <url> | iex
    Or download the script and run it with parameters:
        powershell -ExecutionPolicy Bypass -File .\install.ps1 -DryRun

    What it does, and nothing else:
      1. refuses non-Windows and non-x86_64 machines (Windows ARM64
         has no native host build; x86_64 emulation is untested and
         is not claimed),
      2. downloads scargox-<version>-windows-x86_64.zip AND its
         .sha256, and FAILS CLOSED if the checksum is missing or
         mismatched (the build is unsigned; sha256 is the anchor),
      3. checks zip entries for zip-slip paths, checks the compiler
         is a PE32+ x86_64 binary by header bytes, and checks the
         release manifest agrees,
      4. installs per-user, no admin:
             %LOCALAPPDATA%\Programs\Scargox\scargox.exe
             %LOCALAPPDATA%\Programs\Scargox\libraries\   (beside the
             binary, which is how the compiler finds them)
         and appends that folder to the USER Path (machine Path is
         never touched, existing %VAR% entries preserved verbatim),
      5. smoke-tests: scargox --version plus a hello program that
         imports a standard library. A failed smoke test exits
         non-zero and says so.

    HONEST STATUS: the Windows x86_64 compiler host is proven on
    real Windows (os-equal run #11, 2026-12-29, commit 1f0782d:
    version, hello, Score is 95, run, website serve + curl). A new
    build from a newer tree still wants a clean-Windows smoke test
    before announcement.

    UNSIGNED-BUILD WARNING: not Authenticode-signed (free route, no
    code-signing certificate yet), so Windows will warn:
      * SmartScreen: "Windows protected your PC" -> More info ->
        Run anyway. Every new unsigned release re-triggers this.
      * Smart App Control (some Windows 11 installs) can block
        unsigned binaries outright with NO Run-anyway button. Do
        NOT disable it for Scargox; that is a known limitation of
        the unsigned route.
      * Defender false positives are possible for a compiler that
        writes and runs native code; the published sha256 is how
        you check the file you got is the file that was released.
      * Execution policy: use the per-process -ExecutionPolicy
        Bypass shown above; never set a machine-wide Unrestricted.

.PARAMETER Version
    Release version. Default: $env:SCARGOX_VERSION or 5.0.

.PARAMETER BaseUrl
    Release base: https URL, file:// URL, or local folder.
    Default: $env:SCARGOX_RELEASE_BASE or the GitHub Releases URL.

.PARAMETER InstallDir
    Default: %LOCALAPPDATA%\Programs\Scargox.

.PARAMETER NoPathUpdate
    Do not edit the user Path; print the manual step instead.

.PARAMETER NoSmoke
    Skip the --version + hello smoke test.

.PARAMETER DryRun
    Print the plan; download and install nothing.
#>
[CmdletBinding()]
param(
    [string]$Version,
    [string]$BaseUrl,
    [string]$InstallDir,
    [switch]$NoPathUpdate,
    [switch]$NoSmoke,
    [switch]$DryRun
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$prog = 'install.ps1'

function Fail([string]$Message) {
    Write-Host "$prog`: error: $Message" -ForegroundColor Red
    exit 1
}

if (-not $Version) { $Version = $env:SCARGOX_VERSION }
if (-not $Version) { $Version = '5.0' }
$Version = $Version -replace '^[vV]', ''
if ($Version -notmatch '^[A-Za-z0-9][A-Za-z0-9._-]*$' -or $Version -match '\.\.') {
    Fail "invalid version '$Version'"
}
if (-not $BaseUrl) { $BaseUrl = $env:SCARGOX_RELEASE_BASE }
if (-not $BaseUrl) {
    $BaseUrl = "https://github.com/vihan-giri/scargox/releases/download/v$Version"
}
$BaseUrl = $BaseUrl.TrimEnd('/', '\')

# --- platform gate ---------------------------------------------------------
if ($env:OS -ne 'Windows_NT') {
    Fail 'this installer is for Windows (Linux/macOS/Termux: install.sh)'
}
$arch = $env:PROCESSOR_ARCHITECTURE
if ($arch -ne 'AMD64') {
    Fail "this release is Windows x86_64 but this PC reports PROCESSOR_ARCHITECTURE=$arch. Windows ARM64 has no native Scargox host build yet and emulation is untested, so nothing was installed."
}
$platform = 'windows-x86_64'
$archive = "scargox-$Version-$platform.zip"

if (-not $InstallDir) {
    if (-not $env:LOCALAPPDATA) { Fail 'LOCALAPPDATA is not set; pass -InstallDir explicitly' }
    $InstallDir = Join-Path $env:LOCALAPPDATA 'Programs\Scargox'
}
$InstallDir = [IO.Path]::GetFullPath($InstallDir).TrimEnd('\')
$driveRoot = [IO.Path]::GetPathRoot($InstallDir).TrimEnd('\')
foreach ($bad in @($driveRoot, $env:LOCALAPPDATA, $env:USERPROFILE,
                   $env:SystemRoot, $env:ProgramFiles, ${env:ProgramFiles(x86)})) {
    if ($bad -and $InstallDir -ieq $bad.TrimEnd('\')) {
        Fail "refusing unsafe -InstallDir: $InstallDir (use e.g. %LOCALAPPDATA%\Programs\Scargox)"
    }
}

Write-Host "Scargox $Version installer (by Vihan Labs)"
Write-Host "  platform : $platform (compiler host proven on real Windows, os-equal run #11, 2026-12-29, 1f0782d)"
Write-Host "  archive  : $archive"
Write-Host "  from     : $BaseUrl/$archive"
Write-Host "  install  : $InstallDir"
Write-Host '  signed   : unsigned; SmartScreen will warn; sha256 verification is mandatory'
if ($DryRun) {
    Write-Host 'dry-run complete; nothing downloaded or installed.'
    exit 0
}

$workDir = Join-Path ([IO.Path]::GetTempPath()) ("scargox-install-" + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $workDir | Out-Null
try {
    # --- fetch archive + checksum (fail closed) ---------------------------
    function Fetch([string]$Name, [string]$Dest) {
        if ($BaseUrl -match '^https?://') {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -Uri "$BaseUrl/$Name" -OutFile $Dest -UseBasicParsing
        } elseif ($BaseUrl -match '^file://') {
            $src = Join-Path ($BaseUrl -replace '^file://', '') $Name
            if (-not (Test-Path -LiteralPath $src -PathType Leaf)) { Fail "not found: $src" }
            Copy-Item -LiteralPath $src -Destination $Dest
        } else {
            $src = Join-Path $BaseUrl $Name
            if (-not (Test-Path -LiteralPath $src -PathType Leaf)) { Fail "not found: $src" }
            Copy-Item -LiteralPath $src -Destination $Dest
        }
    }

    $zipPath = Join-Path $workDir $archive
    Write-Host "Downloading $archive ..."
    try { Fetch $archive $zipPath }
    catch { Fail "download failed: $BaseUrl/$archive (is the release published yet?) $($_.Exception.Message)" }
    try { Fetch "$archive.sha256" "$zipPath.sha256" }
    catch { Fail "checksum file $archive.sha256 missing; refusing an unverifiable unsigned download" }

    $expected = ((Get-Content -LiteralPath "$zipPath.sha256" -Raw).Trim() -split '\s+')[0].ToLower()
    if ($expected -notmatch '^[0-9a-f]{64}$') { Fail 'checksum file is not a sha256 digest; refusing' }
    $actual = (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash.ToLower()
    if ($actual -ne $expected) {
        Fail "sha256 mismatch for $archive`: expected $expected, got $actual -- do not install this file"
    }
    Write-Host "sha256 verified: $actual"

    # --- zip-slip guard, then extract --------------------------------------
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead($zipPath)
    try {
        foreach ($entry in $zip.Entries) {
            $name = $entry.FullName.Replace('\', '/')
            if ($name.StartsWith('/') -or $name -match '^[A-Za-z]:' -or
                $name -eq '..' -or $name.StartsWith('../') -or
                $name.Contains('/../') -or $name.EndsWith('/..')) {
                Fail "unsafe zip entry: $($entry.FullName); refusing to extract"
            }
        }
    } finally { $zip.Dispose() }

    $extractDir = Join-Path $workDir 'extract'
    [IO.Compression.ZipFile]::ExtractToDirectory($zipPath, $extractDir)
    if (Test-Path (Join-Path $extractDir 'scargox.exe')) {
        $Source = $extractDir
    } else {
        $tops = @(Get-ChildItem -LiteralPath $extractDir -Directory)
        if ($tops.Count -ne 1) { Fail "zip does not contain a single scargox-$Version-$platform\ folder" }
        $Source = $tops[0].FullName
    }

    $exe = Join-Path $Source 'scargox.exe'
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) {
        Fail "not a Scargox release tree (missing scargox.exe): $Source"
    }
    if ((Get-Item -LiteralPath $exe).Length -eq 0) { Fail "compiler binary is empty: $exe" }
    $libDir = Join-Path $Source 'libraries'
    if (-not (Test-Path -LiteralPath $libDir -PathType Container)) {
        Fail "not a Scargox release tree (missing libraries\): $Source"
    }
    $libCount = @(Get-ChildItem -LiteralPath $libDir -Filter '*.scargox' -File).Count
    if ($libCount -eq 0) { Fail "libraries\ has no top-level .scargox files: $libDir" }

    # PE header check (read only; the smoke test is what runs it).
    $bytes = [IO.File]::ReadAllBytes($exe)
    if ($bytes.Length -lt 64) { Fail "compiler binary too small: $exe" }
    if ($bytes[0] -eq 0x7F -and $bytes[1] -eq 0x45 -and $bytes[2] -eq 0x4C -and $bytes[3] -eq 0x46) {
        Fail "$exe is a Linux ELF binary, not a Windows compiler; refusing"
    }
    if (-not ($bytes[0] -eq 0x4D -and $bytes[1] -eq 0x5A)) {
        Fail "$exe has no MZ header; not a Windows PE binary, refusing"
    }
    $peOff = [BitConverter]::ToUInt32($bytes, 0x3C)
    if ($peOff + 6 -gt $bytes.Length -or
        -not ($bytes[$peOff] -eq 0x50 -and $bytes[$peOff + 1] -eq 0x45 -and
              $bytes[$peOff + 2] -eq 0 -and $bytes[$peOff + 3] -eq 0)) {
        Fail "$exe has no PE signature; refusing"
    }
    $machine = [BitConverter]::ToUInt16($bytes, $peOff + 4)
    if ($machine -ne 0x8664) {
        Fail ("$exe PE machine is 0x{0:X4}, want 0x8664 (x86_64); refusing" -f $machine)
    }

    $relManifest = Join-Path $Source 'RELEASE-MANIFEST.txt'
    if (Test-Path -LiteralPath $relManifest) {
        foreach ($line in Get-Content -LiteralPath $relManifest) {
            if ($line -match '^host-platform=(.+)$' -and $Matches[1].Trim() -ne $platform) {
                Fail "release is for $($Matches[1].Trim()) but this PC is $platform"
            }
            if ($line -match '^version=(.+)$' -and $Matches[1].Trim() -ne $Version) {
                Fail "release version $($Matches[1].Trim()) does not match requested $Version"
            }
        }
    }

    if ((Test-Path -LiteralPath $InstallDir) -and
        -not (Test-Path -LiteralPath (Join-Path $InstallDir 'INSTALL-MANIFEST.txt'))) {
        Fail "$InstallDir already exists and has no INSTALL-MANIFEST.txt; refusing to overwrite a folder this installer did not create"
    }

    # --- staged copy, then swap (with rollback) ------------------------------
    $parentDir = Split-Path -Parent $InstallDir
    New-Item -ItemType Directory -Force -Path $parentDir | Out-Null
    $tmpDir = "$InstallDir.tmp.$PID"
    $oldDir = "$InstallDir.old.$PID"
    foreach ($d in @($tmpDir, $oldDir)) {
        if (Test-Path -LiteralPath $d) { Remove-Item -LiteralPath $d -Recurse -Force }
    }
    New-Item -ItemType Directory -Path $tmpDir | Out-Null
    Copy-Item -LiteralPath $exe -Destination (Join-Path $tmpDir 'scargox.exe')
    Copy-Item -LiteralPath $libDir -Destination (Join-Path $tmpDir 'libraries') -Recurse
    foreach ($item in @('examples', 'packaging')) {
        $p = Join-Path $Source $item
        if (Test-Path -LiteralPath $p) { Copy-Item -LiteralPath $p -Destination (Join-Path $tmpDir $item) -Recurse }
    }
    foreach ($f in @('README.md', 'LEARN-IN-1-DAY.md', 'LICENSE-MIT',
                     'LICENSE-APACHE', 'RELEASE-MANIFEST.txt', 'SHA256SUMS',
                     'ONE-COMMAND-INSTALL.md')) {
        $p = Join-Path $Source $f
        if (Test-Path -LiteralPath $p) { Copy-Item -LiteralPath $p -Destination (Join-Path $tmpDir $f) }
    }
    $compilerSha = (Get-FileHash -LiteralPath (Join-Path $tmpDir 'scargox.exe') -Algorithm SHA256).Hash.ToLower()
    $manifest = @(
        'name=scargox'
        "version=$Version"
        "host-platform=$platform"
        "prefix=$InstallDir"
        'compiler=scargox.exe'
        "compiler-sha256=$compilerSha"
        "archive=$archive"
        "archive-sha256=$actual"
        "libraries-top-level=$libCount"
        'signed=unsigned'
        "path-entry=$InstallDir"
        'installed-by=install.ps1'
    )
    [IO.File]::WriteAllLines((Join-Path $tmpDir 'INSTALL-MANIFEST.txt'), $manifest)

    $hadOld = Test-Path -LiteralPath $InstallDir
    try {
        if ($hadOld) { Move-Item -LiteralPath $InstallDir -Destination $oldDir }
        Move-Item -LiteralPath $tmpDir -Destination $InstallDir
    } catch {
        if (-not (Test-Path -LiteralPath $InstallDir) -and (Test-Path -LiteralPath $oldDir)) {
            Move-Item -LiteralPath $oldDir -Destination $InstallDir
        }
        throw
    }
    if (Test-Path -LiteralPath $oldDir) { Remove-Item -LiteralPath $oldDir -Recurse -Force }

    # Mark of the Web: unblock only what we installed, after hash check.
    Get-ChildItem -LiteralPath $InstallDir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue

    try {
        $sig = Get-AuthenticodeSignature -LiteralPath (Join-Path $InstallDir 'scargox.exe')
        Write-Host "Authenticode: $($sig.Status) (unsigned is expected for this free build)"
    } catch {
        Write-Host 'Authenticode: could not check; treat this build as unsigned'
    }
    Write-Host ''
    Write-Host "Installed Scargox $Version ($platform) to $InstallDir"
    Write-Host "Unsigned build: SmartScreen 'Windows protected your PC' -> More info ->"
    Write-Host 'Run anyway on first run is expected. Smart App Control may block it'
    Write-Host 'outright with no Run-anyway button; do not disable it for Scargox.'

    # --- user Path (raw HKCU value; %VAR% preserved verbatim) ----------------
    if ($NoPathUpdate) {
        Write-Host ''
        Write-Host 'Path not touched. Add this folder to your user Path manually:'
        Write-Host "  $InstallDir"
    } else {
        $envKey = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
        try {
            $raw = [string]$envKey.GetValue('Path', '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
            $entries = @($raw -split ';' | Where-Object { $_ -ne '' })
            $already = $false
            foreach ($e in $entries) {
                if ($e.TrimEnd('\') -ieq $InstallDir) { $already = $true }
            }
            if ($already) {
                Write-Host ''
                Write-Host "User Path already contains $InstallDir; leaving it unchanged."
            } else {
                $newPath = if ($raw) { $raw.TrimEnd(';') + ';' + $InstallDir } else { $InstallDir }
                if ($newPath.Length -gt 2047) {
                    Fail "user Path would grow to $($newPath.Length) chars (>2047); not editing it. Add $InstallDir manually. Scargox itself is installed."
                }
                $envKey.SetValue('Path', $newPath, [Microsoft.Win32.RegistryValueKind]::ExpandString)
                Write-Host ''
                Write-Host "Added $InstallDir to your user Path (machine Path untouched)."
                try {
                    Add-Type -Namespace ScargoxWin -Name Native -MemberDefinition @'
[DllImport("user32.dll", CharSet = CharSet.Auto, SetLastError = true)]
public static extern IntPtr SendMessageTimeout(IntPtr hWnd, uint Msg, UIntPtr wParam, string lParam, uint fuFlags, uint uTimeout, out UIntPtr lpdwResult);
'@
                    $result = [UIntPtr]::Zero
                    [void][ScargoxWin.Native]::SendMessageTimeout(
                        [IntPtr]0xFFFF, 0x001A, [UIntPtr]::Zero, 'Environment', 2, 5000, [ref]$result)
                } catch { }
            }
        } finally { $envKey.Close() }
        Write-Host 'Open a NEW terminal so the Path change applies.'
    }

    # --- smoke test -------------------------------------------------------------
    if ($NoSmoke) {
        Write-Host 'Smoke test skipped (-NoSmoke). Verify yourself: scargox --version'
        exit 0
    }
    $installedExe = Join-Path $InstallDir 'scargox.exe'
    Write-Host "Smoke test: $installedExe --version"
    $versionOut = & $installedExe --version 2>&1
    if ($LASTEXITCODE -ne 0) {
        Fail "installed compiler failed --version (exit $LASTEXITCODE): $versionOut. On Windows this can be SmartScreen/Smart App Control; see the unsigned-build warning above."
    }
    Write-Host "  $versionOut"
    $smokeSrc = Join-Path $workDir 'hello.scargox'
    [IO.File]::WriteAllLines($smokeSrc, @(
        'import "math"'
        'print("Hello from Scargox!")'
        'print(clamp(150, 0, 100))'
    ))
    Write-Host 'Smoke test: hello + library import'
    Push-Location $workDir
    try { $smokeOut = & $installedExe run $smokeSrc 2>&1 }
    finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) {
        Fail "hello/library smoke test failed (exit $LASTEXITCODE): $smokeOut"
    }
    $smokeText = ($smokeOut | Out-String)
    Write-Host $smokeText
    if ($smokeText -notmatch 'Hello from Scargox!' -or $smokeText -notmatch '100') {
        Fail 'smoke test output was unexpected (see above); install is NOT verified'
    }
    Write-Host "Scargox $Version is installed and smoke-verified on $platform."
    Write-Host 'Try:  scargox --help        (new terminal, so Path is fresh)'
    Write-Host "Uninstall: powershell -ExecutionPolicy Bypass -File `"$InstallDir\packaging\uninstall.ps1`""
} finally {
    if (Test-Path -LiteralPath $workDir) {
        Remove-Item -LiteralPath $workDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
