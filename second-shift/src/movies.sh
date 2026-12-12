#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p review
for mode in motion spin; do
 export OUT=$(mktemp -d)
 SPP=4 blender -t 3 -b hero.blend --python-exit-code 1 -P src/review.py -- "$mode"
 python src/denoise.py "$OUT"/*.png
 ffmpeg -loglevel error -y -framerate 24 -i "$OUT/%03d.png" -c:v libx264 -pix_fmt yuv420p -crf 16 -movflags +faststart "review/$mode.mp4"
done
