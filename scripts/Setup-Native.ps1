param([switch]$ToolchainOnly)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$nativeProjectRoot=Split-Path -Parent $PSScriptRoot
$nativeRoot=Join-Path $nativeProjectRoot '.tools\native'
New-Item -ItemType Directory -Force -Path $nativeRoot | Out-Null
$env:CARGO_HOME=Join-Path $nativeRoot 'cargo'
$env:RUSTUP_HOME=Join-Path $nativeRoot 'rustup'
$nativeGcc=Join-Path $nativeRoot 'w64devkit\bin'
if (-not (Test-Path -LiteralPath (Join-Path $nativeGcc 'gcc.exe'))) {
    $nativeArchive=Join-Path $nativeRoot 'w64devkit-x64-2.11.0.7z.exe'
    if (-not (Test-Path -LiteralPath $nativeArchive)) { Invoke-WebRequest -UseBasicParsing 'https://github.com/skeeto/w64devkit/releases/download/v2.11.0/w64devkit-x64-2.11.0.7z.exe' -OutFile $nativeArchive }
    $nativeExtract=Start-Process -FilePath $nativeArchive -ArgumentList @('-y', "-o$nativeRoot") -WindowStyle Hidden -Wait -PassThru
    if ($nativeExtract.ExitCode -ne 0) { throw "Native compiler extraction failed: $($nativeExtract.ExitCode)." }
}
$env:PATH=$nativeGcc+';'+(Join-Path $env:CARGO_HOME 'bin')+';'+$env:PATH
if (-not (Test-Path -LiteralPath (Join-Path $env:CARGO_HOME 'bin\cargo.exe'))) {
    $nativeInstaller=Join-Path $nativeRoot 'rustup-init.exe'
    Invoke-WebRequest -UseBasicParsing 'https://static.rust-lang.org/rustup/dist/x86_64-pc-windows-msvc/rustup-init.exe' -OutFile $nativeInstaller
    & $nativeInstaller -y --no-modify-path --profile minimal --default-host x86_64-pc-windows-gnu --default-toolchain stable
    if ($LASTEXITCODE -ne 0) { throw 'Rust toolchain installation failed.' }
}
& (Join-Path $nativeProjectRoot '.venv\Scripts\python.exe') -m pip install 'libclang==18.1.1'
if ($LASTEXITCODE -ne 0) { throw 'LLVM binding library installation failed.' }
$env:LIBCLANG_PATH=Join-Path $nativeProjectRoot '.venv\Lib\site-packages\clang\native'
$nativeRustLib=Join-Path $env:RUSTUP_HOME 'toolchains\stable-x86_64-pc-windows-gnu\lib\rustlib\x86_64-pc-windows-gnu\lib\self-contained'
$env:CARGO_ENCODED_RUSTFLAGS='-L'+[char]31+('native='+$nativeRustLib)+[char]31+'-l'+[char]31+'ucrt'
$env:CARGO_BUILD_JOBS='4'
$nativeHeaders=Join-Path $nativeRoot 'w64devkit\include'
& (Join-Path $nativeProjectRoot '.venv\Scripts\python.exe') (Join-Path $PSScriptRoot 'setup_clang_headers.py')
if ($LASTEXITCODE -ne 0) { throw 'Clang resource headers installation failed.' }
$nativeClangResource=Join-Path $nativeRoot 'clang-resource'
$env:BINDGEN_EXTRA_CLANG_ARGS='--target=x86_64-w64-windows-gnu -resource-dir "'+$nativeClangResource+'" -I"'+$nativeHeaders+'"'
Write-Host 'Native compiler tools are installed locally.'
if (-not $ToolchainOnly) {
    $nativeFFmpeg=Join-Path $nativeRoot 'ffmpeg-n9.0-latest-win64-gpl-shared-9.0'
    if (-not (Test-Path -LiteralPath (Join-Path $nativeFFmpeg 'include\libavcodec\avcodec.h'))) {
        $nativeFFmpegZip=Join-Path $nativeRoot 'ffmpeg-shared.zip'
        Invoke-WebRequest -UseBasicParsing 'https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/latest/ffmpeg-n9.0-latest-win64-gpl-shared-9.0.zip' -OutFile $nativeFFmpegZip
        Expand-Archive -LiteralPath $nativeFFmpegZip -DestinationPath $nativeRoot -Force
    }
    $env:FFMPEG_DIR=$nativeFFmpeg
    $env:PATH=(Join-Path $nativeFFmpeg 'bin')+';'+$env:PATH
    New-Item -ItemType Directory -Force -Path (Join-Path $nativeProjectRoot 'native\media') | Out-Null
    Copy-Item -LiteralPath (Join-Path $nativeProjectRoot 'fonts\Inter.ttf') -Destination (Join-Path $nativeProjectRoot 'native\media\Inter.ttf') -Force
    & (Join-Path $env:CARGO_HOME 'bin\cargo.exe') build --release --manifest-path (Join-Path $nativeProjectRoot 'native\Cargo.toml')
    if ($LASTEXITCODE -ne 0) { throw 'FFrames native build failed.' }
}
