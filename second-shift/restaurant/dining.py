"""Banquette bays and bent-ply seating. All dimensions in metres.

The table contact plane is z=.755. Local +Y points away from the table.
"""
from math import sin, cos, pi, exp, radians, sqrt
from mathutils import Vector
import bpy
from kit import link

BAYS = [(4.26,y) for y in (-5.87,-3.87,-1.87)]
DINING = [(x,y) for x in (-3.70,-1.04) for y in (-4.80,-2.61)]
TOP = .755


def grid(label, rows, material, thickness=0, rim=0, wrap=False):
    nr, nc = len(rows), len(rows[0])
    faces = [(r*nc+c, r*nc+(c+1)%nc, (r+1)*nc+(c+1)%nc, (r+1)*nc+c)
             for r in range(nr-1) for c in range(nc if wrap else nc-1)]
    data=bpy.data.meshes.new(label)
    data.from_pydata([p for row in rows for p in row],[],faces)
    data.update()
    data.materials.append(material)
    for poly in data.polygons:
        poly.use_smooth=True
    obj=bpy.data.objects.new(label,data)
    link(obj)
    if thickness:
        layer=obj.modifiers.new('Core','SOLIDIFY')
        layer.offset=0
        layer.thickness=thickness
    if rim:
        roll=obj.modifiers.new('Rolled edge','BEVEL')
        roll.width=rim
        roll.segments=3
    return obj


def tube(label, points, radius, finish, n=10):
    pts=[Vector(p) for p in points]
    rings=[]
    axis=Vector((1,0,0))
    for j,p in enumerate(pts):
        tangent=(pts[min(j+1,len(pts)-1)]-pts[max(j-1,0)]).normalized()
        if abs(axis.dot(tangent))>.97:
            axis=Vector((0,0,1))
        across=tangent.cross(axis).normalized()
        axis=across.cross(tangent).normalized()
        rings.append([p+radius*(axis*cos(2*pi*i/n)+across*sin(2*pi*i/n)) for i in range(n)])
    return grid(label,rings,finish,wrap=True)


def linked(parts, origin, angle=0):
    from mathutils import Matrix
    transform=Matrix.Translation(Vector(origin)) @ Matrix.Rotation(angle,4,'Z')
    for part in parts:
        obj=part.copy()
        link(obj)
        obj.matrix_world=transform @ part.matrix_world


def template(fn):
    before=set(bpy.context.scene.objects)
    fn()
    bpy.context.view_layer.update()
    return list(set(bpy.context.scene.objects)-before)


def remove(parts):
    for obj in parts:
        bpy.data.objects.remove(obj,do_unlink=True)


def build():
    from kit import box, cyl, mat, label, ball
    hide=mat('Dining | Honey hide','#ce8629',.43,bump=.00024,scale=340)
    seat=mat('Dining | Mustard','#cd8029',.47,bump=.00021,scale=320)
    welt=mat('Dining | Piping','#8e4519',.48)
    maple=mat('Dining | Maple heart','#b37544',.38)
    edge=mat('Dining | Ply layers','#864e29',.42)
    cream=mat('Dining | Birch','#e5c595',.36)
    brass=mat('Dining | Satin brass','#c89a5c',.29,.72)
    black=mat('Dining | Gunmetal','#302c2a',.26,.68)
    rubber=mat('Dining | Feet','#181817',.67)
    red=mat('Dining | Lacquer','#a22416',.29)
    paper=mat('Dining | Paper','#fff2dd',.7)
    for surface in (maple,cream):
        tree=surface.node_tree
        n=tree.nodes
        wood=n.new('ShaderNodeTexNoise')
        wood.inputs['Scale'].default_value=1.0
        wood.inputs['Detail'].default_value=3
        wood.inputs['Distortion'].default_value=.21
        scale=n.new('ShaderNodeVectorMath')
        scale.operation='MULTIPLY'
        scale.inputs[1].default_value=(3.0,98.,145.)
        tree.links.new(n.new('ShaderNodeTexCoord').outputs['Generated'],scale.inputs[0])
        tree.links.new(scale.outputs[0],wood.inputs[0])
        mix=n.new('ShaderNodeMixRGB')
        shader=next(node for node in n if node.type=='BSDF_PRINCIPLED')
        col=shader.inputs[0].default_value[:3]
        mix.inputs[1].default_value=(*[.55*v for v in col],1)
        mix.inputs[2].default_value=(*[1.23*v for v in col],1)
        tree.links.new(wood.outputs[0],mix.inputs[0])
        tree.links.new(mix.outputs[0],shader.inputs[0])

    def backrest():
        # A soft diamond field pressed into the cushion, bordered by a rolled welt.
        box('Banquette | Recessed plinth',(0,.665,.144),(1.386,.515,.285),black,.025)
        box('Banquette | Frame',(0,.653,.313),(1.48,.61,.112),maple,.024)
        box('Banquette | Reveal',(0,.349,.32),(1.439,.006,.009),brass,.002)
        box('Banquette | Back',(0,.942,.635),(1.488,.095,.793),maple,.034)
        box('Banquette | Crown',(0,.922,1.036),(1.485,.122,.035),edge,.014)
        box('Banquette | Padding',(0,.851,.702),(1.466,.122,.617),hide,.047,(-.112,0,0))
        for side in (-1,1):
            box('Banquette | Seat',(side*.368,.584,.406),(.733,.505,.127),seat,.052)
            tube('Seat | Stitched lip',[(side*.368+x*.31,.331,.408) for x in (-1,1)],.0022,welt)
        def quilt(x,z):
            u,v=x/.1875,(z-.695)/.140
            # Curve continuous at the borders and compress at button centres.
            a=abs(sin(pi*(u+v)/2))
            b=abs(sin(pi*(u-v)/2))
            width=max(0,1-(x/.71)**10)*max(0,1-((z-.72)/.276)**10)
            depth=(.021+.025*(a*b)**.54-.009*exp(-9*(a*a+b*b)))*width**.45
            return (x,.784+.112*(z-.702)-depth,z)
        rows=[[quilt(.71*(i/60-1),.444+.552*j/48) for i in range(121)] for j in range(49)]
        grid('Banquette | Diamond quilting',rows,hide,.011)
        for i in (-1,0):
            tube('Banquette | Edge',[row[i] for row in rows],.0032,welt)
            tube('Banquette | Edge',rows[i],.0032,welt)
        for j in range(-1,3):
            for i in range(-3,4):
                if (i+j)%2: continue
                x,y,z=quilt(.1875*i,.695+.14*j)
                ball('Banquette | Button',(x,y-.014,z),(.009,.005,.009),welt,10)

    def chair():
        # Bent veneer shell with front waterfall, lumbar roll and flared head.
        points=[(-.205,.416),(-.198,.435),(-.183,.444),(-.148,.447),
                (-.100,.446),(-.03,.438),(.062,.432),(.115,.435),(.145,.445),
                (.166,.468),(.177,.488),(.181,.520),(.184,.56),(.189,.607),
                (.199,.661),(.218,.733),(.23,.798),(.228,.819)]
        rows=[]
        for j,(y,z) in enumerate(points):
            width=.205-.032*exp(-((z-.55)/.10)**2)
            roll=(.024 if j in (0,len(points)-1) else .006 if j in (1,len(points)-2) else 0)
            rows.append([((width-roll)*t,y-.032*t*t*min(1,max(0,(z-.46)/.08)),
                          z+.012*t*t*(1 if z<.53 else -.42)) for t in (i/8 for i in range(-8,9))])
        grid('Chair | Bent veneer',rows,maple,.016,.005)
        for side in (-1,1):
            tube('Chair | Edge band',[r[0 if side==-1 else -1] for r in rows],.003,cream)
            tube('Chair | Splayed frame',[(side*.198,-.185,.015),(side*.144,-.142,.386),
                  (side*.141,-.125,.411),(side*.14,-.098,.425),(side*.14,.090,.425),
                  (side*.142,.12,.412),(side*.144,.132,.39),(side*.198,.19,.015)],.011,black)
            for y in (-.185,.19):
                cyl('Chair | Glide',(side*.198,y,.013),.015,.026,rubber,.003,n=12)
            cyl('Chair | Screw',(side*.135,.163,.538),.006,.018,brass,.001,(pi/2,0,0),12)
        for y in (-.083,.08):
            tube('Chair | Brace',[(-.143,y,.419),(.143,y,.419)],.010,black)

    def table(w,d):
        box('Table | Foot',(0,0,.017),(.62,.44,.03),black,.014)
        cyl('Table | Post',(0,0,.349),.055,.66,black,.003)
        cyl('Table | Collar',(0,0,.052),.058,.026,brass,.002)
        box('Table | Bracket',(0,0,.691),(.51,.32,.052),black,.011)
        box('Table | Core',(0,0,.73),(w-.004,d-.004,.038),edge,.012)
        box('Table | Laminate',(0,0,TOP-.008),(w,d,.016),cream,.006)
        box('Table | Inlay',(0,0,.732),(w-.002,d-.002,.004),brass,.001)
        # Dispenser at the very end of the tabletop leaves the centre free.
        x=w/2-.095
        box('Dispenser | Base',(x,0,.765),(.116,.172,.02),rubber,.006)
        box('Dispenser | Enamel',(x,0,.833),(.108,.165,.135),red,.017)
        box('Dispenser | Lid',(x,0,.899),(.107,.164,.009),black,.004)
        box('Dispenser | Slot',(x,0,.904),(.028,.115,.008),rubber,.004)
        grid('Dispenser | Napkin',[[(x+.004*sin(i*2.7+j*.5)+.004*j,-.05+i*.01,
                                   .906+j*(.012+.002*sin(i*.46))) for i in range(11)] for j in range(4)],paper,.0006)
        for side in (-1,1):
            box('Dispenser | Trim',(x,side*.082,.85),(.067,.002,.003),brass,.001)

    bench=template(backrest)
    window_table=template(lambda: table(1.05,.72))
    cafe_table=template(lambda: table(1.14,.74))
    bent=template(chair)
    for x,y in BAYS:
        linked(window_table,(x,y,0))
        for s in (-1,1):
            linked(bench,(x,y,0),pi if s<0 else 0)
    for j,(x,y) in enumerate(DINING):
        linked(cafe_table,(x,y,0))
        for s in (-1,1):
            for q in (-1,1):
                turn=radians((j*7+q*3+s*5)%13-6)
                linked(bent,(x+q*.278,y+s*(.602+.027*sin(j+q*s)),0),turn+(pi if s<0 else 0))
    for parts in (bench,window_table,cafe_table,bent):
        remove(parts)
    for k,(x,y) in enumerate(BAYS+DINING,1):
        for s in (-1,1):
            label('Dining | Table number',f'{k:02d}',(x+(.43 if k<=3 else .475),y+s*.0836,.824),
                  .026,paper,(pi/2,0,pi if s>0 else 0))
