#!/bin/bash
# Render each mode into an independent temporary directory.
set -eu
cd "$(dirname "$0")/.."
mkdir -p review
export GUIDED=1
for mode in "${@:-take}"; do
 export OUT=$(mktemp -d)
 case "$mode" in
   take) samples=5; name=motion ;;
   spin) samples=4; name=spin ;;
   *) echo "Use take or spin" >&2; exit 2 ;;
 esac
 SPP=${SPP:-$samples} blender -t 3 -b --disable-autoexec hero.blend --python-exit-code 1 -P src/review.py -- "$mode"
 ffmpeg -loglevel error -y -framerate 24 -i "$OUT/%03d.png" -c:v libx264 -pix_fmt yuv420p -crf 15 -movflags +faststart "review/$name.mp4"
 echo "$OUT -> review/$name.mp4"
done
