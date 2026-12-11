#20261210_kpopmodder: Windows 인증서로 설치 도구를 확인하고 프로젝트 전용 3.10 환경에만 설치한다.
param([string]$Python, [string]$WheelDirectory)
$ErrorActionPreference = 'Stop'
$projectDir = Split-Path -Parent $PSScriptRoot
$environmentDir = Join-Path $projectDir '.venv'
$projectPython = Join-Path $environmentDir 'Scripts\python.exe'

if (-not (Test-Path -LiteralPath $projectPython -PathType Leaf)) {
    if (-not $Python) {
        if (Get-Command py -ErrorAction SilentlyContinue) {
            $Python = (& py -3.10 -c "import sys; print(sys.executable)" 2>$null)
        }
        if (-not $Python) {
            $candidate = Get-Command python -ErrorAction SilentlyContinue
            if ($candidate) { $Python = $candidate.Source }
        }
    }
    if (-not $Python) { throw 'Python 3.10 x64 is required. Use Install.cmd -Python "C:\path\to\python.exe".' }
    & $Python -c "import sys,struct; sys.exit(0 if sys.version_info[:2] == (3,10) and struct.calcsize('P') == 8 else 1)"
    if ($LASTEXITCODE -ne 0) { throw 'Select a 64-bit Python 3.10 interpreter with -Python.' }
    & $Python -m venv $environmentDir
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
}
if ($WheelDirectory) {
    $localWheels = (Resolve-Path -LiteralPath $WheelDirectory).Path
    $sources = @('--no-index', '--find-links', $localWheels)
} else {
    $sources = @()
}

# Python 3.10 배포본의 오래된 pip는 Windows 루트 인증서를 읽지 못할 수 있다.
# 처음 한 번만 공식 휠을 검증해 설치하며 TLS 검증을 끄지 않는다.
& $projectPython -c "import pip,sys; sys.exit(0 if int(pip.__version__.split('.')[0]) >= 25 else 1)"
if ($LASTEXITCODE -ne 0) {
    if ($WheelDirectory) {
        & $projectPython -m pip install @sources 'pip==25.3'
    } else {
        $wheelName = 'pip-25.3-py3-none-any.whl'
        $cache = New-Item -ItemType Directory -Force -Path (Join-Path $projectDir 'work\installer')
        $wheelPath = Join-Path $cache.FullName $wheelName
        $release = Invoke-RestMethod -Uri 'https://pypi.org/pypi/pip/25.3/json'
        $wheelUrl = ($release.urls | Where-Object filename -eq $wheelName).url
        Invoke-WebRequest -UseBasicParsing -Uri $wheelUrl -OutFile $wheelPath
        if ((Get-FileHash -LiteralPath $wheelPath).Hash -ne '9655943313A94722B7774661C21049070F6BBB0A1516BF02F7C8D5D9201514CD') {
            throw 'pip wheel checksum mismatch.'
        }
        & $projectPython -m pip install --no-index $wheelPath
    }
    if ($LASTEXITCODE -ne 0) { throw 'pip bootstrap failed.' }
}
& $projectPython -m pip install --disable-pip-version-check @sources -r (Join-Path $projectDir 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
& $projectPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed.' }
& $projectPython -B -c "import hashlib,sys,tkinter,onnxruntime; from importlib.metadata import distribution; p=distribution('basic-pitch').locate_file('basic_pitch/saved_models/icassp_2022/nmp.onnx'); sys.exit(0 if hashlib.sha256(p.read_bytes()).hexdigest()=='2c3c1d144bfa61ad236e92e169c13535c880469a12a047d4e73451f2c059a0ec' else 1)"
if ($LASTEXITCODE -ne 0) { throw 'ONNX model or Tk verification failed.' }
& $projectPython -B -c "import webview"
if ($LASTEXITCODE -ne 0) { throw 'Desktop GUI dependency verification failed.' }
if (-not (Test-Path -LiteralPath (Join-Path $projectDir 'autoscore\desktop\assets\index.html') -PathType Leaf)) {
    throw 'The desktop UI bundle is missing. Build it from the web folder with npm ci and npm run build.'
}
Write-Host 'Setup complete. Start_GUI.cmd opens the transcription window.'
