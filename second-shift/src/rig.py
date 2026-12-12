"""CC0 MakeHuman joints, normalized weights and editable FK animation."""
from collections import defaultdict
import json
from math import radians
import bpy
from mathutils import Quaternion, Vector, Matrix
from mathutils.kdtree import KDTree
from base import V, F, N, D


def skeleton():
    source = json.loads((D / 'rigs/default.mhskel').read_text())
    joints = {key: Vector(V[idx].mean(axis=0)) for key, idx in source['joints'].items()}
    armature = bpy.data.armatures.new('Shift | FK')
    rig = bpy.data.objects.new('Shift | Performer', armature)
    bpy.context.collection.objects.link(rig)
    rig.show_in_front = True
    armature.display_type = 'STICK'
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for name, spec in source['bones'].items():
        bone = armature.edit_bones.new(name)
        bone.head, bone.tail = joints[spec['head']], joints[spec['tail']]
        if spec['rotation_plane'] in source['planes']:
            p, q, r = (joints[k] for k in source['planes'][spec['rotation_plane']])
            normal = (q-p).cross(r-p)
            if normal.length > 1e-8:
                bone.align_roll(normal.normalized())
    for name, spec in source['bones'].items():
        if spec['parent']:
            armature.edit_bones[name].parent = armature.edit_bones[spec['parent']]
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig


def attach(rig, obj, bone):
    parent = rig.pose.bones[bone]
    pivot = rig.matrix_world @ parent.matrix @ Matrix.Translation((0, parent.length, 0))
    obj.parent = rig
    obj.parent_type = 'BONE'
    obj.parent_bone = bone
    # Keep local F-curves (notably gaze) in their original axes.
    obj.matrix_parent_inverse = pivot.inverted()


def bind(rig, body, clothes):
    raw = json.loads((D / 'rigs/default_weights.mhw').read_text())['weights']
    weights = [dict() for _ in range(N)]
    for name, rows in raw.items():
        for i, amount in rows:
            if i < N and amount > 0:
                weights[i][name] = amount
    tree = KDTree(N)
    for i, coord in enumerate(V[:N]):
        tree.insert(coord, i)
    tree.balance()

    def sample(coord):
        # Blend across adjacent topology so seams follow the same skin.
        result = defaultdict(float)
        for _, i, d in tree.find_n(coord, 4):
            for name, w in weights[i].items():
                result[name] += w / (1e-8 + d*d)
        return result

    bpy.ops.object.select_all(action='DESELECT')
    curves = [o for o in clothes if o.type == 'CURVE' and not o.parent]
    if curves:
        for obj in curves:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = curves[0]
        bpy.ops.object.convert(target='MESH')
    for obj in [body, *clothes]:
        if obj.type != 'MESH' or obj.parent:
            continue
        groups = {}
        world = obj.matrix_world.copy()
        for v in obj.data.vertices:
            row = weights[v.index] if obj == body and v.index < N else sample(world @ v.co)
            total = sum(row.values())
            for key, amount in row.items():
                if key not in groups:
                    groups[key] = obj.vertex_groups.get(key) or obj.vertex_groups.new(name=key)
                groups[key].add([v.index], amount/total, 'REPLACE')
        skin = obj.modifiers.new('Performer | Skin', 'ARMATURE')
        skin.object = rig
        skin.use_deform_preserve_volume = True
        obj.modifiers.move(len(obj.modifiers)-1, 0)
        obj.parent = rig
        obj.matrix_world = world


def pose(rig, name, frame, axis, degrees):
    """Apply rotation in armature rest coordinates, independent of bone roll."""
    bone = rig.pose.bones[name]
    basis = bone.bone.matrix_local.to_quaternion()
    q = basis.inverted() @ Quaternion(axis, radians(degrees)) @ basis
    q.make_compatible(bone.rotation_quaternion)
    bone.rotation_mode = 'QUATERNION'
    bone.rotation_quaternion = q
    bone.keyframe_insert('rotation_quaternion', frame=frame, group=name)


def animate(rig):
    for frame, amount in [(1, 0), (6,.12), (21,1), (28,.91), (45,.03), (48,0)]:
        pose(rig, 'spine02', frame, (1,0,0), -.54*amount)
        pose(rig, 'spine01', frame, (1,0,0), -.41*amount)
        for side, sign in [('L', 1), ('R', -1)]:
            pose(rig, 'clavicle.'+side, frame, (0,1,0), -.95*sign*amount)
            pose(rig, 'upperarm01.'+side, frame, (0,1,0), .73*sign*amount)
    for name, delay, yaw in [('head', 0, 15), ('neck03',1,5), ('neck02',2,4),
                             ('neck01',3,2), ('spine03',5,2.4)]:
        for t, factor in [(1,0),(8,0),(13,.37),(20,1),(24,.96),(30,.94),
                          (39,.12),(43,0)]:
            pose(rig, name, t+delay, (.095,-.05,1), yaw*factor)
    rig.animation_data.action.name = 'Shift | Hear the room'
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start, scene.frame_end = 1, 48
    scene.frame_set(1)


def build(body, clothes, headobjects):
    rig = skeleton()
    bpy.context.view_layer.update()
    bind(rig, body, list(clothes))
    bpy.context.view_layer.update()
    for obj in headobjects:
        if not obj.parent:
            attach(rig, obj, 'head')
    animate(rig)
    return rig


def relaxed(rig):
    """Optional hanging arms variant. Apply once after build(), before keying props."""
    for side, sign in [('L', 1), ('R', -1)]:
        for t, amount in [(1, 0), (6,.12), (21,1), (28,.91), (45,.03), (48,0)]:
            pose(rig, 'upperarm01.'+side, t, (0,1,0), sign*(24+.73*amount))
            pose(rig, 'lowerarm01.'+side, t, (1,0,0), 39-.8*amount)
        pose(rig, 'finger1-1.'+side, 1, (0, 1, -1), -17*sign)
        pose(rig, 'finger1-2.'+side, 1, (1, 0, 0), 12)
        for digit in range(2, 6):
            for joint, factor in enumerate((.5, 1, .6),1):
                name = f'finger{digit}-{joint}.{side}'
                pose(rig, name, 1, (.46*sign, .65, -.51), sign*factor*(7+2*digit))
    bpy.context.scene.frame_set(1)
