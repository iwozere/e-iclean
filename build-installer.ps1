<#
.SYNOPSIS
  Build the Windows installer (dist\installer\CableRoll-Setup-x.y.z.exe).

.DESCRIPTION
  A per-user installer that needs no admin rights and no Python on the target PC. It is not signed.

.NOTES
  Needs Rust, Python 3.15, and the Tauri CLI (cargo install tauri-cli --locked) or Node.js.
#>
[CmdletBinding()]
param(
    # Python for the build environment, see build-backend.ps1.
    [string]$Python,
    # Use build\cableroll-backend as it is, without building it again.
    [switch]$SkipBackend
)

$ErrorActionPreference = "Stop"
$repo = $PSScriptRoot
. (Join-Path $repo "backend\packaging\tauri.ps1")

if (-not $SkipBackend) { & (Join-Path $repo "build-backend.ps1") -Python $Python }
Invoke-TauriBuild $repo @("--bundles", "nsis")

$version = Get-AppVersion $repo
$out = Join-Path $repo "dist\installer"
New-Item -ItemType Directory -Force -Path $out | Out-Null
$setup = Join-Path $out "CableRoll-Setup-$version.exe"
Copy-Item (Join-Path $repo "src-tauri\target\release\bundle\nsis\CableRoll_${version}_x64-setup.exe") $setup -Force
Write-Host "== Installer ready: $setup ($([math]::Round((Get-Item $setup).Length / 1MB)) MB) ==" -ForegroundColor Green
