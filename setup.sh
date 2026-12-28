#!/usr/bin/env bash
# Gets a fresh Linux computer ready (Claude's cloud computers are one). Run it again after every restart; it skips what is there.
#   ./setup.sh          drawing, sound and voice tools
#   ./setup.sh words    also the speech recognition that checks every word (about 200 MB)
set -e
cd "$(dirname "$0")"
SUDO=""; [ "$(id -u)" = 0 ] || SUDO=sudo
if ! ldconfig -p | grep -q libEGL_mesa || ! command -v ffmpeg >/dev/null; then
  $SUDO apt-get update -q >/dev/null
  $SUDO apt-get install -y -q libegl1 libegl-mesa0 libgl1-mesa-dri $(command -v ffmpeg >/dev/null || echo ffmpeg) >/dev/null
fi
[ -x .venv/bin/python ] || python3 -m venv .venv || { $SUDO apt-get install -y -q python3-venv >/dev/null; python3 -m venv .venv; }
.venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt
if [ "$1" = words ] && [ ! -f models/sherpa-onnx-whisper-base.en/base.en-tokens.txt ]; then
  mkdir -p models; curl -fsSL -o models/m.tar.bz2 https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-base.en.tar.bz2
  tar xjf models/m.tar.bz2 -C models; rm models/m.tar.bz2
fi
echo "Ready. Try: python3 make.py sheet starter 1 build/try.png"
