# montage-studio setup for Windows (PowerShell). Safe to re-run.   .\setup.ps1 [-NoModels]
param([switch]$NoModels)
$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $MyInvocation.MyCommand.Path
$HomeDir = if ($env:MONTAGE_HOME) { $env:MONTAGE_HOME } else { Join-Path $HOME ".montage-studio" }
$Venv = Join-Path $HomeDir "venv"; $Py = Join-Path $Venv "Scripts\python.exe"
function Say($m) { Write-Host "`n== $m" }

Say "tools"
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"; $env:Path = "$HOME\.local\bin;$env:Path" }
foreach ($t in @(@{c="ffmpeg";w="Gyan.FFmpeg"}, @{c="node";w="OpenJS.NodeJS.LTS"})) {
  if (-not (Get-Command $t.c -ErrorAction SilentlyContinue)) { winget install -e --id $t.w --accept-source-agreements --accept-package-agreements }
}

Say "python env ($Venv)"
New-Item -ItemType Directory -Force -Path $HomeDir | Out-Null
if (-not (Test-Path $Py)) { uv venv -q --python 3.12 $Venv }
$Extras = "extras"
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) { $Extras = "extras,cuda" }
uv pip install -q --python $Py torch torchaudio --index-url https://download.pytorch.org/whl/cpu   # Kokoro fallback only
uv pip install -q --python $Py -e "$Repo[$Extras]"     # onnxruntime-directml comes with it on Windows (any GPU)
& $Py -m playwright install chromium | Out-Null

Say "renderers (HyperFrames, three.js)"
Push-Location $Repo; npm install --silent --no-audit --no-fund; npx hyperframes telemetry disable | Out-Null; Pop-Location

Say "3D modelling (Sculta -> GLB for three.js scenes)"
$ScSrc = Join-Path $HomeDir "sculta"; $ScBin = Join-Path $HomeDir "bin"
if (Get-Command sculta -ErrorAction SilentlyContinue) { Write-Host "  sculta on PATH" }
elseif (Get-Command cargo -ErrorAction SilentlyContinue) {
  if (-not (Test-Path (Join-Path $ScSrc ".git"))) { git clone -q https://github.com/wrong-nebula/sculta.git $ScSrc }
  Push-Location $ScSrc; cargo build -q --release; Pop-Location
  New-Item -ItemType Directory -Force -Path $ScBin | Out-Null
  Copy-Item (Join-Path $ScSrc "target\release\sculta.exe"), (Join-Path $ScSrc "target\release\sculta-mcp.exe") $ScBin -Force
} else { Write-Host "  no Rust toolchain: models build with 'npx -y sculta-3d' (WASM). Native build: https://rustup.rs" }

if (-not $NoModels) { Say "models"; & $Py -m studio.cli setup-models --voice --music }
$envFile = Join-Path $HomeDir ".env"
if (-not (Test-Path $envFile)) { "# free keys: https://www.pexels.com/api/  https://pixabay.com/api/docs/`nPEXELS_API_KEY=`nPIXABAY_API_KEY=" | Out-File -Encoding utf8 $envFile }
Say "check"
& (Join-Path $Venv "Scripts\studio.exe") doctor --bench
Write-Host "`nReady. Command: $Venv\Scripts\studio.exe  (add it to PATH or call through the skill)"
