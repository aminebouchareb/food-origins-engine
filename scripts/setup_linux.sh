#!/usr/bin/env bash
# Ubuntu 22.04/24.04 cloud runner or Codex container. Usage: setup_linux.sh [--voices]
# Installs FFmpeg, eSpeak NG and Blender's runtime libraries, the official Blender build (checksum verified),
# and with --voices the open-source Kokoro narrator (CPU PyTorch).
set -euo pipefail
V=5.3.0; BASE=https://download.blender.org/release/Blender5.3
if [[ $(id -u) == 0 ]]; then S=(); else S=(sudo); fi
"${S[@]}" apt-get update -q
"${S[@]}" apt-get install -y -q ffmpeg espeak-ng curl xz-utils libgl1 libegl1 libx11-6 libxi6 libxrender1 libxxf86vm1 libxfixes3 libxkbcommon0 libsm6 libice6
mkdir -p "$HOME/.local/opt" "$HOME/.local/bin"
if [[ ! -x "$HOME/.local/opt/blender-$V-linux-x64/blender" ]]; then
  T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
  F=blender-$V-linux-x64.tar.xz
  curl -fsSL --retry 3 "$BASE/$F" -o "$T/$F"
  curl -fsSL --retry 3 "$BASE/blender-$V.sha256" | grep "$F" > "$T/sum"
  (cd "$T" && sha256sum -c sum)
  tar -xJf "$T/$F" -C "$HOME/.local/opt"
fi
ln -sfn "$HOME/.local/opt/blender-$V-linux-x64/blender" "$HOME/.local/bin/blender"
"$HOME/.local/bin/blender" -b --version | head -1
if [[ "${1:-}" == --voices ]]; then
  python3 -m pip install -q torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
  python3 -m pip install -q kokoro==0.9.4 misaki==0.9.4 spacy==3.8.18 transformers==5.24.1 huggingface_hub==2.4.0 numpy==2.4.6 soundfile pillow  # tested together
fi
