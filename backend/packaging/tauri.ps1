# Functions for build-installer.ps1 and build-store.ps1.

$tauriCli = "2.11.4"

function Get-AppVersion([string]$Repo) {
    (Get-Content (Join-Path $Repo "src-tauri\tauri.conf.json") -Raw | ConvertFrom-Json).version
}

function Invoke-TauriBuild([string]$Repo, [string[]]$Arguments) {
    # cargo writes its progress to stderr, which Windows PowerShell can take for errors. The exit code decides.
    $ErrorActionPreference = "Continue"
    $config = Join-Path $Repo "src-tauri\tauri.bundle.conf.json"
    Push-Location $Repo
    try {
        if (Get-Command cargo-tauri -ErrorAction SilentlyContinue) {
            & cargo tauri build --ci --config $config @Arguments
        } else {
            & npx.cmd --yes "@tauri-apps/cli@$tauriCli" build --ci --config $config @Arguments
        }
        if ($LASTEXITCODE -ne 0) { throw "The Tauri build failed." }
    } finally { Pop-Location }
}
