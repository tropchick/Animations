"""Indoor planting, in metres. Each planter and its canopy move as a unit."""
from math import sin, cos, pi, tau, sqrt
from random import Random
from kit import mat, mesh, collection, rgb


class Batch:
    def __init__(self):
        self.vertices, self.faces, self.ids = [], [], []

    def stitch(self, a, b, count, slots, closed=False):
        for i in range(count if closed else count-1):
            j = (i+1) % count
            self.faces.append((a+i, a+j, b+j, b+i))
            self.ids.append(slots[i] if isinstance(slots, list) else slots)

    def finish(self, title, materials):
        obj = mesh(title, self.vertices, self.faces, materials[0], True)
        for surface in materials[1:]:
            obj.data.materials.append(surface)
        obj.data.polygons.foreach_set('material_index', self.ids)
        return obj

    def turn(self, profile, n, radius, height, flutes=0):
        for row, (r, z, slot, strength) in enumerate(profile):
            k = len(self.vertices)
            for i in range(n):
                a = tau*i/n
                local = radius*(r + strength*.009*cos(flutes*a))
                self.vertices.append((local*cos(a), local*sin(a), z*height))
            if row:
                self.stitch(k-n, k, n, slot, True)


def planter(radius, height, skin, foot, brass, soil):
    obj = Batch()
    obj.turn([(.64,0,1,0),(.66,.006,1,0),(.66,.078,1,0),(.68,.083,1,0),
              (.79,.084,0,0),(.814,.091,0,0),(.825,.108,0,1),(.89,.38,0,1),
              (.98,.857,0,1),(.998,.937,0,1),(1,.944,0,0),(1,.972,0,0),
              (1,.99,2,0),(.99,1,0,0),(.939,1,0,0),(.927,.994,0,0),
              (.927,.915,0,0),(.927,.89,0,0)], 160, radius, height, 40)
    obj.turn([(.928,.911,3,0),(.887,.914,3,0),(.5,.925,3,0),(.001,.922,3,0)],
             40, radius, height)
    return obj.finish("Greenery | Fluted stoneware", [skin, foot, brass, soil])


def plant(style, pot, height, reach, materials, seed):
    rng = Random(seed)
    jitter = rng.uniform
    leaves = Batch()
    z0 = pot*.902
    span = height-z0
    count = 33 if style else 43
    spin = jitter(0,tau)
    for i in range(count):
        u = (i/(count-1))**.81
        a = i*2.39996323+spin+jitter(-.14,.14)
        base = reach*(.03+.266*u)
        end = reach*(.12+.834*u**.77)*jitter(.82,1.016)
        lean = jitter(-.26,.26)
        phase = jitter(0,tau)
        blade = rng.choice([0,1,2,2,3])
        if style:  # Upright, gently corkscrewing, gold-edged Sansevieria.
            lift = span*(1-.5*u)*jitter(.82,1)
            width = reach*jitter(.079,.132)
            twist = jitter(-1.6,1.6)
            sections = (-1,-.925,-.47,0,.47,.925,1)
            slots = [5,blade,blade,blade,blade,5]
        else:  # Arching, folded lanceolate leaves rising on individual petioles.
            lift = span*(1-.659*u)*jitter(.80,1)
            width = reach*jitter(.136,.216)
            twist = jitter(-.55,.55)
            sections = (-1,-.67,-.27,-.025,0,.025,.27,.67,1)
            slots = [blade,blade,blade,4,4,blade,blade,blade]
            # Curved leaf stalks, with a tangent continuous into the midrib.
            for j in range(5):
                t = j/4
                r = base+(end-base)*.21*t*t
                z = z0+.512*lift*t
                k = len(leaves.vertices)
                for l in range(6):
                    rad = reach*(.012-.005*t)
                    leaves.vertices.append((r*cos(a)+rad*cos(l*pi/3),
                                            r*sin(a)+rad*sin(l*pi/3),z))
                if j:
                    leaves.stitch(k-6,k,6,4,True)
        if i==0:
            lift=span
        for j in range(15):
            t = j/14
            if style:
                r = base+(end-base)*t**1.65
                z = z0+lift*t
                w = width*(.55+.45*sin(pi*t)**.66)*(1-t**6)**.66
                heading = a+lean*t
            else:
                r = base+(end-base)*(.21+.79*t)
                z = z0+lift*(.51+.49*sin(pi*.55*t)-.56*u*t**2)
                w = width*sin(pi*t)**.77*(.82+.31*t)
                heading = a+lean*t*t
            w=max(.00065,w)
            k=len(leaves.vertices)
            for v in sections:
                fold = -.24*abs(v)**1.4 + .09*sin(6*pi*t+phase+v)*abs(v)**4
                side = heading+twist*t
                x=r*cos(heading)-w*v*sin(side)
                y=r*sin(heading)+w*v*cos(side)
                h=z
                if style:
                    x+=fold*w*cos(side)
                    y+=fold*w*sin(side)
                else:
                    h+=w*(fold+.24*v*sin(twist*t*3)+.025*(v==0))
                leaves.vertices.append((x,y,h))
            if j:
                if style:
                    leaves.stitch(k-len(sections),k,len(sections),slots)
                else:
                    leaves.stitch(k,k-len(sections),len(sections),slots)
    plant = leaves.finish("Greenery | Laurentii" if style else "Greenery | Peace lily", materials)
    return plant


def build():
    collection("Greenery | Pots and foliage")
    foot=mat("Greenery | Gunmetal","#25292b",.31,.69)
    brass=mat("Greenery | Brass rim","#dd993f",.32,.68)
    soil=mat("Greenery | Bark","#332218",.87,bump=.008,scale=95)
    skins=[mat("Greenery | Volcanic glaze","#343331",.47,bump=.00032,scale=240),
           mat("Greenery | Ochre glaze","#ad6230",.36,bump=.00026,scale=275)]
    materials=[]
    for i,color in enumerate(("#254733","#365632","#4b6d38","#688748","#879b4a","#bdb648")):
        m=mat("Greenery | Leaf %02d"%i,color,.38,bump=.00016,scale=83)
        tree=m.node_tree
        bs=tree.nodes["Principled BSDF"]
        noise=next(n for n in tree.nodes if n.type=='TEX_NOISE')
        dye=tree.nodes.new('ShaderNodeMixRGB')
        dye.inputs[1].default_value=(*(c*.58 for c in rgb(color)),1)
        dye.inputs[2].default_value=(*(c*1.52 for c in rgb(color)),1)
        tree.links.new(noise.outputs[0],dye.inputs[0])
        tree.links.new(dye.outputs[0],bs.inputs['Base Color'])
        bs.inputs['Specular IOR Level'].default_value=.31
        materials.append(m)
    for i,(x,y,total,pot_h,pot_r,reach,species) in enumerate([
        (-5.03,-6.41,1.50,.62,.215,.387,0),
        (-.04,-6.48,1.46,.56,.211,.35,1),
        (2.34,6.91,1.63,.65,.225,.369,1),
        (5.00,6.72,1.55,.61,.215,.39,0),
        (5.16,4.32,.93,.414,.153,.255,0)]):
        pot=planter(pot_r,pot_h,skins[species],foot,brass,soil)
        pot.location=(x,y,0)
        canopy=plant(species,pot_h,total,reach,materials,7892+i)
        canopy.parent=pot
