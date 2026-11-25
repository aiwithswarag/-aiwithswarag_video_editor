param()
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$repoRoot=Split-Path -Parent $PSScriptRoot
$toolDirectory=Join-Path $repoRoot '.tools\blender'
$binary=Join-Path $toolDirectory 'blender-5.3.0-windows-x64\blender.exe'
if (-not (Test-Path -LiteralPath $binary)) {
    New-Item -ItemType Directory -Force -Path $toolDirectory | Out-Null
    $archive=Join-Path $toolDirectory 'blender-5.3.0-windows-x64.zip'
    $expected='3ac567a63d59d9934f7b9213bfb27ba05760e1fb366f8f55c381573ec3eabfa8'
    if (-not (Test-Path -LiteralPath $archive) -or (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $expected) {
        Invoke-WebRequest -UseBasicParsing 'https://download.blender.org/release/Blender5.3/blender-5.3.0-windows-x64.zip' -OutFile $archive -TimeoutSec 900
    }
    if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $expected) {throw 'Blender checksum mismatch.'}
    & (Join-Path $repoRoot '.venv\Scripts\python.exe') -m zipfile -e $archive $toolDirectory
    if ($LASTEXITCODE -ne 0) {throw 'Blender extraction failed.'}
}
& $binary --version
if ($LASTEXITCODE -ne 0) {throw 'Blender could not start.'}
