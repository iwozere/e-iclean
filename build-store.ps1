<#
.SYNOPSIS
  Build the package for the Microsoft Store (dist\store\CableRoll-Test-x.y.z.msix, or with -Submission CableRoll-x.y.z.msix). See docs/microsoft-store.md.

.DESCRIPTION
  The package is not signed, because the Store signs it. The defaults are for trying it on this PC. Use
  -Submission for the package to upload.

.NOTES
  Needs the Windows SDK and everything that build-installer.ps1 needs.
#>
[CmdletBinding()]
param(
    [string]$Name = "CableRoll.Test",
    [string]$Publisher = "CN=CableRoll Test",
    [string]$PublisherName = "CableRoll",
    # Name of the app as reserved in Partner Center.
    [string]$DisplayName = "CableRoll",
    # Build the package to upload, with the product identity from Partner Center, instead of one to try on this PC.
    [switch]$Submission,
    # Python for the build environment, see build-backend.ps1.
    [string]$Python,
    # Use build\cableroll-backend as it is, without building it again.
    [switch]$SkipBackend,
    # Use the app and the backend as they are, for example right after build-installer.ps1.
    [switch]$SkipBuild
)

$ErrorActionPreference = "Stop"
if ($Submission) {
    $Name = "KosyrevApps.CableRoll"
    $Publisher = "CN=3F388A2D-0D10-4FF1-A440-9BC34871F0CB"
    $PublisherName = "Kosyrev Apps"
}
$repo = $PSScriptRoot
$store = Join-Path $repo "backend\packaging\store"
$build = Join-Path $repo "build"
$out = Join-Path $repo "dist\store"
$package = Join-Path $out "package"
$icons = Join-Path $build "store-icons"
. (Join-Path $repo "backend\packaging\tauri.ps1")

function Find-SdkTool([string]$File) {
    $found = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\10.*\x64\$File" -ErrorAction SilentlyContinue |
        Sort-Object { [version]$_.Directory.Parent.Name } -Descending | Select-Object -First 1
    if (-not $found) { throw "$File was not found. Install the Windows SDK: winget install Microsoft.WindowsSDK.10.0.26100" }
    $found.FullName
}

function Invoke-Tool([string]$File, [string[]]$Arguments) {
    # Windows PowerShell takes messages on stderr for errors if the output is redirected. The exit code decides.
    $ErrorActionPreference = "Continue"
    $output = & $File @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Failed: $File`n$($output -join "`n")" }
}

$makeappx = Find-SdkTool "makeappx.exe"
$makepri = Find-SdkTool "makepri.exe"
$version = Get-AppVersion $repo
if ($version.StartsWith("0.")) { throw "The Microsoft Store does not accept versions that start with 0." }

if (-not $SkipBuild) {
    if (-not $SkipBackend) { & (Join-Path $repo "build-backend.ps1") -Python $Python }
    Invoke-TauriBuild $repo @("--no-bundle")
}

# 1. Manifest and icons. makepri lists the sizes of the icons, so that Windows picks the right ones.
foreach ($folder in $package, $icons) { if (Test-Path $folder) { Remove-Item $folder -Recurse -Force } }
New-Item -ItemType Directory -Force -Path $package, $icons | Out-Null
$manifest = Get-Content (Join-Path $store "AppxManifest.xml") -Raw -Encoding UTF8
$values = @{ NAME = $Name; PUBLISHER = $Publisher; PUBLISHER_NAME = $PublisherName; DISPLAY_NAME = $DisplayName
    VERSION = "$version.0" }
foreach ($key in $values.Keys) {
    $manifest = $manifest.Replace("@$key@", [Security.SecurityElement]::Escape($values[$key]))
}
[IO.File]::WriteAllText((Join-Path $icons "AppxManifest.xml"), $manifest)
Invoke-Tool (Join-Path $build "venv\Scripts\python.exe") @((Join-Path $store "icons.py"),
    (Join-Path $repo "src-tauri\icons\icon.png"), (Join-Path $icons "Assets"))
$config = Join-Path $build "priconfig.xml"
Invoke-Tool $makepri @("createconfig", "/cf", $config, "/dq", "en-US", "/pv", "10.0.0", "/o")
# Without this part, makepri would put the icon sizes into separate packages.
$xml = [xml](Get-Content $config -Raw)
$split = $xml.SelectSingleNode("/resources/packaging")
if ($split) { [void]$split.ParentNode.RemoveChild($split) }
$xml.Save($config)
Invoke-Tool $makepri @("new", "/pr", $icons, "/cf", $config, "/mn", (Join-Path $icons "AppxManifest.xml"),
    "/of", (Join-Path $icons "resources.pri"), "/o")

# 2. Package
Copy-Item (Join-Path $repo "src-tauri\target\release\CableRoll.exe") $package
Copy-Item (Join-Path $build "THIRD-PARTY.txt") $package
Copy-Item (Join-Path $repo "LICENSE") (Join-Path $package "LICENSE.txt")
Copy-Item (Join-Path $build "cableroll-backend") $package -Recurse
Copy-Item (Join-Path $icons "*") $package -Recurse
$msix = Join-Path $out $(if ($Submission) { "CableRoll-$version.msix" } else { "CableRoll-Test-$version.msix" })
Invoke-Tool $makeappx @("pack", "/d", $package, "/p", $msix, "/o")
Write-Host "== Store package ready: $msix ($([math]::Round((Get-Item $msix).Length / 1MB)) MB) ==" -ForegroundColor Green
