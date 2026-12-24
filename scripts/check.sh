#!/usr/bin/env bash
# Rebuild and render quick check frames, then tile: check.sh OUTNAME COLS HEIGHT FRAMELIST(comma) [preset]
set -euo pipefail
cd "$(dirname "$0")/.."
B=${BLENDER:-/d/AI/Blender/blender.exe}; PY=${PYTHON:-/d/AI/envs/wan2gp/Scripts/python.exe}; E=${EPISODE:-potato_chips}; O=output/$E/draft
[[ -n "${NOBUILD:-}" ]] || "$B" -b --python-exit-code 1 --python engine/build.py -- --episode episodes/$E --out $O 2>&1 | grep -E "Error|line [0-9]+|BUILT" || true
"$B" -b $O/episode.blend --python-exit-code 1 --python engine/render.py -- --frames "$4" --out "$O/chk_$1" --preset "${5:-check}" --force 2>&1 | grep -E "Error|RENDERED" || true
"$PY" scripts/contact.py "$O/chk_$1" "$O/$1.jpg" "$2" "$3" ${4//,/ }
