# Launch from the extracted project. No server calls, audio capture or daemon start.
[CmdletBinding()]
param([switch]$Offline)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
Push-Location $root
try {
    foreach ($command in @('cargo','rustc','ssh.exe','powershell.exe','wscript.exe')) {
        Get-Command $command -ErrorAction Stop | Out-Null
    }
    $dest = Join-Path $root 'desktop\DeskDive-HUD'
    $program = Join-Path $dest 'deskdive.exe'
    if (Test-Path -LiteralPath $program) {
        throw 'Existing HUD found. Use a fresh checkout to avoid overwriting a working client.'
    }
    $options = @('build','--release','--locked','--manifest-path','DeskDive-0.5.1/Cargo.toml')
    if ($Offline) { $options += '--offline' }
    & cargo @options
    if ($LASTEXITCODE) { throw 'Cargo build failed' }
    $target = if ($env:CARGO_TARGET_DIR) { $env:CARGO_TARGET_DIR } else { 'DeskDive-0.5.1\target' }
    $built = Join-Path $target 'release\deskdive.exe'
    $version = & $built --version
    if ($LASTEXITCODE -or $version -notmatch 'deskdive 0\.5\.1\b') { throw 'Version check failed' }
    New-Item -ItemType Directory -Force $dest | Out-Null
    [IO.File]::Copy((Resolve-Path -LiteralPath $built).Path, $program, $false)
    if ((Get-FileHash $program).Hash -ne (Get-FileHash $built).Hash) { throw 'Copy check failed' }
    if (!(Test-Path native/hud.enabled)) { New-Item -ItemType File native/hud.enabled | Out-Null }
    Write-Host "$version installed. Configure server.local.txt before launching image-bar.vbs."
} finally {
    Pop-Location
}
