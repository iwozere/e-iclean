<#
.SYNOPSIS
  Freeze the Python backend into build\cableroll-backend, with the licenses of all parts in build\THIRD-PARTY.txt.

.NOTES
  Needs Python 3.15 (the "py" launcher, or pass -Python). The build uses its own Python environment in build\venv.
#>
[CmdletBinding()]
param(
    # Python that creates the build environment.
    [string]$Python
)

$ErrorActionPreference = "Stop"
$repo = $PSScriptRoot
$pythonVersion = "3.15"
$build = Join-Path $repo "build"
$venv = Join-Path $build "venv"
$py = Join-Path $venv "Scripts\python.exe"
$packaging = Join-Path $repo "backend\packaging"

function Invoke-Python([string[]]$Arguments) {
    # Windows PowerShell takes messages on stderr for errors if the output is redirected. The exit code decides.
    $ErrorActionPreference = "Continue"
    & $py @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Failed: python $Arguments" }
}

# 1. Python environment. One from another Python version is made again.
if (Test-Path $py) {
    $found = & $py -c "import sys; print('%d.%d' % sys.version_info[:2])"
    if ($found -ne $pythonVersion) { Remove-Item $venv -Recurse -Force }
}
if (-not (Test-Path $py)) {
    if ($Python) { & $Python -m venv $venv } else { & py "-$pythonVersion" -m venv $venv }
    if ($LASTEXITCODE -ne 0) { throw "Could not create the Python environment. Python $pythonVersion is needed." }
}
Invoke-Python @("-m", "pip", "install", "--quiet", "--disable-pip-version-check",
    "-r", (Join-Path $repo "backend\requirements-build.txt"))

# 2. Licenses, then the backend itself
Invoke-Python @((Join-Path $packaging "third_party.py"), (Join-Path $repo "src-tauri\Cargo.toml"),
    (Join-Path $build "THIRD-PARTY.txt"))
Write-Host "[build] Freezing the backend (this takes a few minutes)..."
Invoke-Python @("-m", "PyInstaller", (Join-Path $packaging "cableroll-backend.spec"), "--noconfirm", "--log-level", "ERROR",
    "--distpath", $build, "--workpath", (Join-Path $build "pyinstaller"))
$out = Join-Path $build "cableroll-backend"
$mb = [math]::Round((Get-ChildItem $out -Recurse -File | Measure-Object Length -Sum).Sum / 1MB)
Write-Host "== Backend ready: $out ($mb MB) ==" -ForegroundColor Green
