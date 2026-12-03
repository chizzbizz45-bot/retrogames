#!/usr/bin/env bash
# One-time setup: Python packages + Real-ESRGAN model weights. Safe to re-run.
set -e
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { echo "ffmpeg is required (apt-get install -y ffmpeg / brew install ffmpeg)"; exit 1; }
pip install -q -r requirements.txt
pip install -q torch --index-url https://download.pytorch.org/whl/cpu
mkdir -p models
for m in realesr-animevideov3 realesr-general-x4v3; do
  [ -s models/$m.pth ] || curl -sL --retry 3 -o models/$m.pth https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/$m.pth
done
echo "setup ok"
