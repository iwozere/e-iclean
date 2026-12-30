<#
.SYNOPSIS
  Install the newest build into a temporary folder, start it, close it, and uninstall it.

.DESCRIPTION
  The app runs with its own temporary data folder and without the programs in PATH, as on a PC without Python.
  Refuses to run where CableRoll is installed, because setup would replace that installation. There, -Folder tests the
  app without setup, for example with src-tauri\target\release or dist\store\package.
#>
[CmdletBinding()]
param([string]$Folder)

$ErrorActionPreference = "Stop"
$repo = Split-Path (Split-Path $PSScriptRoot)
$key = "Software\Microsoft\Windows\CurrentVersion\Uninstall\CableRoll"
if (-not $Folder -and ((Test-Path "HKCU:\$key") -or (Test-Path "HKLM:\$key"))) { throw "CableRoll is installed on this PC." }

$setup = Get-ChildItem (Join-Path $repo "dist\installer\CableRoll-Setup-*.exe") |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
$root = Join-Path ([IO.Path]::GetTempPath()) "cableroll-test-$([guid]::NewGuid().ToString('N'))"
$app = if ($Folder) { (Resolve-Path $Folder).Path } else { Join-Path $root "app" }
$data = Join-Path $root "data"
$log = Join-Path $data "logs\backend.log"
New-Item -ItemType Directory $data | Out-Null
$running = $null
$saved = $env:PATH

function Wait-For([scriptblock]$Condition, [int]$Seconds, [string]$Problem) {
    foreach ($try in 1..($Seconds * 2)) { if (& $Condition) { return }; Start-Sleep -Milliseconds 500 }
    if (Test-Path $log) { Get-Content $log -Tail 30 }
    throw $Problem
}
function Test-Log([string]$Text) { (Test-Path $log) -and [bool](Select-String -Path $log -SimpleMatch $Text -Quiet) }
function Get-Backend { Get-Process cableroll-backend -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$app\*" } }

try {
    if (-not $Folder) {
        $install = Start-Process $setup.FullName -PassThru -ArgumentList "/S", "/D=$app"
        if (-not $install.WaitForExit(180000)) { throw "Setup did not finish." }
    }
    foreach ($file in "CableRoll.exe", "LICENSE.txt", "THIRD-PARTY.txt", "cableroll-backend\cableroll-backend.exe") {
        if (-not (Test-Path (Join-Path $app $file))) { throw "$file was not installed." }
    }

    $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
    $env:CABLEROLL_APP_DATA_DIR = $data
    $env:CABLEROLL_LOG_DIR = Split-Path $log
    $running = Start-Process (Join-Path $app "CableRoll.exe") -PassThru
    Wait-For { Test-Log "starting stdio loop" } 60 "The backend did not start."
    Wait-For { $running.Refresh(); $running.MainWindowHandle -ne 0 } 30 "The window did not open."
    Start-Sleep 5  # Long enough for the first look for an iPhone, which loads the rest of the libraries.
    if ($running.HasExited -or -not (Get-Backend)) { throw "The app or its backend stopped." }
    if (Test-Log "Traceback") { Get-Content $log; throw "The backend reported an error." }

    [void]$running.CloseMainWindow()
    if (-not $running.WaitForExit(20000)) { throw "The app did not close." }
    if (Get-Backend) { throw "The backend is still running." }
    if (-not (Test-Log "stdio loop ended")) { throw "The backend was killed instead of shutting down." }
    Write-Host "Started and closed."
} finally {
    $env:PATH = $saved
    $env:CABLEROLL_APP_DATA_DIR = $env:CABLEROLL_LOG_DIR = $null
    if ($running -and -not $running.HasExited) { $running.Kill(); $running.WaitForExit() }
    $uninstaller = Join-Path $app "uninstall.exe"
    if (-not $Folder -and (Test-Path $uninstaller)) { Start-Process $uninstaller -Wait -ArgumentList "/S" }
}
if ($Folder) { Remove-Item $root -Recurse -Force; return }
# The uninstaller continues in a copy of itself.
Wait-For { -not (Test-Path (Join-Path $app "cableroll-backend")) -and -not (Test-Path (Join-Path $app "CableRoll.exe")) } 60 "The app was not removed."
if (-not (Test-Path (Join-Path $data "state.db"))) { throw "Uninstalling must keep the data." }
Remove-Item $root -Recurse -Force
Write-Host "Uninstalled. The data was kept."
