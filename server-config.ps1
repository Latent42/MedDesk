$serverFile = Join-Path $PSScriptRoot 'server.local.txt'
if (!(Test-Path -LiteralPath $serverFile)) {
    throw 'Copy server.example.txt to server.local.txt and set the SSH destination.'
}
$server = (Get-Content -LiteralPath $serverFile -Raw).Trim()
if ($server -notmatch '^([a-zA-Z_][a-zA-Z0-9_.-]*)@[a-zA-Z0-9][a-zA-Z0-9.-]*$') {
    throw 'Expected username@hostname in server.local.txt'
}
$remoteHome = '/home/' + $Matches[1]
