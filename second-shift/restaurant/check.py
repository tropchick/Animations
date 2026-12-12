"""Regression tests for the packed two-state environment, Blender 4.3."""
from pathlib import Path
import bpy

scene = bpy.context.scene
objects = scene.objects
assert scene.render.engine == 'CYCLES'
assert (scene.frame_start, scene.frame_end) == (1, 2)
assert scene.camera == objects['Hall']
cameras = [o.name for o in objects if o.type == 'CAMERA']
assert len(cameras) == 20 and all('.00' not in name for name in cameras), cameras
assert not any(o.type == 'ARMATURE' for o in objects)
assert not bpy.data.libraries
images = [im for im in bpy.data.images if im.source == 'FILE']
assert len(images) == 6 and all(im.packed_file for im in images)
assert {Path(im.filepath).stem for im in images} == {
    'burgers', 'combo', 'coffee', 'special', 'order', 'welcome'}
fonts = [f for f in bpy.data.fonts if f.filepath != '<builtin>']
assert fonts and all(f.packed_file for f in fonts)
for name, z in [('PROP_Cup_CounterEdge', 1.02), ('PROP_Cup_WindowEdge', .755),
                ('PROP_KraftBag_Hero', 1.02)]:
    o = objects[name]
    assert o.type == 'EMPTY' and o.children and abs(o.location.z - z) < 1e-5, name
glass = objects['Hero • glass']
assert glass.active_material.use_nodes
assert all(abs((glass.matrix_world @ v.co).x - 5.6) < .0001 for v in glass.data.vertices)
for frame in (1, 2):
    scene.frame_set(frame)
    day = frame == 1
    assert (objects['Sun'].data.energy > 0) == day
    assert (objects['Blue hour'].data.energy > 0) != day
    assert objects['Rain • catchlight beads'].hide_render == day
    assert objects['Kitchen fill'].data.energy > 0
    assert (scene.world.node_tree.nodes['Background'].inputs[1].default_value > 1) == day
scene.frame_set(1)
print(f'PASS | {len(objects)} objects, {len(cameras)} cameras, {len(images)} packed images')
