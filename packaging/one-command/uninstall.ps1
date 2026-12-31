<#
.SYNOPSIS
    Uninstall Scargox installed by install.ps1 (Windows x86_64).
    Scargox by Vihan Labs.

.DESCRIPTION
    Removes ONLY what install.ps1 created:
      %LOCALAPPDATA%\Programs\Scargox\  (only if it has
      INSTALL-MANIFEST.txt), and that folder's entry in the USER
      Path (machine Path is never touched). Your own .scargox
    programs are never touched.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
    powershell -ExecutionPolicy Bypass -File .\uninstall.ps1 -DryRun
#>
[CmdletBinding()]
param(
    [string]$InstallDir,
    [switch]$DryRun
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$prog = 'uninstall.ps1'

function Fail([string]$Message) {
    Write-Host "$prog`: error: $Message" -ForegroundColor Red
    exit 1
}

if ($env:OS -ne 'Windows_NT') { Fail 'this uninstaller is for Windows (Linux/macOS/Termux: uninstall.sh)' }

if (-not $InstallDir) {
    # Infer from ...\Scargox\packaging\uninstall.ps1 if that fits.
    $scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
    $cand = Split-Path -Parent $scriptDir
    if ($scriptDir -and (Test-Path -LiteralPath (Join-Path $cand 'INSTALL-MANIFEST.txt'))) {
        $InstallDir = $cand
    } elseif ($env:LOCALAPPDATA) {
        $InstallDir = Join-Path $env:LOCALAPPDATA 'Programs\Scargox'
    } else {
        Fail 'LOCALAPPDATA is not set; pass -InstallDir explicitly'
    }
}
$InstallDir = [IO.Path]::GetFullPath($InstallDir).TrimEnd('\')
$driveRoot = [IO.Path]::GetPathRoot($InstallDir).TrimEnd('\')
foreach ($bad in @($driveRoot, $env:LOCALAPPDATA, $env:USERPROFILE,
                   $env:SystemRoot, $env:ProgramFiles, ${env:ProgramFiles(x86)})) {
    if ($bad -and $InstallDir -ieq $bad.TrimEnd('\')) {
        Fail "refusing unsafe -InstallDir: $InstallDir"
    }
}

if (-not (Test-Path -LiteralPath (Join-Path $InstallDir 'INSTALL-MANIFEST.txt'))) {
    Fail "no Scargox install manifest at $InstallDir\INSTALL-MANIFEST.txt; refusing to delete a folder this installer did not create"
}

Write-Host 'Uninstall plan'
Write-Host "  remove : $InstallDir"
Write-Host "  Path   : remove $InstallDir from the user Path (if present)"
if ($DryRun) {
    Write-Host 'dry-run complete; nothing removed.'
    exit 0
}

Remove-Item -LiteralPath $InstallDir -Recurse -Force

$envKey = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
try {
    $raw = [string]$envKey.GetValue('Path', '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
    $entries = @($raw -split ';' | Where-Object { $_ -ne '' })
    $kept = @($entries | Where-Object { $_.TrimEnd('\') -ine $InstallDir })
    if ($kept.Count -ne $entries.Count) {
        $envKey.SetValue('Path', ($kept -join ';'), [Microsoft.Win32.RegistryValueKind]::ExpandString)
        Write-Host 'Removed the Scargox folder from your user Path.'
    } else {
        Write-Host 'User Path had no Scargox entry; left unchanged.'
    }
} finally { $envKey.Close() }

Write-Host "Scargox uninstalled from $InstallDir. Your own programs were not touched."
Write-Host 'Open a new terminal so the Path change applies.'
