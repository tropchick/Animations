"""Run from the src folder with blender -b --factory-startup --python-exit-code 1 -P test_rig.py"""
import sys
from pathlib import Path
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig import build, relaxed, V, F, N

m = bpy.data.meshes.new('body')
m.from_pydata(V[:N].tolist(), [], F)
body = bpy.data.objects.new('body', m)
bpy.context.collection.objects.link(body)
bpy.ops.curve.primitive_bezier_curve_add()
cloth = bpy.context.object
cloth.data.bevel_depth = .01
bpy.ops.object.empty_add(location=(.03, -.126, 1.603))
eye = bpy.context.object
for frame, yaw in [(1, 0), (20, .22), (48, 0)]:
    eye.rotation_euler.z = yaw
    eye.keyframe_insert('rotation_euler', frame=frame)
arm = build(body, [cloth], [eye])
assert len(arm.pose.bones) == 163
assert cloth.type == 'MESH'
for mesh in (m, cloth.data):
    assert all(abs(sum(g.weight for g in v.groups)-1) < 1e-5 for v in mesh.vertices)
for frame in (1, 20, 48):
    bpy.context.scene.frame_set(frame)
    v = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
    error = max((i.co-Vector(V[i.index])).length for i in v)
    yaw = eye.matrix_world.to_euler().z
    if frame == 20:
        assert .05 < error < .1 and .65 < yaw < .73
    else:
        assert error < 1e-5 and abs(yaw) < 1e-5
relaxed(arm)
assert .70 < arm.pose.bones['finger2-3.L'].tail.z < .75
print('Rig tests passed')
