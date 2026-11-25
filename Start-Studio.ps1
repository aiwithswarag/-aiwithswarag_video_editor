param([int]$Port = 7860, [switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$studioPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $studioPython)) { throw 'Run Setup.ps1 -Studio -Narration first.' }
$studioAddress="http://127.0.0.1:$Port"
try {
    $studioResponse=Invoke-WebRequest -Uri $studioAddress -TimeoutSec 2 -UseBasicParsing
    if ($studioResponse.Content -match '<title>Swarag Video Director</title>') {
        if (-not $NoBrowser) { & $studioPython -c 'import webbrowser,sys;webbrowser.open(sys.argv[1])' $studioAddress }
        Write-Host "Studio is ready: $studioAddress"
        return
    }
    throw "Port $Port is already used by another application."
} catch {
    if ($_.Exception.Message -like '*already used*') { throw }
}
$studioArgs = @('-m', 'swarag', 'serve', '--port', "$Port")
if (-not $NoBrowser) { $studioArgs += '--open' }
Start-Process -FilePath $studioPython -ArgumentList $studioArgs -WorkingDirectory $PSScriptRoot -WindowStyle Hidden
