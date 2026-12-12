#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
base="${1:-$(mktemp -d)}"
mkdir -p "$base"
printf "HD render directory: %s\n" "$base"
for part in day inserts close; do
    "${BLENDER_PYTHON:-python3}" render_hd.py "$base" "$part" >"$base/$part.log" 2>&1 || { tail -20 "$base/$part.log"; exit 1; }
done
python3 edit.py "$base" --hd
python3 verify.py --hd
