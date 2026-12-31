$ErrorActionPreference='Stop'
$oldKey=$env:MEDGEMMA_API_KEY
$oldEncoding=$env:PYTHONIOENCODING
if (!$args.Count) { $args=@('drishti','rimone','refuge') }
. (Join-Path $PSScriptRoot '../server-config.ps1')
$key=ssh.exe -o BatchMode=yes -o ClearAllForwardings=yes -o ConnectTimeout=12 $server 'cat ~/medgemma-skydive/.api-key'
if ($LASTEXITCODE -or !$key){throw 'SSH unavailable'}
$t=Start-Process ssh.exe -WindowStyle Hidden -PassThru -ArgumentList @('-F','NUL','-N','-o','BatchMode=yes','-o','ExitOnForwardFailure=yes','-L','127.0.0.1:18032:127.0.0.1:8000',$server)
try {
for($i=0;$i -lt 20;$i++){Start-Sleep 1
if($t.HasExited){throw 'Tunnel failed'}
if(netstat.exe -ano -p TCP | Select-String ("127\.0\.0\.1:18032\s+0\.0\.0\.0:0\s+\S+\s+"+$t.Id+"\s*$")){break}}
if($i -eq 20){throw 'No tunnel'}
$env:MEDGEMMA_API_KEY=$key
$env:PYTHONIOENCODING='utf-8'
python "$PSScriptRoot\run.py" @args
if($LASTEXITCODE){throw 'evaluation failed'}
}finally{
    $env:MEDGEMMA_API_KEY=$oldKey
    $env:PYTHONIOENCODING=$oldEncoding
    if(!$t.HasExited){$t.Kill()}
}
