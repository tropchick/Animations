"""Regression test for the Shift actor in a disposable Blender process.

blender -b --disable-autoexec hero.blend --python-exit-code 1 -P src/test_face.py
No output files. Tests the 48-frame acting study, not shot-specific overrides.
All geometric comparisons use metres in head space unless otherwise noted.
"""
from math import degrees
from mathutils import Vector
import bpy


scene = bpy.context.scene
objects = scene.objects
rig = objects['Shift | Performer']
body = objects['Shift']
keys = body.data.shape_keys.key_blocks
focus = objects['Focus • world']
hair = objects['Groom • sable']
sides = ('left', 'right')
errors = []


def check(ok, label):
    if not ok:
        errors.append(label)


def evaluated(obj):
    return obj.evaluated_get(bpy.context.evaluated_depsgraph_get())


def head():
    arm = evaluated(rig)
    return arm.matrix_world @ arm.pose.bones['head'].matrix


def local(obj):
    return head().inverted() @ evaluated(obj).matrix_world


def vertex(obj, i):
    return evaluated(obj).data.vertices[i].co.copy()


def center(obj, index):
    # The first 37 eight-sided rings are the eyelid waterline, before lashes.
    return sum((vertex(obj, index*8+k) for k in range(8)), Vector()) / 8


def compare_keys(obj):
    driven = obj.data.shape_keys
    side = obj.name.rsplit('.', 1)[1]
    expected = {'eyebrows-'+side+'-'+pose for pose in ('up', 'inner-up', 'extern-up', 'down')}
    if 'lashes' in obj.name:
        expected.update('eye-'+side+'-'+pose for pose in ('closure', 'slit', 'opened-up'))
    check(expected.issubset(driven.key_blocks.keys()), obj.name+' missing key')
    for key in driven.key_blocks[1:]:
        check(abs(key.value - keys[key.name].value) < 1e-5,
              f'{obj.name} driver {key.name} at {scene.frame_current}')
    check(all(f.driver.is_valid for f in driven.animation_data.drivers),
          f'{obj.name} invalid driver')


def check_skin():
    images = [node for node in body.data.materials[0].node_tree.nodes
              if node.type == 'TEX_IMAGE' and node.outputs[0].is_linked]
    check(bool(images), 'missing linked skin image')
    check('HM08' in body.data.uv_layers, 'missing skin UV')
    for node in images:
        img = node.image
        check(img and img.packed_file and img.packed_file.size > 0
              and min(img.size) >= 2048, 'missing packed 2K skin')
        if img:
            print('Skin:', img.name, tuple(img.size), 'packed:', bool(img.packed_file))


def visible_eye(eye, first):
    """Sample actual subdivided skin vs globe independently of lash geometry.

    21x11 rays at 1 mm spacing from a frontal view in animated head space.
    Compare surface depth in world space even if one object is scaled.
    """
    axes = (head() @ first.inverted()).to_3x3()
    direction = (axes @ Vector((0, 1, 0))).normalized()
    globe = evaluated(eye)
    skin = evaluated(body)

    def caster(obj):
        matrix = obj.matrix_world.copy()
        inv = matrix.inverted()
        ray = inv.to_3x3() @ direction

        def distance(origin):
            ok, point, _, _ = obj.ray_cast(inv @ origin, ray)
            return (matrix @ point - origin).length if ok else float('inf')
        return distance

    skin_depth = caster(skin)
    globe_depth = caster(globe)
    exposed = 0
    for x in range(-10, 11):
        for z in range(-5, 6):
            origin = globe.matrix_world.translation + axes @ Vector((x*.001, -.08, z*.001))
            exposed += globe_depth(origin) < skin_depth(origin)
    return exposed


def check_take():
    scene.frame_set(1)
    first = head()
    rest = local(hair)
    check(hair.parent == rig and hair.parent_bone == 'head'
          and len(hair.data.curves) > 0, 'hair parenting or empty groom')
    check(not focus.parent, 'world focus parented')
    max_angle = max_drift = 0
    opened = {}
    for frame in (1, 9, 10, 11, 12, 13, 14, 15, 16, 20, 33, 48):
        scene.frame_set(frame)
        if frame == 20:
            turn = degrees((first.inverted() @ head()).to_quaternion().angle)
            check(turn > 15, 'turn missing')
            print('Head turn (deg):', round(turn, 3))
        drift = rest.inverted() @ local(hair)
        # Measure a 10 cm basis as well as the origin to catch axial slip.
        for point in (Vector(), Vector((.1, 0, 0)), Vector((0, .1, 0)), Vector((0, 0, .1))):
            max_drift = max(max_drift, (drift @ point - point).length)
        gaps = []
        for side in sides:
            eye = objects['Gaze.'+side]
            check(any(c.type == 'DAMPED_TRACK' and c.target == focus for c in eye.constraints),
                  eye.name+' has no shared focus')
            if frame in (1, 12, 13, 20):
                visible = visible_eye(eye, first)
                closed = frame in (12, 13)
                print('Frame', frame, side, 'exposed eye samples:', visible, '/ 231')
                check(visible == 0 if closed else visible > 70,
                      f'{side} unexpected globe exposure, frame {frame}')
            m = evaluated(eye).matrix_world
            forward = m.to_3x3() @ Vector((0, -1, 0))
            direction = evaluated(focus).matrix_world.translation - m.translation
            max_angle = max(max_angle, degrees(forward.angle(direction)))
            top = objects['Upper lashes.'+side]
            bottom = objects['Lower lashes.'+side]
            for obj in (top, bottom):
                compare_keys(obj)
                check(obj.parent == rig and obj.parent_bone == 'head', obj.name+' detached')
            blink = keys['eye-'+side+'-closure'].value
            gap = center(top, 18).z - center(bottom, 18).z
            gaps.append(round(gap*1000, 3))
            if gap < -.0005:
                print(f'Review: {side} waterline overlap in projection {-1000*gap:.2f} mm')
            if frame == 1:
                opened[side] = gap
                check(gap > .005, side+' not open')
            if frame in (10, 16, 48):
                check(blink < .001 and abs(gap-opened[side]) < .0001, side+' reopening')
            if frame in (11, 14, 15):
                check(0 < blink < 1 and -.002 < gap < opened[side], side+' blink transition')
            if frame in (12, 13):
                check(blink > .999 and abs(gap) < .002, side+' blink closure')
        if 10 <= frame <= 16:
            print('Frame', frame, 'lid gap L/R (mm):', gaps)
    print('Peak aim error (deg):', round(max_angle, 5), 'groom drift (mm):', round(max_drift*1000, 5))
    check(max_angle < .05, 'gaze misses shared point')
    check(max_drift < .0001, 'groom detached in turn')


def check_brows():
    scene.frame_set(20)
    for side in sides:
        brow = objects['Brow.'+side]
        check(brow.parent == rig and brow.parent_bone == 'head', brow.name+' detached')
        for pose in ('slit', 'opened-up'):
            channel = keys['eye-'+side+'-'+pose]
            channel.value = .65
            bpy.context.view_layer.update()
            for prefix in ('Upper lashes.', 'Lower lashes.'):
                compare_keys(objects[prefix+side])
            channel.value = 0
            bpy.context.view_layer.update()
        for action in ('up', 'inner-up', 'extern-up', 'down'):
            channel = keys['eyebrows-'+side+'-'+action]
            before = [v.co.copy() for v in evaluated(brow).data.vertices]
            channel.value = .75
            bpy.context.view_layer.update()
            for prefix in ('Brow.', 'Upper lashes.', 'Lower lashes.'):
                compare_keys(objects[prefix+side])
            movement = max((v.co-p).length for v, p in zip(evaluated(brow).data.vertices, before))
            print(brow.name, action, 'peak motion (mm):', round(movement*1000, 3))
            check(movement > .0001, brow.name+' static on '+action)
            channel.value = 0
            bpy.context.view_layer.update()


def check_mouth():
    scene.frame_set(20)
    upper = objects['Maxilla | Crowns']
    lower = objects['Mandible | Crowns']
    tooth = local(lower)
    fixed = local(upper)
    for part in (upper, lower):
        check(part.parent == rig and part.parent_bone == 'head', part.name+' detached')
    for opening in (.5, 1, 0):
        keys['mouth-open'].value = opening
        bpy.context.view_layer.update()
        for part in ('Crowns', 'Gums', 'Tongue'):
            obj = objects['Mandible | '+part]
            rot = (tooth.inverted() @ local(obj)).to_euler()
            check(abs(rot.x - .388*opening) < 1e-4, obj.name+' jaw mismatch')
        upper_delta = fixed.inverted() @ local(upper)
        check(upper_delta.translation.length < 1e-5 and
              upper_delta.to_quaternion().angle < 1e-4, 'upper teeth drift')
        print('Mouth open:', opening, 'lower crown rotation (deg):',
              round(degrees((tooth.inverted() @ local(lower)).to_euler().x), 3))


def run():
    initial = scene.frame_current, scene.frame_subframe
    saved = [(k, k.value) for k in keys
             if k.name.startswith(('eyebrows-', 'eye-')) or k.name == 'mouth-open']
    try:
        check_skin()
        check_take()
        check_brows()
        check_mouth()
    finally:
        for key, value in saved:
            key.value = value
        scene.frame_set(initial[0], subframe=initial[1])
    if errors:
        raise AssertionError(sorted(set(errors)))
    print('Face regression OK')


if __name__ == '__main__':
    run()
