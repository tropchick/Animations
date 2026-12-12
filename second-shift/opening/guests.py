"""Background customers, tailored to the wide and reverse angles of shot 01.
Use the hero's CC0-derived skeleton and wardrobe meshes. No uniform or cap.
All motion is independent of the cashier, including when the cashier is posed.
"""
import bpy
from math import sin, cos, pi, radians
from mathutils import Euler, Matrix


def fabric(name, rgb, roughness=.67):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    p = mat.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = mat.diffuse_color
    p.inputs['Roughness'].default_value = roughness
    return mat


def articulate(rig, part, f, x=0, y=0, z=0):
    b = rig.pose.bones[part]
    basis = b.bone.matrix_local.to_quaternion()
    a = Euler(tuple(radians(v) for v in (x, y, z)), 'XYZ').to_quaternion()
    b.rotation_mode = 'QUATERNION'
    b.rotation_quaternion = basis.inverted() @ a @ basis
    b.keyframe_insert('rotation_quaternion', frame=f, group=part)


def gestures(rig, index):
    # Waiting at the pass, glancing at the menu, turning to the beep, ordering.
    turns = [
        [(1, -3, 5), (18, 8, 1), (39, 5, 0), (52, -2, -3), (87, -4, 3), (119, 1, 0)],
        [(1, 7, -13), (22, -9, -9), (34, -9, -10), (57, -6, -4), (112, 6, 1)],
        [(1, 4, 10), (34, 3, 12), (42, 0, 7), (54, -29, -7), (87, -25, -5)],
        [(1, 4, 5), (29, -5, 9), (40, -4, 7), (53, -3, 3), (75, 4, 8)]
    ][index]
    for f, yaw, dip in turns:
        articulate(rig, 'head', f, -dip * .8, sin(f * .08) * 2, yaw * .8)
        articulate(rig, 'neck02', f+2, -dip * .2, 0, yaw * .2)
        articulate(rig, 'spine02', f+4, -1.6 + 1.3*sin(.07*f+index),
                   1.5*sin(.06*f+index), yaw * .24)
    for side, sign in [('L', 1), ('R', -1)]:
        for f, lift in [(1, 0), (15+index*4, .44), (39, 1), (56, .28), (81, .21), (119, 0)]:
            if side == 'R':
                # Relaxed arm, reading menu, folded elbow, reaching toward kiosk.
                shoulder = [-7-8*lift, -7, -19, -36-12*lift][index]
                elbow = [17-16*lift, 28+5*lift, -44, -33+4*lift][index]
                close = [0, 0, 16, 5][index]
            else:
                shoulder = -3 - 3*lift
                elbow = 32 - 7*lift if index != 2 else -53
                close = 1 if index != 2 else 18
            yaw = -sign * [11, 6, 32, 44][index] if side == 'R' or index == 2 else 0
            articulate(rig, 'upperarm01.'+side, f+1, shoulder, sign*(27+1.6*lift), yaw)
            articulate(rig, 'lowerarm01.'+side, f+3, elbow, 0, -sign * close)


def add_guests():
    source = bpy.data.objects['Shift | Performer']
    scene = bpy.context.scene
    members = tuple(source.children)
    group = bpy.data.collections.new('Opening • waiting for lunch')
    scene.collection.children.link(group)
    added = []

    def store(o):
        group.objects.link(o)
        added.append(o)
        for f, value in [(1, False), (162, False), (163, True)]:
            o.hide_render = value
            o.keyframe_insert('hide_render', frame=f)
            o.hide_viewport = value
            o.keyframe_insert('hide_viewport', frame=f)
        o.hide_viewport = o.hide_render = False
        return o

    leather = fabric('Sling • walnut leather', (.106, .048, .022), .47)
    seam = fabric('Sling • folded piping', (.039, .015, .009))
    brass = fabric('Sling • brass', (.65, .35, .074), .28)
    brass.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .7
    specs = [
        # position, yaw, body proportions, shirt, trousers, cut, complexion
        ((.28, 2.77), -6, (.96, 1.02, .99), (.025,.119,.135), (.042,.046,.054), (.047,.021,.014), (.48,.23,.148)),
        ((-2.54, 2.85), 4, (1.14, 1.12, 1.067), (.38,.175,.064), (.025,.061,.084), (.093,.082,.069), (.205,.069,.036)),
        ((-.91, 1.44), 14, (.90, .92, .943), (.60,.48,.30), (.075,.050,.044), (.201,.074,.031), (.54,.278,.175)),
        ((-3.74, -.46), -3, (1.04, 1, 1.03), (.19,.037,.021), (.063,.084,.103), (.015,.009,.008), (.33,.142,.08)),
    ]
    for index, (pos, angle, scale, top, jeans, cut, flesh) in enumerate(specs):
        tag = 'Guest %02d • ' % (index+1)
        rig = source.copy()
        rig.animation_data_clear()
        rig.parent = None
        rig.matrix_parent_inverse = Matrix.Identity(4)
        rig.name = tag + 'FK'
        rig.rotation_mode = 'XYZ'
        rig.location = (*pos, .017*scale[2])
        rig.rotation_euler = (0, 0, pi + radians(angle))
        rig.scale = scale
        for b in rig.pose.bones:
            b.matrix_basis = Matrix.Identity(4)
        store(rig)
        gestures(rig, index)
        shirt = fabric(tag+'knit', top)
        cuffs = fabric(tag+'ribbing', tuple(.71*v for v in top))
        denim = fabric(tag+'denim', jeans)
        hair = fabric(tag+'hair', cut, .46)
        skin = fabric(tag+'skin', flesh, .53)
        keep = {'Shift':skin, 'Polo':shirt, 'Trousers':denim, 'Sleeve cuff':cuffs,
                'Collar':shirt, 'Collar stand':shirt, 'Sole':None, 'Shoe':None, 'Welt':None}
        for old in members:
            kind = old.name.split('.')[0]
            if kind not in keep or old.type != 'MESH':
                continue
            o = old.copy()
            o.name = tag + old.name
            o.animation_data_clear()
            o.parent = rig
            for mod in o.modifiers:
                if mod.type == 'ARMATURE':
                    mod.object = rig
                elif mod.type == 'SUBSURF':
                    mod.levels = mod.render_levels = int(kind != 'Shift')
            if keep[kind]:
                slot = o.material_slots[0]
                slot.link = 'OBJECT'
                slot.material = keep[kind]
            store(o)

        def loft(name, bone, material, count, rows, sample):
            d = bpy.data.meshes.new(tag + name)
            v = [sample(2*pi*i/count,j) for j in range(rows) for i in range(count)]
            faces = []
            for j in range(rows-1):
                for i in range(count):
                    k = j*count+i
                    h = j*count+(i+1)%count
                    faces.append((k,h,h+count,k+count))
            d.from_pydata(v, [], faces)
            d.materials.append(material)
            d.polygons.foreach_set('use_smooth', [True]*len(faces))
            o = bpy.data.objects.new(tag + name, d)
            b = rig.data.bones[bone]
            o.parent, o.parent_type, o.parent_bone = rig, 'BONE', bone
            o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0,b.length,0))).inverted()
            store(o)

        def scalp(a, j):
            t = j/20
            front = cos(a)
            hem = (1.598 + .052*front + .019*max(front,0)**3
                   + .006*sin(17*a+index) + .005*sin(35*a))
            volume = [1.035, .974, 1.08, 1.01][index]
            relief = 1+.017*sin(30*a+5*t)+.014*sin(14*a-4*t)+.012*sin(56*a+6*t)
            r = (.88+.14*sin(pi*t))*cos(t*pi/2)**.71 * volume * relief
            return (.094*r*sin(a)+.008*sin(3*t), -.046-.126*r*front,
                    hem+(1.739-hem)*sin(pi*t/2)+.005*sin(12*a+t)*sin(pi*t))
        loft('Cropped waves', 'head', hair, 120, 21, scalp)
        if index == 2:
            def knot(a,j):
                t = pi*(j/16-.5)
                r = .062*cos(t)*(1+.047*sin(12*a-4*t))
                return (r*sin(a),.060-r*cos(a),1.667+.052*sin(t))
            loft('Hair twist', 'head', hair, 56, 17, knot)
        if index in (0, 2):
            # A narrow cross-body strap rests over the shoulder and runs to a pouch.
            path = [(-.134,.034,1.016),(-.138,.111,1.076),(-.091,.122,1.154),
                    (-.017,.127,1.230),(.062,.116,1.326),(.119,.086,1.400),
                    (.135,.032,1.437),(.134,-.008,1.447),(.117,-.061,1.427),
                    (.082,-.081,1.384),(.043,-.104,1.331),(-.062,-.115,1.219),
                    (-.137,-.070,1.127),(-.153,.016,1.039)]
            def band(a,j):
                x,y,z = path[j]
                return (x+.024*sin(a), y-.005*cos(a), z-.008*sin(a))
            loft('Satchel strap', 'spine01', leather, 12, len(path), band)
            def pouch(a,j):
                def soft(k):
                    return (1 if k>0 else -1)*abs(k)**.53
                t = pi*(j/14-.5)
                width = .144*soft(sin(a))*soft(cos(t))
                return (width-.058, .125-.053*soft(cos(a))*soft(cos(t)),
                        1.096+.082*soft(sin(t))+.31*width)
            loft('Satchel', 'spine01', leather, 44, 15, pouch)
            for name, shift, size, material in [('Zip',0,.003,seam),('Pull',-.009,.006,brass)]:
                def trim(a,j):
                    x = -.16+(.213 if name=='Zip' else .025)*j/8
                    return (x,.176+size*cos(a),1.149+.31*x+shift+size*sin(a))
                loft(name,'spine01',material,10,9,trim)
    scene.frame_set(scene.frame_current)
    return added
