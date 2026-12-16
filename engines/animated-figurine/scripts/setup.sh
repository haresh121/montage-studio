#!/usr/bin/env bash
# One-time setup (safe to re-run). Creates a uv Python 3.11 env shared by the video skills at ~/.shortvoice/venv,
# installs LuxTTS (voice cloning), Kokoro (backup voices), faster-whisper (word timing / checks), MusicGen (music),
# cairo/OpenCV/Pillow, three.js + puppeteer-core for the render route, reports Sculta (3D models) and headless Chrome,
# and unpacks the CC0 SFX kit into ./sfxkit of the current project folder.
set -euo pipefail
VENV="${SHORTVOICE_HOME:-$HOME/.shortvoice}/venv"; PY="$VENV/bin/python"
command -v uv >/dev/null || { echo "installing uv"; curl -LsSf https://astral.sh/uv/install.sh | sh; export PATH="$HOME/.local/bin:$PATH"; }
command -v ffmpeg >/dev/null || { echo "ffmpeg missing: macOS 'brew install ffmpeg', Debian/Ubuntu 'sudo apt-get install -y ffmpeg'"; exit 1; }
[ -x "$PY" ] || uv venv -q --python 3.11 "$VENV"
if ! "$PY" -c "import zipvoice, kokoro, faster_whisper, cairo, cv2, transformers" 2>/dev/null; then
  if [ "$(uname -s)" = "Darwin" ]; then uv pip install -q --python "$PY" torch torchaudio
  else uv pip install -q --python "$PY" torch torchaudio --index-url https://download.pytorch.org/whl/cpu; fi
  uv pip install -q --python "$PY" "git+https://github.com/ysharma3501/LuxTTS.git" kokoro "misaki[en]" soundfile faster-whisper \
     "transformers<=4.57.6" pycairo opencv-python-headless pillow numpy librosa \
     "en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"
fi
# MusicGen on the Apple GPU when this is an Apple Silicon Mac (falls back to transformers elsewhere)
if [ "$(uname -s)" = "Darwin" ] && [ "$(uname -m)" = "arm64" ]; then "$PY" -c "import mlx_audiocraft" 2>/dev/null || uv pip install -q --python "$PY" mlx-audiocraft || true; fi
# render route: three + puppeteer-core shared at ~/.shortvoice/node (render.mjs also falls back to the studio repo's node_modules)
NODE_DIR="${SHORTVOICE_HOME:-$HOME/.shortvoice}/node"
if command -v node >/dev/null && [ ! -d "$NODE_DIR/node_modules/three" ]; then mkdir -p "$NODE_DIR" && npm install --prefix "$NODE_DIR" --silent three@0.187 puppeteer-core >/dev/null; fi
# Sculta (models/*.sculta -> assets/models/*.glb): report what engines/sculta/build.py will use
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
if [ -f "$REPO/engines/sculta/build.py" ]; then
  python3 -c "import sys; sys.path.insert(0, '$REPO/engines/sculta'); import build; c = build.find(); print('sculta:', ' '.join(c) if c else 'missing (set SCULTA=/path/to/sculta, or install Node 18+ for npx sculta-3d)')"
else
  s="$(command -v sculta || true)"; [ -z "$s" ] && [ -x "$HOME/src/sculta/target/release/sculta" ] && s="$HOME/src/sculta/target/release/sculta"; echo "sculta: ${s:-missing}"
fi
# headless Chrome for render.mjs: an installed Chrome, else the headless shell hyperframes / puppeteer downloaded
chrome=""; for c in "${CHROME_PATH:-}" "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" /usr/bin/google-chrome /usr/bin/chromium \
  $(ls -d "$HOME"/.cache/hyperframes/chrome/chrome-headless-shell/*/*/chrome-headless-shell "$HOME"/.cache/puppeteer/chrome-headless-shell/*/*/chrome-headless-shell 2>/dev/null | sort -r); do
  [ -n "$c" ] && [ -x "$c" ] && { chrome="$c"; break; }; done
echo "chrome: ${chrome:-missing (run 'npx hyperframes doctor' once, or set CHROME_PATH)}"
if [ ! -f sfxkit/sounds.json ]; then npm pack @fastmotion/sfx --silent >/dev/null && mkdir -p sfxkit && tar xzf fastmotion-sfx-*.tgz -C sfxkit --strip-components=1 && rm -f fastmotion-sfx-*.tgz; fi
"$PY" -c "import zipvoice, kokoro, faster_whisper, cairo, cv2; print('setup ok:', '$PY')"
