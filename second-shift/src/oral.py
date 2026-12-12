"""Anterior dentition fitted to the Shift face. Dimensions below are mm."""
import math
from math import sin, cos, pi, exp

HINGE = (0, -74, 1560)


def follow_jaw(obj, keys):
    """Match the MakeHuman jaw poses. Rotation stays in head space."""
    obj.location = [a/1000 for a in HINGE]
    driver = obj.driver_add('rotation_euler', 0).driver
    terms = []
    for name, amount in [('open', .388), ('part-later', .049),
                         ('upward-retraction', .061), ('depression-retraction', .054),
                         ('parling', .024), ('protusion', .039)]:
        key = keys.key_blocks.get('mouth-'+name)
        if key is not None:
            variable = driver.variables.new()
            variable.name = 'jaw'+str(len(terms))
            variable.type = 'SINGLE_PROP'
            target = variable.targets[0]
            target.id_type = 'KEY'
            target.id = keys
            target.data_path = key.path_from_id('value')
            terms.append(f'{amount}*{variable.name}')
    driver.expression = 'min(0.47,'+'+'.join(terms)+')'


def build(body, mesh, mat, curve):
    keys = body.data.shape_keys
    lining = mat('Mucosa', (.105,.014,.013), .48)
    slot = len(body.data.materials)
    body.data.materials.append(lining)
    # Continuous buccal lining already present in HM 19158 topology.
    for face in body.data.polygons:
        if all(520 <= i <= 710 or 7267 <= i <= 7433 for i in face.vertices):
            face.material_index = slot
    enamel = mat('Warm enamel', (.66,.575,.455), .3)
    gingiva = mat('Gingiva', (.27,.055,.05), .43)
    tissue = mat('Tongue', (.32,.063,.071), .38)
    # Faint warm indirect fill compensates for the preview's short bounce budget.
    for material, strength in [(tissue,.065), (lining,.033), (gingiva,.026)]:
        shader = material.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Emission Color'].default_value = material.diffuse_color
        shader.inputs['Emission Strength'].default_value = strength
    nodes = tissue.node_tree.nodes
    links = tissue.node_tree.links
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(nodes.new('ShaderNodeTexCoord').outputs['Generated'], sep.inputs[0])
    fade = nodes.new('ShaderNodeMapRange')
    fade.inputs['From Max'].default_value = .51
    fade.inputs['To Min'].default_value = .07
    fade.inputs['To Max'].default_value = .003
    links.new(sep.outputs['Y'], fade.inputs['Value'])
    links.new(fade.outputs[0], nodes.get('Principled BSDF').inputs['Emission Strength'])
    for lower in (False, True):
        base = HINGE if lower else (0,0,0)

        def local(x,y,z):
            return ((x-base[0])*.001, (y-base[1])*.001, (z-base[2])*.001)

        def arch(t, depth, z):
            a = t / (21.5 if lower else 23)
            return local((23-1.6*lower-depth)*sin(a),
                         -145.6+4.29*lower+29*(1-cos(a))+depth*cos(a),z)

        def make(label, material, sub=2):
            obj = mesh(('Mandible | ' if lower else 'Maxilla | ')+label, verts, faces, material, sub)
            if lower:
                follow_jaw(obj, keys)
            return obj

        def loft(rings):
            n = len(rings[0])
            start = len(verts)
            for j, ring in enumerate(rings):
                verts.extend(ring)
                if j:
                    for k in range(n):
                        p = start+n*j+k
                        q = start+n*j+(k+1)%n
                        faces.append((p-n, q-n, q, p))
            faces.append(tuple(reversed(range(start, start+n))))
            faces.append(tuple(range(len(verts)-n,len(verts))))

        verts, faces = [], []
        widths = (5.5, 6, 6.7, 6.6, 7.3) if lower else (8.35,6.35,7.15,6.55,7.1)
        edge = 1533.15 if lower else 1531.8
        sign = -1 if lower else 1
        for side in (-1,1):
            t = 0
            for i, width in enumerate(widths):
                center = side*(t+width/2)
                rings = []
                height = (9 if lower else 10.6) - (1 if i==1 else 0)
                cusp = (0,.8,-.4,.75,1.05)[i] + .10*side
                for h, taper, depth in [(0,.8,.42),(.04,.967,.58),(.17,.997,.75),
                                        (.62,1,.97),(.91,.88,1), (1.25,.78,.9)]:
                    ring = []
                    for j in range(16):
                        a = 2*pi*j/16
                        u,v = (math.copysign(abs(q)**.55,q) for q in (cos(a),sin(a)))
                        offset = (1-h/1.25)**3 * abs(u)**2 * (1.95 if i==2 else .41)
                        z = edge + sign*(cusp + h*height + offset)
                        d = .19 + (1+v*depth)*(2.54 if i<3 else 3.65)-.72*(1-h)
                        ring.append(arch(center+.514*width*taper*u, d, z))
                    rings.append(ring)
                loft(rings[::-1] if lower else rings)
                t += width
        make('Crowns', enamel)
        verts, faces = [], []
        rings = []
        for j in range(49):
            t = (j-24)*1.44
            ring = []
            for k in range(12):
                a = 2*pi*k/12
                ring.append(arch(t,3.8+3.85*cos(a), edge+sign*(12-.95*lower)+4.05*sin(a)))
            rings.append(ring)
        loft(rings)
        make('Gums', gingiva)

    verts, faces = [], []
    rings = []
    for y,r,h,z in [(-134,4,2,1527),(-132,10,3.2,1528),(-126,14,5,1529),
                    (-116,15,7,1529),(-104,16,10,1529),(-90,19,12,1527),
                    (-77,17,13,1525),(-65,9,10,1522)]:
        ring = []
        for j in range(28):
            a = -2*pi*j/28
            x = r*cos(a)
            ring.append(local(x, y, z+h*sin(a)-max(0,sin(a))*1.6*exp(-(x/2.5)**2)))
        rings.append(ring)
    loft(rings)
    tongue = make('Tongue', tissue)
    tongue.shape_key_add(name='Basis')
    tip = tongue.shape_key_add(name='Tip lift')
    for p in tip.data:
        factor = max(0, min(1, (-p.co.y-.032)/.029))
        p.co.z += .0095*factor**2
