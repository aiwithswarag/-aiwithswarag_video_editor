param([string]$PythonPath)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$runtimeRoot=Split-Path -Parent $PSScriptRoot
$runtimeTools=Join-Path $runtimeRoot '.tools'
New-Item -ItemType Directory -Force -Path $runtimeTools | Out-Null
$stablePython=Join-Path $runtimeTools 'python\python.exe'
if (-not (Test-Path -LiteralPath $stablePython)) {
    $runtimeCandidates=@($PythonPath)
    $runtimePackages=Get-ChildItem -LiteralPath 'C:\Program Files\WindowsApps' -Directory -Filter 'OpenAI.CodexPrimaryRuntime*' -ErrorAction SilentlyContinue
    foreach ($package in $runtimePackages) { $runtimeCandidates+=Join-Path $package.FullName 'dependencies\python\python.exe' }
    foreach ($candidate in $runtimeCandidates) {
        if (-not $candidate -or -not (Test-Path -LiteralPath $candidate)) { continue }
        & $candidate -c 'import sys;sys.exit(0 if sys.version_info[:2]==(3,12) else 1)'
        if ($LASTEXITCODE -eq 0) { Copy-Item -LiteralPath (Split-Path $candidate) -Destination (Join-Path $runtimeTools 'python') -Recurse; break }
    }
    if (-not (Test-Path -LiteralPath $stablePython)) {
        $pythonInstaller=Join-Path $runtimeTools 'python-3.12.10-amd64.exe'
        Invoke-WebRequest -UseBasicParsing 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe' -OutFile $pythonInstaller
        $signature=Get-AuthenticodeSignature -LiteralPath $pythonInstaller
        if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'Python Software Foundation') { throw 'Python installer signature verification failed.' }
        $pythonInstall=Start-Process -FilePath $pythonInstaller -ArgumentList @('/quiet','InstallAllUsers=0',('TargetDir="'+(Join-Path $runtimeTools 'python')+'"'),'Include_launcher=0','PrependPath=0','Shortcuts=0','AssociateFiles=0','Include_test=0') -WindowStyle Hidden -Wait -PassThru
        if ($pythonInstall.ExitCode -notin @(0,3010)) { throw 'Python installation failed.' }
    }
}
$runtimeVenv=Join-Path $runtimeRoot '.venv\Scripts\python.exe'
$runtimeHealthy=$false
if (Test-Path -LiteralPath $runtimeVenv) {
    & $runtimeVenv -c 'import sys,pathlib;sys.exit(0 if sys.version_info[:2]==(3,12) and pathlib.Path(sys.base_prefix).resolve()==pathlib.Path(sys.argv[1]).resolve() else 1)' (Split-Path $stablePython)
    $runtimeHealthy=$LASTEXITCODE -eq 0
}
if (-not $runtimeHealthy) {
    & $stablePython -m venv --upgrade (Join-Path $runtimeRoot '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Python environment repair failed. Close active Swarag render workers before retrying.' }
}
$runtimeNode=Join-Path $runtimeTools 'node\bin\node.exe'
if (-not (Test-Path -LiteralPath $runtimeNode)) {
    $nodeVersion='24.11.1'
    $nodeName="node-v$nodeVersion-win-x64.zip"
    $nodeArchive=Join-Path $runtimeTools $nodeName
    $nodeChecks=(Invoke-WebRequest -UseBasicParsing "https://nodejs.org/dist/v$nodeVersion/SHASUMS256.txt").Content
    Invoke-WebRequest -UseBasicParsing "https://nodejs.org/dist/v$nodeVersion/$nodeName" -OutFile $nodeArchive
    $nodeExpected=($nodeChecks -split "`n" | Where-Object { $_.Trim().EndsWith($nodeName) }) -split '\s+' | Select-Object -First 1
    if (-not $nodeExpected -or (Get-FileHash -LiteralPath $nodeArchive -Algorithm SHA256).Hash -ne $nodeExpected) { throw 'Node archive checksum mismatch.' }
    Expand-Archive -LiteralPath $nodeArchive -DestinationPath $runtimeTools -Force
    New-Item -ItemType Directory -Force -Path (Split-Path $runtimeNode) | Out-Null
    Copy-Item -Path (Join-Path $runtimeTools "node-v$nodeVersion-win-x64\*") -Destination (Split-Path $runtimeNode) -Recurse -Force
}
$env:PATH=(Split-Path $runtimeNode)+';'+$env:PATH
$pnpmEntry=Join-Path $runtimeTools 'node\node_modules\pnpm\bin\pnpm.cjs'
if (-not (Test-Path -LiteralPath $pnpmEntry)) {
    $pnpmEntry=Join-Path $runtimeTools 'package-manager\node_modules\pnpm\bin\pnpm.cjs'
    if (-not (Test-Path -LiteralPath $pnpmEntry)) {
        & $runtimeNode (Join-Path (Split-Path $runtimeNode) 'node_modules\npm\bin\npm-cli.js') install --prefix (Join-Path $runtimeTools 'package-manager') 'pnpm@11.25.0' --ignore-scripts --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { throw 'Package manager installation failed.' }
    }
}
& $runtimeNode $pnpmEntry install --frozen-lockfile --ignore-scripts --store-dir (Join-Path $runtimeRoot '.pnpm-store')
if ($LASTEXITCODE -ne 0) { throw 'Motion dependencies could not be installed.' }
