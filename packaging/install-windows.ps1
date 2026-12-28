<#
.SYNOPSIS
    Install Scargox (Windows x86_64 compiler host) for the current user.

.DESCRIPTION
    Installs a Windows release zip (or an already-extracted one):
        scargox-<version>-windows-x86_64.zip
        scargox-<version>-windows-x86_64.zip.sha256

    No admin rights, no network, nothing downloaded, and the
    compiler binary is never executed by this script. The zip is
    hash-verified before extraction (explicit -Sha256 or a sibling
    .zip.sha256) and checked for zip-slip paths.

    Installed layout (per-user; binary and libraries stay together,
    which is how the compiler finds its standard libraries):
        %LOCALAPPDATA%\Programs\Scargox\scargox.exe
        %LOCALAPPDATA%\Programs\Scargox\libraries\
        %LOCALAPPDATA%\Programs\Scargox\examples\        (if present)
        %LOCALAPPDATA%\Programs\Scargox\packaging\
        %LOCALAPPDATA%\Programs\Scargox\INSTALL-MANIFEST.txt
    The install folder is appended to the current user's PATH
    (HKCU\Environment, never the machine PATH), preserving existing
    entries and unexpanded %VAR% references verbatim. Open a new
    terminal afterwards. Build cache (not created here):
        %LOCALAPPDATA%\Scargox\Cache   (SCARGOX_CACHE overrides)

    HONEST STATUS: this installer is real, but it can only install
    a Windows host build -- scargox.exe must be a Windows PE x86_64
    binary. If the tree contains the Linux ELF instead, this script
    refuses. Do not call Windows "supported" until a clean-Windows
    install + hello + library-import test has been recorded.

    UNSIGNED-BUILD WARNING: this build is NOT Authenticode-signed
    (free route; no code-signing certificate yet), so Windows will
    warn. That is expected -- verify the release sha256 first, then:
      * Execution policy: run this script with the per-process
        -ExecutionPolicy Bypass shown in the examples. Do NOT set
        a machine-wide Unrestricted policy.
      * Mark of the Web: this script unblocks the files it installs
        after hash verification.
      * SmartScreen: "Windows protected your PC" -> More info ->
        Run anyway. Every new unsigned release re-triggers this.
      * Smart App Control (some Windows 11 installs) can block
        unsigned binaries outright with NO "Run anyway" button.
        The only fixes are a signed build or disabling Smart App
        Control, which is effectively irreversible without a reset;
        this script will never tell you to disable it. If Smart
        App Control blocks Scargox, that is a known limitation of
        the unsigned route -- report it, do not weaken your PC.
      * Defender false positives are possible for a compiler that
        writes and runs native code; the published sha256 is how
        you check the file you got is the file that was released.

.PARAMETER ZipPath
    Path to scargox-<version>-windows-x86_64.zip.

.PARAMETER Source
    Path to an already-extracted release folder (contains
    scargox.exe and libraries\). Mutually exclusive with -ZipPath.
    If neither is given, the parent folder of packaging\ is used
    when it looks like a release tree; otherwise a single
    windows-x86_64 zip next to this script or in the current
    folder is used.

.PARAMETER InstallDir
    Install folder. Default: %LOCALAPPDATA%\Programs\Scargox.
    Alias: -Prefix.

.PARAMETER Sha256
    Expected sha256 (hex) of -ZipPath, verified before extraction.
    A sibling <zip>.sha256 file is verified automatically if this
    is not given.

.PARAMETER DryRun
    Validate inputs (platform, hash, zip entries, tree) and print
    the plan. Installs nothing and does not touch PATH.

.PARAMETER NoPathUpdate
    Do not edit the user PATH; print the manual step instead.

.PARAMETER Force
    Reinstall over an existing folder even if it has no
    INSTALL-MANIFEST.txt. Use only if you are sure it is Scargox.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\packaging\install-windows.ps1 -ZipPath .\scargox-0.1.0-windows-x86_64.zip

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\packaging\install-windows.ps1 -ZipPath .\scargox-0.1.0-windows-x86_64.zip -DryRun
#>
[CmdletBinding()]
param(
    [string]$ZipPath,
    [string]$Source,
    [Alias('Prefix')]
    [string]$InstallDir,
    [string]$Sha256,
    [switch]$DryRun,
    [switch]$NoPathUpdate,
    [switch]$Force
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$prog = 'install-windows.ps1'

function Fail([string]$Message) {
    Write-Host "$prog`: error: $Message" -ForegroundColor Red
    exit 1
}

# --- platform gate ---------------------------------------------------
if ($env:OS -ne 'Windows_NT') {
    Fail "this installer is for Windows (Linux: packaging/install.sh; macOS: packaging/install-macos.sh)"
}
$arch = $env:PROCESSOR_ARCHITECTURE
if ($arch -ne 'AMD64') {
    Fail "this release is Windows x86_64 but this PC reports PROCESSOR_ARCHITECTURE=$arch; refusing to install a binary that may not run natively"
}
$platform = 'windows-x86_64'

if ($ZipPath -and $Source) { Fail "-ZipPath and -Source are mutually exclusive" }
if (-not $InstallDir) {
    if (-not $env:LOCALAPPDATA) { Fail "LOCALAPPDATA is not set; pass -InstallDir explicitly" }
    $InstallDir = Join-Path $env:LOCALAPPDATA 'Programs\Scargox'
}
$InstallDir = [IO.Path]::GetFullPath($InstallDir).TrimEnd('\')
# Refuse roots and system folders: this script replaces the install
# folder's contents, so it must never point at something shared.
$driveRoot = [IO.Path]::GetPathRoot($InstallDir).TrimEnd('\')
foreach ($bad in @($driveRoot, $env:LOCALAPPDATA, $env:USERPROFILE,
                   $env:SystemRoot, $env:ProgramFiles, ${env:ProgramFiles(x86)})) {
    if ($bad -and $InstallDir -ieq $bad.TrimEnd('\')) {
        Fail "refusing unsafe -InstallDir: $InstallDir (use e.g. %LOCALAPPDATA%\Programs\Scargox)"
    }
}

# --- locate the release tree -----------------------------------------
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$workDir = $null
try {
    if (-not $ZipPath -and -not $Source) {
        $parent = Split-Path -Parent $scriptDir
        if ((Test-Path (Join-Path $parent 'scargox.exe')) -and
            (Test-Path (Join-Path $parent 'libraries'))) {
            $Source = $parent
        } else {
            $cands = @()
            foreach ($dir in @((Split-Path -Parent $scriptDir), $scriptDir, (Get-Location).Path)) {
                if ($dir) {
                    $cands += @(Get-ChildItem -Path $dir -Filter 'scargox-*-windows-x86_64.zip' -File -ErrorAction SilentlyContinue)
                }
            }
            $cands = @($cands | Sort-Object FullName -Unique)
            if ($cands.Count -eq 1) { $ZipPath = $cands[0].FullName }
            elseif ($cands.Count -gt 1) { Fail "multiple windows-x86_64 zips found; pass -ZipPath explicitly" }
            else { Fail "no release tree or windows-x86_64 zip found; pass -ZipPath FILE or -Source DIR" }
        }
    }

    if ($ZipPath) {
        if (-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)) { Fail "zip not found: $ZipPath" }
        $ZipPath = [IO.Path]::GetFullPath($ZipPath)
        # Hash BEFORE extraction: explicit -Sha256 wins, else sibling.
        $expected = $Sha256
        if (-not $expected -and (Test-Path -LiteralPath "$ZipPath.sha256")) {
            $expected = ((Get-Content -LiteralPath "$ZipPath.sha256" -Raw).Trim() -split '\s+')[0]
        }
        $actual = (Get-FileHash -LiteralPath $ZipPath -Algorithm SHA256).Hash.ToLower()
        if ($expected) {
            if ($actual -ne $expected.ToLower()) {
                Fail "sha256 mismatch for $ZipPath`: expected $($expected.ToLower()), got $actual -- do not install this file"
            }
            Write-Host "sha256 verified: $actual"
        } else {
            Write-Host "WARNING: no -Sha256 and no $ZipPath.sha256; cannot verify this unsigned download." -ForegroundColor Yellow
            Write-Host "         Its sha256 is $actual -- compare it with the release page before continuing." -ForegroundColor Yellow
        }
        # Zip-slip guard on every entry before extracting anything.
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $zip = [IO.Compression.ZipFile]::OpenRead($ZipPath)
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
        $workDir = Join-Path ([IO.Path]::GetTempPath()) ("scargox-install-" + [Guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $workDir | Out-Null
        [IO.Compression.ZipFile]::ExtractToDirectory($ZipPath, $workDir)
        # Accept one top folder (the release shape) or a flat tree.
        if (Test-Path (Join-Path $workDir 'scargox.exe')) {
            $Source = $workDir
        } else {
            $tops = @(Get-ChildItem -LiteralPath $workDir -Directory)
            if ($tops.Count -ne 1) { Fail "zip does not contain a single scargox-<version>-windows-x86_64\ folder" }
            $Source = $tops[0].FullName
        }
    }

    $Source = [IO.Path]::GetFullPath($Source).TrimEnd('\')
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

    # PE magic + machine check (header read only, never executed).
    $bytes = [IO.File]::ReadAllBytes($exe)
    if ($bytes.Length -lt 64) { Fail "compiler binary too small: $exe" }
    if ($bytes[0] -eq 0x7F -and $bytes[1] -eq 0x45 -and $bytes[2] -eq 0x4C -and $bytes[3] -eq 0x46) {
        Fail "$exe is a Linux ELF binary, not a Windows compiler; refusing to fake a Windows install"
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

    # Release manifest, when present, must agree with this machine.
    $version = 'unknown'
    $relManifest = Join-Path $Source 'RELEASE-MANIFEST.txt'
    if (Test-Path -LiteralPath $relManifest) {
        foreach ($line in Get-Content -LiteralPath $relManifest) {
            if ($line -match '^host-platform=(.+)$' -and $Matches[1].Trim() -ne $platform) {
                Fail "release is for $($Matches[1].Trim()) but this PC is $platform; download the $platform zip"
            }
            if ($line -match '^version=(.+)$') { $version = $Matches[1].Trim() }
        }
    }

    if ((Test-Path -LiteralPath $InstallDir) -and
        -not (Test-Path -LiteralPath (Join-Path $InstallDir 'INSTALL-MANIFEST.txt')) -and
        -not $Force) {
        Fail "$InstallDir already exists and has no INSTALL-MANIFEST.txt; refusing to overwrite a folder this installer did not create (pass -Force only if you are sure)"
    }

    Write-Host "Install plan"
    Write-Host "  platform : $platform"
    Write-Host "  version  : $version"
    Write-Host "  source   : $Source"
    Write-Host "  compiler : $exe (PE x86_64, $libCount top-level libraries)"
    Write-Host "  install  : $InstallDir"
    Write-Host "  PATH     : $(if ($NoPathUpdate) { 'not touched (-NoPathUpdate)' } else { "append $InstallDir to the user PATH" })"
    Write-Host "  signed   : unsigned -- SmartScreen will warn on first run"
    if ($DryRun) {
        Write-Host "dry-run complete; nothing installed, PATH untouched."
        exit 0
    }

    # --- staged copy, then swap --------------------------------------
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
                     'LICENSE-APACHE', 'RELEASE-MANIFEST.txt', 'SHA256SUMS')) {
        $p = Join-Path $Source $f
        if (Test-Path -LiteralPath $p) { Copy-Item -LiteralPath $p -Destination (Join-Path $tmpDir $f) }
    }
    $compilerSha = (Get-FileHash -LiteralPath (Join-Path $tmpDir 'scargox.exe') -Algorithm SHA256).Hash.ToLower()
    $manifest = @(
        'name=scargox'
        "version=$version"
        "host-platform=$platform"
        "prefix=$InstallDir"
        'compiler=scargox.exe'
        "compiler-sha256=$compilerSha"
        "libraries-top-level=$libCount"
        'signed=unsigned'
        "path-entry=$InstallDir"
        'installed-by=packaging/install-windows.ps1'
    )
    [IO.File]::WriteAllLines((Join-Path $tmpDir 'INSTALL-MANIFEST.txt'), $manifest)

    $hadOld = Test-Path -LiteralPath $InstallDir
    try {
        if ($hadOld) { Move-Item -LiteralPath $InstallDir -Destination $oldDir }
        Move-Item -LiteralPath $tmpDir -Destination $InstallDir
    } catch {
        # Roll back: never leave the user with no install at all.
        if (-not (Test-Path -LiteralPath $InstallDir) -and (Test-Path -LiteralPath $oldDir)) {
            Move-Item -LiteralPath $oldDir -Destination $InstallDir
        }
        throw
    }
    if (Test-Path -LiteralPath $oldDir) { Remove-Item -LiteralPath $oldDir -Recurse -Force }

    # Mark of the Web: unblock only what we just installed, only
    # after the hash check above.
    Get-ChildItem -LiteralPath $InstallDir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue

    # Authenticode status, reported honestly (expected: NotSigned).
    try {
        $sig = Get-AuthenticodeSignature -LiteralPath (Join-Path $InstallDir 'scargox.exe')
        Write-Host "Authenticode: $($sig.Status) (unsigned is expected for this free build)"
    } catch {
        Write-Host "Authenticode: could not check ($($_.Exception.Message)); treat this build as unsigned"
    }

    Write-Host ""
    Write-Host "Installed Scargox $version ($platform) to $InstallDir"
    Write-Host "Unsigned build: SmartScreen 'Windows protected your PC' -> More info ->"
    Write-Host "Run anyway on first run is expected. Smart App Control may block it"
    Write-Host "outright with no Run-anyway button; do not disable it for Scargox."

    # --- user PATH (raw HKCU value; %VAR% preserved verbatim) --------
    if ($NoPathUpdate) {
        Write-Host ""
        Write-Host "PATH not touched. Add this folder to your user PATH manually:"
        Write-Host "  $InstallDir"
        Write-Host "Then open a new terminal and run: scargox --version"
    } else {
        $envKey = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
        try {
            $raw = [string]$envKey.GetValue('Path', '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
            $kind = [Microsoft.Win32.RegistryValueKind]::ExpandString
            try { $kind = $envKey.GetValueKind('Path') } catch { }
            $entries = @($raw -split ';' | Where-Object { $_ -ne '' })
            $already = $false
            foreach ($e in $entries) {
                if ($e.TrimEnd('\') -ieq $InstallDir) { $already = $true }
            }
            if ($already) {
                Write-Host ""
                Write-Host "User PATH already contains $InstallDir; leaving it unchanged."
            } else {
                $newPath = if ($raw) { $raw.TrimEnd(';') + ';' + $InstallDir } else { $InstallDir }
                if ($newPath.Length -gt 2047) {
                    Fail "user PATH would grow to $($newPath.Length) chars (>2047); not editing it. Add $InstallDir manually or remove stale PATH entries first. Scargox itself is installed."
                }
                # Keep ExpandString so existing %VAR% entries keep working.
                if ($kind -ne [Microsoft.Win32.RegistryValueKind]::ExpandString) {
                    $kind = [Microsoft.Win32.RegistryValueKind]::ExpandString
                }
                $envKey.SetValue('Path', $newPath, $kind)
                Write-Host ""
                Write-Host "Added $InstallDir to your user PATH (machine PATH untouched)."
                # Tell running apps the environment changed.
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
        Write-Host "Open a NEW terminal, then run: scargox --version"
    }
    Write-Host "Uninstall: powershell -ExecutionPolicy Bypass -File `"$InstallDir\packaging\uninstall-windows.ps1`""
} finally {
    if ($workDir -and (Test-Path -LiteralPath $workDir)) {
        Remove-Item -LiteralPath $workDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
