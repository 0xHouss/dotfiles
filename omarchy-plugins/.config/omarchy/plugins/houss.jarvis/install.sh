#!/bin/bash
# Set up Jarvis: a Python virtualenv, the wake word and voice models, the
# `jarvis` command, and the houss-jarvis user service. Safe to run again.
#
#   ./install.sh            install, enable and start
#   ./install.sh --no-start install and enable without starting
set -euo pipefail

here="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
data="${XDG_DATA_HOME:-$HOME/.local/share}/houss-jarvis"
venv="$data/venv"
models="$data/models"
python=/usr/bin/python3

# Pinned so a new upload can't change what listens to the microphone.
hey_claude_rev=0dea8e4d7c7814a8f6d6168e41bff70f7d8858e6
hey_claude_sha256=fe44a8d9c90f55b15b833ed63b97c6be1567d7a77129dd4e0e5fa3f73b23a8b4
kokoro_url=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
kokoro_files=(
  "kokoro-v1.0.onnx 7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"
  "voices-v1.0.bin bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"
)
piper_voice=en_GB-alan-medium

# fetch URL DEST SHA256: download unless DEST already has that checksum.
fetch() {
  if ! echo "$3  $2" | sha256sum --check --status 2>/dev/null; then
    curl -fL --progress-bar -o "$2.part" "$1"
    echo "$3  $2.part" | sha256sum --check --quiet
    mv "$2.part" "$2"
  fi
}

step() { printf '\033[1m==> %s\033[0m\n' "$*"; }

for tool in uv pw-record pw-play superwhisper claude; do
  command -v "$tool" >/dev/null || { echo "missing: $tool" >&2; exit 1; }
done

step "Python environment in $venv"
[ -x "$venv/bin/python" ] || uv venv --quiet --python "$python" "$venv"
VIRTUAL_ENV="$venv" uv pip install --quiet \
  'kokoro-onnx==0.6.*' 'piper-tts==1.8.*' 'onnxruntime>=1.20' numpy scipy scikit-learn tqdm requests
# openWakeWord 0.6 declares tflite-runtime, which has no wheels for this Python;
# Jarvis only uses its ONNX path, so install it without dependencies.
VIRTUAL_ENV="$venv" uv pip install --quiet --no-deps 'openwakeword==0.6.0'

step "Wake word models"
"$venv/bin/python" -c 'import openwakeword.utils as u; u.download_models(["hey_jarvis"])' 2>&1 | grep -v '%|' || true
mkdir -p "$models/voices"
fetch "https://huggingface.co/gdiamos/hey-claude/resolve/$hey_claude_rev/hey_claude.onnx" \
  "$models/hey_claude.onnx" "$hey_claude_sha256"

step "Kokoro voice model (about 350 MB)"
mkdir -p "$models/kokoro"
for entry in "${kokoro_files[@]}"; do
  read -r name sum <<<"$entry"
  fetch "$kokoro_url/$name" "$models/kokoro/$name" "$sum"
done

step "Piper fallback voice: $piper_voice (about 60 MB)"
if [ ! -f "$models/voices/$piper_voice.onnx" ]; then
  "$venv/bin/python" -m piper.download_voices --download-dir "$models/voices" "$piper_voice"
fi

step "jarvis command and user service"
mkdir -p "$HOME/.local/bin"
ln -sfn "$here/jarvis" "$HOME/.local/bin/jarvis"
systemctl --user link "$here/houss-jarvis.service" >/dev/null
systemctl --user daemon-reload
systemctl --user enable houss-jarvis.service >/dev/null 2>&1 || true
if [ "${1:-}" != "--no-start" ]; then
  systemctl --user restart houss-jarvis.service
  echo "Started. Say \"hey Claude\" (or \"hey Jarvis\"). Logs: journalctl --user -u houss-jarvis -f"
fi
