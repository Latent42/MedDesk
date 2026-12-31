# Offline check. Never opens the screen, microphone or SSH connection.
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    foreach ($file in @('native/hud.enabled','native/hud.toml','native/voice.toml',
        'voice-bar.vbs','image-bar.vbs','server.example.txt','server-config.ps1')) {
        if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing $file" }
    }
    foreach ($file in @('native/direct.ps1','server-config.ps1','tools/install.ps1')) {
        $errors=$null
        [void][Management.Automation.Language.Parser]::ParseFile((Resolve-Path $file).Path,[ref]$null,[ref]$errors)
        if ($errors) { throw $errors[0] }
    }
    $exe='.\desktop\DeskDive-HUD\deskdive.exe'
    & $exe --version
    if ($LASTEXITCODE) {throw 'Version probe failed'}
    foreach ($mode in @('hud','voice')) {
        $envName = 'native/' + $mode + '.toml'
        & $exe --config $envName --help | Out-Null
        if ($LASTEXITCODE) {throw "CLI probe failed for $mode"}
    }
    $encoder='desktop/DeskDive-HUD/ffmpeg.exe'
    if ((Test-Path $encoder) -and (Get-FileHash $encoder).Hash -eq '3256173F3F8BFFD7DF12227C68ADF68025EDB1832273A9530688A7BB1ED8EDEC') {
        Write-Host 'Motion encoder verified'
    } else { Write-Host 'Optional encoder unavailable. Expect single frames.' }
    Write-Host 'Offline file, PowerShell and CLI checks passed. Server and hardware not tested.'
} finally { Pop-Location }
