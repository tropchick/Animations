#!/usr/bin/env bash
# Preview from the same assets used for the editable file.
set -euo pipefail
cd "$(dirname "$0")"
base="${1:-$(mktemp -d)}"
mkdir -p "$base"
base="$(realpath "$base")"
command -v oidnDenoise >/dev/null
command -v ffmpeg >/dev/null
command -v blender >/dev/null
printf 'Rendering under %s\n' "$base"
render_range() {
    local group=$1
    shift
    OUT="$base/opening-$group" blender -t 3 -b --disable-autoexec \
        ../restaurant/restaurant.blend --python-exit-code 1 -P take.py -- "$@"
}
unset INSERTS CLOSE SOLO SAVE
export W="${W:-216}"
export STEP="${STEP:-2}"
case "$STEP" in
    1) extra=(--ones) ;;
    2) extra=() ;;
    *) echo "Use STEP=1 or STEP=2"; exit 1 ;;
esac
SPP="${SPP:-3}" render_range day 1-60
SOLO=1 CLOSE=1 SPP="${SPP:-4}" render_range hero 61-126
SOLO=1 CLOSE=1 SPP="${SPP:-4}" render_range lift 127-162 163-216 325-360
INSERTS=1 SPP="${SPP:-3}" render_range night 217-276
INSERTS=1 SPP="${SPP:-3}" STEP=1 render_range cup 277-324
python3 edit.py "$base" "${extra[@]}"
