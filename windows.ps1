param([switch]$Setup, [switch]$TestOnly, [switch]$Panel, [switch]$DemoTest, [switch]$Console, [switch]$PanelTest)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'server-config.ps1')
$dir = Join-Path $PSScriptRoot 'desktop\DeskDive'
$exe = Join-Path $dir 'deskdive.exe'
$url = 'http://127.0.0.1:18000/v1'
$zip = Join-Path $PSScriptRoot 'deskdive.zip'
if ($Setup -and !(Test-Path $exe)) {
    if (!(Test-Path $zip)) {
        Invoke-WebRequest -UseBasicParsing 'https://github.com/lymvista/DeskDive/releases/download/v0.5.1/deskdive-x86_64-pc-windows-msvc.zip' -OutFile "$zip.part"
        Move-Item -LiteralPath "$zip.part" -Destination $zip
    }
    if ((Get-FileHash $zip).Hash -ne '0c2884c875c00d1687a29beed7c20c1cacb06ec3cf1fd5f4035b0a06461f3421') { throw 'Checksum mismatch' }
    Expand-Archive $zip -DestinationPath $dir
}
$config = Join-Path $PSScriptRoot 'settings.toml'
$oldKey = $env:MEDGEMMA_API_KEY
$oldProxy = $env:NO_PROXY
$tunnel = $null
try {
    $env:NO_PROXY = 'localhost,127.0.0.1'
    $key = & ssh.exe -o BatchMode=yes -o ClearAllForwardings=yes -o ConnectTimeout=12 $server 'cat ~/medgemma-skydive/.api-key'
    if ($LASTEXITCODE -or !$key -or $key -is [array]) { throw 'SSH key retrieval failed' }
    $headers = @{Authorization="Bearer $key"}
    $tunnel = Start-Process ssh.exe -WindowStyle Hidden -PassThru -ArgumentList @('-F','NUL','-N','-o','BatchMode=yes','-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=30','-L','127.0.0.1:18000:127.0.0.1:8000',$server)
    $ready = $false
    for ($i=0; $i -lt 30; $i++) {
        Start-Sleep 1
        if ($tunnel.HasExited) { throw 'SSH tunnel failed. Check port 18000 and SSH authentication.' }
        if (!(netstat.exe -ano -p TCP | Select-String ("^\s*TCP\s+127\.0\.0\.1:18000\s+0\.0\.0\.0:0\s+\S+\s+" + $tunnel.Id + "\s*$"))) { continue }
        try {
            $models = Invoke-RestMethod "$url/models" -Headers $headers -TimeoutSec 3
            if ($models.data.id -contains 'medgemma-2') { $ready = $true; break }
        } catch { continue }
    }
    if (!$ready) { throw 'MedGemma is not ready' }
    Write-Host "medgemma-2 online at $url"
    if ($PanelTest -or $Panel -or $DemoTest -or $Console) {
        $env:MEDGEMMA_API_KEY = $key
        if ($PanelTest) { & python -X utf8 "$PSScriptRoot\test_panel.py" }
        elseif ($Console) { & $exe --config $config ui }
        elseif ($DemoTest) { & python "$PSScriptRoot\panel.py" --test }
        else { & python "$PSScriptRoot\panel.py" }
        if ($LASTEXITCODE) { throw 'Desktop client failed' }
        return
    }
    if ($TestOnly) {

        $body = @{model='medgemma-2';messages=@(@{role='user';content='Reply with only the result of 17 plus 25.'});temperature=0;max_tokens=128} | ConvertTo-Json -Depth 6
        $result = Invoke-RestMethod "$url/chat/completions" -Headers $headers -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 90
        $answer = $result.choices[0].message.content
        Write-Host "Inference: $answer"
        if ($answer -notmatch '42') { throw 'Unexpected inference result' }
        Add-Type -AssemblyName System.Drawing
        $bmp = New-Object System.Drawing.Bitmap 256,256
        $g = [Drawing.Graphics]::FromImage($bmp)
        $stream = New-Object IO.MemoryStream
        try {
            $g.Clear([Drawing.Color]::White)
            $g.FillEllipse([Drawing.Brushes]::Blue,32,32,192,192)
            $bmp.Save($stream,[Drawing.Imaging.ImageFormat]::Png)
            $img = 'data:image/png;base64,' + [Convert]::ToBase64String($stream.ToArray())
        } finally { $stream.Dispose(); $g.Dispose(); $bmp.Dispose() }
        $parts = @(
            @{type='image_url';image_url=@{url=$img}}
            @{type='text';text='Name the color of the shape in English. One word only.'}
        )
        $body = @{model='medgemma-2';messages=@(@{role='user';content=$parts});temperature=0;max_tokens=128} | ConvertTo-Json -Depth 9
        $result = Invoke-RestMethod "$url/chat/completions" -Headers $headers -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 90
        $answer = $result.choices[0].message.content
        Write-Host "Vision: $answer"
        if ($answer -notmatch 'blue') { throw 'Unexpected vision result' }
    }
    if (!(Test-Path $exe)) { throw 'Run with -Setup first' }
    $env:MEDGEMMA_API_KEY = $key
    & $exe --config $config self-check
    if ($LASTEXITCODE) { throw 'DeskDive self-check failed' }
    if ($Setup -and !(Test-Path $config)) {
        & $exe --config $config provider add medgemma --kind openai-compat --endpoint $url --model medgemma-2 --api-key-env MEDGEMMA_API_KEY
        if ($LASTEXITCODE) { throw 'Failed to configure provider' }
        & $exe --config $config provider route brain medgemma
        if ($LASTEXITCODE) { throw 'Failed to route brain' }
    }
    if ($TestOnly) {
        Write-Host 'Unauthenticated probe: HTTP 401 expected.'
        & $exe --config $config provider test medgemma --role brain
        if ($LASTEXITCODE) { throw 'Provider test failed' }
        'quit' | & $exe --config $config run --text-only --headless
    } else {
        & $exe --config $config run --text-only
    }
    if ($LASTEXITCODE) { throw 'DeskDive session failed' }
} finally {
    if ($tunnel -and !$tunnel.HasExited) { $tunnel.Kill() }
    $env:MEDGEMMA_API_KEY = $oldKey
    $env:NO_PROXY = $oldProxy
}

