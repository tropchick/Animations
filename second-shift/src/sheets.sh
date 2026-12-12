#!/bin/bash
# Contact sheets from real Cycles renders. Baseline is build 01 on this branch.
set -eu
cd "$(dirname "$0")/../review"
out=$(mktemp -d)
for name in front profile three; do
    git show "1ee0fba7ca5ee2b6548d83138c47cd1c1f440eab:second-shift/review/$name.png" > "$out/$name.png"
done
magick montage "$out"/{front,profile,three}.png front.png profile.png three.png -tile 3x2 -background '#091b25' -geometry '360x432+3+3' comparison.png
magick montage front.png profile.png three.png detail.png full.png back.png hand-1.png hand1.png smile.png alarm.png frown.png blink.png -tile 4x3 -background '#091b25' -geometry '272x328+2+2' sheet.png
magick montage eye.png eye13.png -tile 1x2 -background '#091b25' -geometry '+0+2' eyelids.png
