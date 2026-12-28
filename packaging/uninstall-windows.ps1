<#
.SYNOPSIS
    Uninstall Scargox (Windows x86_64) installed by install-windows.ps1.

.DESCRIPTION
    Removes exactly two things, and nothing else:
      1. the install folder (default %LOCALAPPDATA%\Programs\Scargox),
         and only if it carries our INSTALL-MANIFEST.txt;
      2. the one user-PATH entry pointing at that folder (raw
         HKCU\Environment value; every other entry and every
         unexpanded %VAR% reference is preserved verbatim; the
         machine PATH is never touched).

    Your own .scargox programs, the build cache
    (%LOCALAPPDATA%\Scargox\Cache), and downloaded release zips are
    left untouched. No admin rights, no network. If scargox.exe is
    currently running, Windows will refuse to delete it -- close it
    and re-run; this script reports that instead of forcing it.

    Note: uninstalling does not change any SmartScreen / Smart App
    Control / Defender setting. This script never weakened those
    settings at install time, and it does not touch them now.

.PARAMETER InstallDir
    Install folder to remove. Default:
    %LOCALAPPDATA%\Programs\Scargox. Alias: -Prefix. If the folder's
    INSTALL-MANIFEST.txt records a different path-entry, that entry
    is the one removed from PATH.

.PARAMETER DryRun
    Print what would be removed; remove nothing.

.PARAMETER KeepPath
    Remove the install folder but leave the user PATH entry alone.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\packaging\uninstall-windows.ps1

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\packaging\uninstall-windows.ps1 -DryRun
#>
[CmdletBinding()]
param(
    [Alias('Prefix')]
    [string]$InstallDir,
    [switch]$DryRun,
    [switch]$KeepPath
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$prog = 'uninstall-windows.ps1'

function Fail([string]$Message) {
    Write-Host "$prog`: error: $Message" -ForegroundColor Red
    exit 1
}

if ($env:OS -ne 'Windows_NT') {
    Fail "this uninstaller is for Windows (Linux/macOS: remove bin/scargox and lib/scargox under your prefix)"
}
if (-not $InstallDir) {
    if (-not $env:LOCALAPPDATA) { Fail "LOCALAPPDATA is not set; pass -InstallDir explicitly" }
    $InstallDir = Join-Path $env:LOCALAPPDATA 'Programs\Scargox'
}
$InstallDir = [IO.Path]::GetFullPath($InstallDir).TrimEnd('\')
# Same unsafe-folder refusals as the installer: this script deletes
# a folder recursively, so it must never point at something shared.
$driveRoot = [IO.Path]::GetPathRoot($InstallDir).TrimEnd('\')
foreach ($bad in @($driveRoot, $env:LOCALAPPDATA, $env:USERPROFILE,
                   $env:SystemRoot, $env:ProgramFiles, ${env:ProgramFiles(x86)})) {
    if ($bad -and $InstallDir -ieq $bad.TrimEnd('\')) {
        Fail "refusing unsafe -InstallDir: $InstallDir"
    }
}

$manifestPath = Join-Path $InstallDir 'INSTALL-MANIFEST.txt'
$pathEntry = $InstallDir
$version = 'unknown'
$folderExists = Test-Path -LiteralPath $InstallDir
if ($folderExists) {
    if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) {
        Fail "$InstallDir has no INSTALL-MANIFEST.txt; it was not created by install-windows.ps1, refusing to delete it"
    }
    foreach ($line in Get-Content -LiteralPath $manifestPath) {
        if ($line -match '^path-entry=(.+)$') { $pathEntry = $Matches[1].Trim().TrimEnd('\') }
        if ($line -match '^version=(.+)$') { $version = $Matches[1].Trim() }
    }
}

# Read the raw user PATH once, so the plan (and -DryRun) is exact.
$envKey = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
try {
    $raw = [string]$envKey.GetValue('Path', '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
    $kind = [Microsoft.Win32.RegistryValueKind]::ExpandString
    try { $kind = $envKey.GetValueKind('Path') } catch { }
    $entries = @($raw -split ';' | Where-Object { $_ -ne '' })
    $kept = @($entries | Where-Object { $_.TrimEnd('\') -ine $pathEntry })
    $pathHasEntry = ($kept.Count -ne $entries.Count)

    if (-not $folderExists -and (-not $pathHasEntry -or $KeepPath)) {
        Write-Host "Nothing to uninstall: no install folder at $InstallDir$(if (-not $KeepPath) { ' and no matching user-PATH entry' })."
        exit 0
    }

    Write-Host "Uninstall plan"
    if ($folderExists) { Write-Host "  remove folder : $InstallDir (Scargox $version, manifest verified)" }
    else { Write-Host "  remove folder : (already gone: $InstallDir)" }
    if ($KeepPath) { Write-Host "  user PATH     : left untouched (-KeepPath)" }
    elseif ($pathHasEntry) { Write-Host "  user PATH     : remove exactly this entry: $pathEntry" }
    else { Write-Host "  user PATH     : no entry for $pathEntry; nothing to remove" }
    Write-Host "  left alone    : your .scargox programs, %LOCALAPPDATA%\Scargox\Cache, downloads"
    if ($DryRun) {
        Write-Host "dry-run complete; nothing removed."
        exit 0
    }

    # PATH first or folder first? Folder first: if deletion fails
    # (scargox.exe still running), PATH still points at a real
    # install and re-running this script finishes the job.
    if ($folderExists) {
        try {
            Remove-Item -LiteralPath $InstallDir -Recurse -Force
        } catch {
            Fail "could not delete $InstallDir ($($_.Exception.Message)). If scargox is running, close it and re-run this script. Nothing else was changed."
        }
        Write-Host "Removed $InstallDir"
    }

    if (-not $KeepPath -and $pathHasEntry) {
        $newPath = $kept -join ';'
        if ($kind -ne [Microsoft.Win32.RegistryValueKind]::ExpandString) {
            $kind = [Microsoft.Win32.RegistryValueKind]::ExpandString
        }
        $envKey.SetValue('Path', $newPath, $kind)
        Write-Host "Removed the user-PATH entry: $pathEntry"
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

Write-Host ""
Write-Host "Uninstalled Scargox from $InstallDir"
Write-Host "Your own .scargox programs and the build cache were left untouched."
Write-Host "Open a new terminal so the PATH change takes effect."
