#!/usr/bin/env bash
# montage-studio setup for macOS / Linux. Safe to re-run.  Usage: bash setup.sh [--no-models] [--minimax]
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOME_DIR="${MONTAGE_HOME:-$HOME/.montage-studio}"; VENV="$HOME_DIR/venv"; PY="$VENV/bin/python"
OS="$(uname -s)"; ARCH="$(uname -m)"
say() { printf "\n== %s\n" "$*"; }

say "tools"
command -v uv >/dev/null || { curl -LsSf https://astral.sh/uv/install.sh | sh; export PATH="$HOME/.local/bin:$PATH"; }
if [ "$OS" = "Darwin" ]; then
  command -v brew >/dev/null || { echo "Install Homebrew first: https://brew.sh"; exit 1; }
  for p in ffmpeg node pango pkg-config; do brew list "$p" >/dev/null 2>&1 || brew install "$p"; done
else
  command -v ffmpeg >/dev/null || { echo "Install ffmpeg (e.g. sudo apt-get install -y ffmpeg)"; exit 1; }
  command -v node >/dev/null || { echo "Install Node.js 20+ (https://nodejs.org)"; exit 1; }
fi

say "python env ($VENV)"
mkdir -p "$HOME_DIR"; [ -x "$PY" ] || uv venv -q --python 3.12 "$VENV"
EXTRAS="extras"
[ "$OS" = "Darwin" ] && [ "$ARCH" = "arm64" ] && EXTRAS="extras,mac"
command -v nvidia-smi >/dev/null && EXTRAS="$EXTRAS,cuda"
if [ "$OS" = "Darwin" ]; then uv pip install -q --python "$PY" torch torchaudio
else uv pip install -q --python "$PY" torch torchaudio --index-url https://download.pytorch.org/whl/cpu; fi   # Kokoro fallback only
uv pip install -q --python "$PY" -e "$REPO[$EXTRAS]"
"$PY" -m playwright install chromium >/dev/null 2>&1 || echo "  (playwright browser not installed: screen demos will use Chrome if present)"

say "renderers (HyperFrames, three.js)"
(cd "$REPO" && npm install --silent --no-audit --no-fund)
(cd "$REPO" && npx hyperframes telemetry disable >/dev/null 2>&1 || true)

say "3D modelling (Sculta -> GLB for three.js scenes)"
SCULTA_SRC="${SCULTA_SRC:-$HOME_DIR/sculta}"; [ -x "$HOME/src/sculta/target/release/sculta" ] && SCULTA_SRC="$HOME/src/sculta"
if command -v sculta >/dev/null; then echo "  sculta on PATH: $(sculta --version)"
elif command -v cargo >/dev/null; then
  [ -d "$SCULTA_SRC/.git" ] || git clone -q https://github.com/wrong-nebula/sculta.git "$SCULTA_SRC"
  [ -x "$SCULTA_SRC/target/release/sculta" ] || (cd "$SCULTA_SRC" && cargo build -q --release)
  mkdir -p "$HOME_DIR/bin"; ln -sf "$SCULTA_SRC/target/release/sculta" "$HOME_DIR/bin/sculta"; ln -sf "$SCULTA_SRC/target/release/sculta-mcp" "$HOME_DIR/bin/sculta-mcp"
  echo "  $("$HOME_DIR/bin/sculta" --version) (native, $SCULTA_SRC)"
else echo "  no Rust toolchain: models build with 'npx -y sculta-3d' (WASM, Node 18+). For the native build install Rust: https://rustup.rs"; fi

say "models (4-bit on Apple Silicon)"
if [[ " $* " != *" --no-models "* ]]; then
  "$PY" -m studio.cli setup-models --voice --music $([[ " $* " == *" --minimax "* ]] && echo --minimax)
fi

mkdir -p "$HOME/.local/bin"; ln -sf "$VENV/bin/studio" "$HOME/.local/bin/studio"
[ -f "$HOME_DIR/.env" ] || printf "# free keys: https://www.pexels.com/api/  https://pixabay.com/api/docs/\nPEXELS_API_KEY=\nPIXABAY_API_KEY=\n" > "$HOME_DIR/.env"
say "check"
"$VENV/bin/studio" doctor --bench
echo; echo "Ready. Add stock keys in $HOME_DIR/.env (optional). Command: studio (in ~/.local/bin)"
