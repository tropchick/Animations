"""Non-destructive Blender character inspection. Use one character per file."""
import argparse
import json
import math
from pathlib import Path
import sys
import bpy


def inspect(scene, frames):
    problems, notes = [], []
    meshes = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
    rigs = [o for o in scene.objects if o.type == 'ARMATURE']
    if not meshes:
        problems.append('No renderable mesh objects')
    if not rigs:
        problems.append('No armature')
    if not scene.camera:
        notes.append('No active camera in asset file')
    for img in bpy.data.images:
        if (img.users and img.source == 'FILE' and not img.packed_file
                and not Path(bpy.path.abspath(img.filepath, library=img.library)).is_file()):
            problems.append(f'Missing image {img.filepath}')
    assets = {}
    bound = 0
    for obj in meshes:
        data = obj.data
        keys = data.shape_keys
        assets[obj.name] = {
            'vertices': len(data.vertices),
            'faces': len(data.polygons),
            'materials': [slot.name for slot in obj.material_slots],
            'keys': list(keys.key_blocks.keys()) if keys else [],
        }
        if not obj.material_slots:
            notes.append(f'{obj.name}: no materials')
        for mod in obj.modifiers:
            if mod.type != 'ARMATURE' or not mod.show_render:
                continue
            if mod.object not in rigs:
                problems.append(f'{obj.name}: missing armature target')
                continue
            if not mod.use_vertex_groups or mod.use_bone_envelopes:
                notes.append(f'{obj.name}: envelope weights require manual check')
                continue
            names = {b.name for b in mod.object.data.bones if b.use_deform}
            ids = {g.index for g in obj.vertex_groups if g.name in names}
            sums = [sum(w.weight for w in v.groups if w.group in ids) for v in data.vertices]
            missing = sum(s <= 1e-6 for s in sums)
            if missing < len(sums):
                bound += 1
            if missing:
                notes.append(f'{obj.name}: {missing} vertices without deform weights')
            assets[obj.name]['weight_range'] = [min(sums, default=0), max(sums, default=0)]
    if not bound:
        problems.append('No mesh with deform-bone weights (check custom rig manually)')
    samples = {}
    initial = scene.frame_current, scene.frame_subframe
    try:
        for frame in frames:
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            samples[frame] = {}
            for obj in meshes:
                if obj.name not in bpy.context.view_layer.objects:
                    continue
                ev = obj.evaluated_get(graph)
                world = ev.matrix_world
                points = [world @ v.co for v in ev.data.vertices]
                if not points:
                    continue
                if any(not math.isfinite(c) for p in points for c in p):
                    problems.append(f'{obj.name} frame {frame}: nonfinite coordinates')
                    continue
                samples[frame][obj.name] = {
                    'bounds': [[min(axis), max(axis)] for axis in zip(*points)],
                    'vertex_count': len(points),
                }
    finally:
        scene.frame_set(initial[0], subframe=initial[1])
    return dict(blender=bpy.app.version_string, fps=scene.render.fps/scene.render.fps_base,
                rigs={rig.name: len(rig.data.bones) for rig in rigs},
                assets=assets, frames=samples, errors=problems, review=notes)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--frames', type=int, nargs='+')
    parser.add_argument('--strict', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    scene = bpy.context.scene
    report = inspect(scene, args.frames or sorted({scene.frame_start, scene.frame_end,
                                                  (scene.frame_start+scene.frame_end)//2}))
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    print(f"Audit: {len(report['errors'])} errors, {len(report['review'])} review items")
    if args.strict and report['errors']:
        raise RuntimeError('See ' + str(args.output))
