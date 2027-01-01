param([ValidateSet('Start','Stop','Status','Test','Read','UI','Run','Check','Pause','Resume','Folder','Image','View','Bar','Point','PointTest','Voice','PlaybackTest')][string]$Mode='Start',[string]$Request,[string]$Root)
$ErrorActionPreference='Stop'
$exe=Join-Path $PSScriptRoot '..\desktop\DeskDive\deskdive.exe'
$config=Join-Path $PSScriptRoot 'direct.toml'
. (Join-Path $PSScriptRoot '../server-config.ps1')
$state=Join-Path $PSScriptRoot 'direct.pid'
$forward='127.0.0.1:18001:127.0.0.1:8000'
function Get-DirectTunnel {
    if (!(Test-Path $state)) {return}
    $n=[int](Get-Content $state -Raw)
    $proc=Get-CimInstance Win32_Process -Filter "ProcessId=$n AND Name='ssh.exe'"
    if ($proc -and $proc.CommandLine.Contains($forward) -and $proc.CommandLine.Contains($server) -and (netstat.exe -ano -p TCP | Select-String ("127\.0\.0\.1:18001\s+0\.0\.0\.0:0\s+\S+\s+"+$n+"\s*$"))) {return $n}
}
function Invoke-DeskNative {
    & $exe --config $config @args
    if ($LASTEXITCODE) {throw "DeskDive exited $LASTEXITCODE"}
}
$pointConfig=Join-Path $PSScriptRoot 'point.toml'
$hudConfig=Join-Path $PSScriptRoot 'hud.toml'
$voiceConfig=Join-Path $PSScriptRoot 'voice.toml'
$playConfig=Join-Path $PSScriptRoot 'voice-playback.toml'
$voiceState=Join-Path $PSScriptRoot 'voice.pid'
$voiceForward="127.0.0.1:18002:$remoteHome/medgemma-skydive/voice/speech.sock"
function Get-SpeechTunnel {
    if (!(Test-Path $voiceState)) {return}
    $n=[int](Get-Content $voiceState -Raw)
    $p=Get-CimInstance Win32_Process -Filter "ProcessId=$n AND Name='ssh.exe'"
    if ($p -and $p.CommandLine.Contains($voiceForward) -and $p.CommandLine.Contains($server) -and
        (netstat.exe -ano -p TCP | Select-String ("127\.0\.0\.1:18002\s+0\.0\.0\.0:0\s+\S+\s+"+$n+"\s*$"))) {return $n}
}
function Start-SpeechTunnel {
    if (!(Get-SpeechTunnel)) {
        $proc=Start-Process ssh.exe -WindowStyle Hidden -PassThru -ArgumentList @('-F','NUL','-N','-o','BatchMode=yes','-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=30','-L',$voiceForward,$server)
        Set-Content -LiteralPath $voiceState -Value $proc.Id -Encoding ascii
    }
    ssh.exe -o BatchMode=yes -o ClearAllForwardings=yes -o ConnectTimeout=12 $server 'systemctl --user start deskdive-voice.service'
    if ($LASTEXITCODE) {throw 'Voice service unavailable'}
    for($i=0;$i -lt 65;$i++){
        Start-Sleep -Seconds 1
        if(!(Get-SpeechTunnel)){throw 'Speech SSH tunnel unavailable'}
        try {
            $health=Invoke-RestMethod http://127.0.0.1:18002/health -TimeoutSec 3
            if($health.asr -eq 'SenseVoiceSmall' -and $health.tts -eq 'CosyVoice-300M-SFT'){return}
        } catch {continue}
    }
    throw 'Voice model startup timed out'
}
$hudExe=Join-Path $PSScriptRoot '..\desktop\DeskDive-HUD\deskdive.exe'
if (!(Test-Path -LiteralPath $exe) -and (Test-Path -LiteralPath $hudExe)) {
    # A fresh source build includes the native CLI and the HUD in one binary.
    $exe=$hudExe
}
$env:DESKDIVE_FREE_HUD='1'
$switchFrom=$env:MEDDESK_SWITCH_FROM
$env:MEDDESK_SWITCH_FROM=$null
$env:MEDDESK_HUD_PROFILE=$null
$useHud=(Test-Path -LiteralPath $hudExe) -and (Test-Path -LiteralPath "$PSScriptRoot\hud.enabled")
if ($Mode -in @('Point','PointTest','Bar','Voice','PlaybackTest') -and !$env:DESKDIVE_CAPTURE_STREAM) {
    $env:DESKDIVE_CAPTURE_STREAM='1'
}
if ($Mode -in @('Point','PointTest','Bar','Voice','PlaybackTest') -and $env:DESKDIVE_CAPTURE_STREAM -eq '1' -and $env:DESKDIVE_MOTION -ne '0') {
    $encoder=Join-Path $PSScriptRoot '../desktop/DeskDive-HUD/ffmpeg.exe'
    # Windows PowerShell launched from another host may lack Get-FileHash.
    $encoderHash=$null
    if (Test-Path -LiteralPath $encoder) {
        $sha=[Security.Cryptography.SHA256]::Create()
        $file=[IO.File]::OpenRead($encoder)
        try { $encoderHash=[BitConverter]::ToString($sha.ComputeHash($file)).Replace('-','') }
        finally { $file.Dispose(); $sha.Dispose() }
    }
    if ($encoderHash -eq '3256173F3F8BFFD7DF12227C68ADF68025EDB1832273A9530688A7BB1ED8EDEC') {
        $env:DESKDIVE_MOTION_ENCODER=(Resolve-Path -LiteralPath $encoder).Path
    }
}
$owner=Get-CimInstance Win32_Process -Filter "Name='deskdive.exe'" | Where-Object {
    $_.CommandLine -and ($_.CommandLine.Contains($config) -or $_.CommandLine.Contains($pointConfig) -or $_.CommandLine.Contains($hudConfig) -or $_.CommandLine.Contains($voiceConfig) -or $_.CommandLine.Contains($playConfig)) -and $_.CommandLine.Contains('daemon run')
} | Select-Object -First 1
$ErrorActionPreference="Continue"
$running=(& $exe --config $config --json daemon status 2>$null)
$ErrorActionPreference="Stop"
if ($LASTEXITCODE -eq 0) {
    $live=($running|ConvertFrom-Json).status
    if (!$owner -or $owner.ProcessId -ne $live.instance.pid) {throw 'A different DeskDive owner is running. Use its UI to stop it first.'}
}
# A delayed confirmation must not replace a different session.
if ($switchFrom) {
    if (!$owner -or !$live -or $owner.ProcessId.ToString() -ne $switchFrom -or
        $live.instance.pid -ne $owner.ProcessId -or !$useHud -or
        !(($Mode -eq 'Voice' -and $owner.CommandLine.Contains($hudConfig)) -or
          ($Mode -eq 'Point' -and $owner.CommandLine.Contains($voiceConfig)))) {
        throw 'HUD session changed. Use the microphone on the current HUD.'
    }
}
if ($Mode -eq 'Read' -and $owner) {throw 'Read-back requires standalone mode. Stop this daemon first.'}
$pointMode=$Mode -in @('Point','PointTest','Bar')
if ($pointMode) { $config=$pointConfig }
if ($pointMode -and $useHud) { $config=$hudConfig; $exe=$hudExe }
if ($Mode -in @('Voice','PlaybackTest')) {
    $exe=$hudExe
    $config=if($Mode -eq 'Voice'){$voiceConfig}else{$playConfig}
    if(!(Test-Path $config)){throw 'Missing voice configuration'}
    Start-SpeechTunnel
}
if ($config -eq $hudConfig) { $env:MEDDESK_HUD_PROFILE='text' }
if ($config -eq $voiceConfig) { $env:MEDDESK_HUD_PROFILE='voice' }
if($owner -and $Mode -in @('Status','Pause','Resume','UI','Stop','Check')){
    foreach($file in @($voiceConfig,$playConfig)){
        if($owner.CommandLine.Contains($file)){ $config=$file; $exe=$hudExe }
    }
}
if ($owner -and $Mode -in @('Status','Pause','Resume','UI','Stop','Check') -and $owner.CommandLine.Contains($hudConfig)) { $config=$hudConfig; $exe=$hudExe }
if ($owner -and $Mode -in @('Status','Pause','Resume','UI','Stop','Check') -and $owner.CommandLine.Contains($pointConfig)) { $config=$pointConfig }
$recoverVoice = $owner -and $Mode -in @('Voice','PlaybackTest') -and $live.session.error_pause
# Explicitly starting voice again applies the chosen echo / headset mode.
$reloadVoice = $owner -and $Mode -eq 'Voice' -and $owner.CommandLine.Contains($voiceConfig)
if ($Mode -eq 'View' -or $recoverVoice -or $reloadVoice -or ($owner -and !$owner.CommandLine.Contains($config) -and $Mode -in @('Bar','Point','PointTest','Start','Voice','PlaybackTest'))) {
    if ($owner) {
        # Speech model warm-up can take seconds. Recheck the owner before switching.
        $live=(& $exe --config $config --json daemon status | ConvertFrom-Json).status
        if ($live.instance.pid -ne $owner.ProcessId -or ($recoverVoice -and !$live.session.error_pause)) {
            throw 'Session changed during startup'
        }
        if (!$live -or $live.active_jobs -ne 0 -or $live.permission_pending -or $live.recording.state -ne 'idle' -or $live.session.state -notin @('ready','paused','listening','terminated')) {
            throw 'A session is busy. Finish it before starting image review.'
        }
        $leavingVoice=$owner.CommandLine.Contains($voiceConfig) -and $config -eq $hudConfig
        Invoke-DeskNative daemon stop
        for ($i=0;$i -lt 30;$i++) { if (!(Get-Process -Id $owner.ProcessId -ErrorAction SilentlyContinue)) { break }; Start-Sleep -Milliseconds 500 }
        if (Get-Process -Id $owner.ProcessId -ErrorAction SilentlyContinue) { throw "Daemon still running" }
        $owner=$null
        if ($leavingVoice) {
            $tunnel=Get-SpeechTunnel
            if ($tunnel) {
                Stop-Process -Id $tunnel -ErrorAction SilentlyContinue
                Remove-Item -LiteralPath $voiceState -ErrorAction SilentlyContinue
            }
        }
    }
    if ($Mode -eq 'View') { $config=Join-Path $PSScriptRoot 'vision.toml' }
}
function Test-VoiceDesktop {
    # Probe locally before starting the microphone, including after a clean exit.
    # self-check can return zero even when its second (HUD hidden) read failed.
    foreach ($delay in @(0,600,1200)) {
        if ($delay) { Start-Sleep -Milliseconds $delay }
        try {
            $probe=(& $exe --config $config --json self-check | ConvertFrom-Json)
            if ($LASTEXITCODE -eq 0 -and $probe.captured -and $probe.capture_excluded -and
                $probe.monitor_healthy -and $probe.hud_visible) { return $true }
        } catch {
            Write-Verbose 'Could not read the desktop self-check result.'
        }
    }
    return $false
}
if (!$owner -and $Mode -in @('Voice','PlaybackTest') -and !(Test-VoiceDesktop)) {
    Write-Warning 'Desktop capture unavailable. Check protected windows and display state.'
    exit 42
}
if ($Mode -eq 'Status') {
    Write-Host "OpenSSH PID $(Get-DirectTunnel)"
    Invoke-DeskNative --json daemon status
    Invoke-DeskNative --json session status
    return
}
if ($Mode -in @('Pause','Resume')) {
    if (!$owner) {throw 'Project daemon unavailable'}
    Invoke-DeskNative session ($Mode.ToLower());return
}
if ($Mode -eq 'Stop') {
    $voicePid=Get-SpeechTunnel
    $n=Get-DirectTunnel
    if ($owner) {Invoke-DeskNative daemon stop}
    if ($n) {Stop-Process -Id $n}
    if ($voicePid) {Stop-Process -Id $voicePid}
    Remove-Item -LiteralPath $voiceState -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $state -ErrorAction SilentlyContinue
    return
}
function Confirm-DeskSession {
    $info=(& $exe --config $config --json daemon status | ConvertFrom-Json).status
    if ($info.active_route -ne 'medgemma/medgemma-2' -or !$info.session.supervision.hud_visible) {throw 'Check daemon route or HUD'}
    if ($info.session.state -in @('paused','terminated')) {
        if ($info.permission_pending -or $info.active_jobs) {throw 'Review the pending request in the DeskDive HUD.'}
        Invoke-DeskNative session resume
        $info=(& $exe --config $config --json session status | ConvertFrom-Json).status
        if ($info.session.state -notin @('ready','listening')) {throw 'Session did not resume. Check the HUD.'}
    }
    if ($Mode -eq 'Voice' -and ($info.settings.muted -or $info.session.state -eq 'ready')) {
        throw 'Voice input is not listening. Check the default microphone and Windows permissions.'
    }
    Write-Host "DeskDive $($info.session.state) | $($info.active_route) | HUD $($info.settings.hud_anchor)"
}
if ($owner -and $Mode -in @('Start','Point','Bar','Voice','PlaybackTest') -and (Get-DirectTunnel)) {
    Confirm-DeskSession
    return
}
$oldKey=$env:MEDGEMMA_API_KEY
$oldNoProxy=$env:NO_PROXY
$opened=$null
$keep=$false
try {
    $env:NO_PROXY='localhost,127.0.0.1'
    $key=ssh.exe -o BatchMode=yes -o ClearAllForwardings=yes -o ConnectTimeout=12 $server 'cat ~/medgemma-skydive/.api-key'
    if ($LASTEXITCODE -or !$key -or $key -is [array]) {throw 'SSH authentication failed'}
    if (!(Get-DirectTunnel)) {
        $opened=Start-Process ssh.exe -WindowStyle Hidden -PassThru -ArgumentList @('-F','NUL','-N','-o','BatchMode=yes','-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=30','-L',$forward,$server)
        Set-Content -LiteralPath $state -Value $opened.Id -Encoding ascii
        for($i=0;$i -lt 18;$i++){
            Start-Sleep 1
            if($opened.HasExited){throw 'SSH failed or port occupied'}
            if(Get-DirectTunnel){break}
        }
        if(!(Get-DirectTunnel)){throw 'No verified SSH listener'}
    }
    $env:MEDGEMMA_API_KEY=$key
    $models=Invoke-RestMethod http://127.0.0.1:18001/v1/models -Headers @{Authorization="Bearer $key"} -TimeoutSec 10
    if ($models.data.id -notcontains 'medgemma-2'){throw 'Model unavailable'}
    if ($owner) {$keep=$true}
    switch ($Mode) {
        'PointTest' {
            & python -X utf8 "$PSScriptRoot\point_check.py" $Request
            if ($LASTEXITCODE) {throw 'Native pointer test failed'}
        }
        'View' {
            if ($Request) { Invoke-DeskNative run --text-only --prompt $Request }
            else { Invoke-DeskNative run --text-only }
        }
        'Image' {
            & python -X utf8 "$PSScriptRoot\image_qa.py" "$Request" "$Root"
            if ($LASTEXITCODE){throw 'Image question failed'}
        }
        'Folder' {
            $cli=@()
            if ($Request) { $cli+=@($Request) }
            if ($Root) { $cli+=@('--root',$Root) }
            & python -X utf8 "$PSScriptRoot\folder_click.py" @cli
            if ($LASTEXITCODE) {throw 'Folder navigation was not verified.'}
        }
        {$_ -in @('Start','Point','Bar','Voice','PlaybackTest')} {
            if (!$owner) {Invoke-DeskNative --json daemon start --review-policy standard}
            $keep=$true
            Start-Sleep 2
            Confirm-DeskSession
        }
        'Check' {
            Invoke-DeskNative --json doctor --auth
            Invoke-DeskNative --json self-check
        }
        {$_ -in @('Test','Read')} {
            & python -X utf8 "$PSScriptRoot\direct_check.py" ($Mode.ToLower())
            if ($LASTEXITCODE){throw 'Direct test failed'}
        }
        'UI' {Invoke-DeskNative ui}
        'Run' {Invoke-DeskNative run --text-only}
    }
} finally {
    $env:MEDGEMMA_API_KEY=$oldKey
    $env:NO_PROXY=$oldNoProxy
    if ($opened -and !$keep) {
        if (!$opened.HasExited) {$opened.Kill()}
        Remove-Item -LiteralPath $state -ErrorAction SilentlyContinue
    }
}



