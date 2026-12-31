# Accept the exact project build or a trusted signed release. Windows must allow startup.
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot\..\..").Path
$folder=Join-Path $root 'desktop\DeskDive-HUD'
$candidate=Join-Path $PSScriptRoot 'release\deskdive.exe'
$current=Join-Path $folder 'deskdive.exe'
$backup=Join-Path $folder 'deskdive-before-stream.exe'
$digest=(Get-FileHash -LiteralPath $candidate).Hash
if($digest -ne '2dd70888fa9aa134dee2d2ba61bfc1371c0d8f8e796e43c1f7f179bb5b9ba15e' -and (Get-AuthenticodeSignature -LiteralPath $candidate).Status -ne 'Valid'){
    throw 'Unknown build without a trusted signature. The running version has not changed.'
}
$version=& $candidate --version
if($LASTEXITCODE -ne 0 -or $version -notmatch 'deskdive 0\.5\.1'){
    throw 'Windows could not start the expected client. The running version has not changed.'
}
if((Get-FileHash $current).Hash -ne '09a08a1a508d1fbba37fc4c1ef3b1f9faa70561918a30e91a641651c926ce10d'){
    throw 'The existing DeskDive version changed. Check the installation before updating.'
}
if(Get-Process -Name deskdive -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq $current}){
    throw 'Close the DeskDive session using deskdive-stop.cmd first.'
}
if(Test-Path -LiteralPath $backup){throw 'Backup already exists.'}
$stage=Join-Path $folder ('deskdive-'+[guid]::NewGuid().ToString()+'.exe')
Copy-Item -LiteralPath $candidate -Destination $stage
if((Get-FileHash $stage).Hash -ne $digest){throw 'Copy verification failed.'}
[IO.File]::Replace($stage,$current,$backup)
Write-Host 'Installed. Start voice-bar.vbs to select headset or speaker mode.'
