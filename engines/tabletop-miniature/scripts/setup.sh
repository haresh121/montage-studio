#!/usr/bin/env bash
# One-time setup (safe to re-run). Creates a uv Python 3.11 env shared by the video skills at ~/.shortvoice/venv,
# installs LuxTTS (voice cloning), Kokoro (backup voices), faster-whisper (word timing / checks), MusicGen (music),
# cairo/OpenCV/Pillow, three.js + puppeteer for the fallback route, and unpacks the CC0 SFX kit into ./sfxkit of the current project folder.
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
# three.js fallback route: three + puppeteer-core shared at ~/.shortvoice/node (uses an installed Chrome)
NODE_DIR="${SHORTVOICE_HOME:-$HOME/.shortvoice}/node"
if command -v node >/dev/null && [ ! -d "$NODE_DIR/node_modules/three" ]; then mkdir -p "$NODE_DIR" && npm install --prefix "$NODE_DIR" --silent three@0.187 puppeteer-core >/dev/null; fi
# Blender (default route): report what is available
for b in "$(command -v blender || true)" /Applications/Blender.app/Contents/MacOS/Blender; do [ -n "$b" ] && [ -x "$b" ] && { echo "blender: $b"; break; }; done
if [ ! -f sfxkit/sounds.json ]; then npm pack @fastmotion/sfx --silent >/dev/null && mkdir -p sfxkit && tar xzf fastmotion-sfx-*.tgz -C sfxkit --strip-components=1 && rm -f fastmotion-sfx-*.tgz; fi
"$PY" -c "import zipvoice, kokoro, faster_whisper, cairo, cv2; print('setup ok:', '$PY')"
