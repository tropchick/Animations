#!/usr/bin/env bash
# Synthetic data to test diagnostics and camera placement only.
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
base=(blender -b --factory-startup --disable-autoexec --python-exit-code 17)
if "${base[@]}" -P audit.py -- "$work/bad.json" --strict; then
    echo "Expected missing rig to fail" >&2
    exit 1
else
    test "$?" -eq 17
fi
python3 -c 'import json,sys; assert "No armature" in json.load(open(sys.argv[1]))["errors"]' "$work/bad.json"
"${base[@]}" --python-expr '
import bpy
obj = bpy.data.objects["Cube"]
bpy.ops.object.armature_add()
rig = bpy.context.object
group = obj.vertex_groups.new(name=rig.data.bones[0].name)
group.add(list(range(8)), 1.0, "REPLACE")
obj.modifiers.new("Deform", "ARMATURE").object = rig
' -P audit.py -- "$work/ok.json" --frames 1 4 --strict
"${base[@]}" --python-expr '
import bpy
s=bpy.context.scene
s.render.engine="CYCLES"
s.cycles.samples=1
s.cycles.use_denoising=False
' -P coverage.py -- "$work/ok" --target 0 0 0 --height 5 --count 2 --size 32
test -s "$work/ok/view-0000.png"
test -s "$work/ok/view-0001.png"
echo "OK"
