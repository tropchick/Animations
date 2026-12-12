"""Rain district. Local u faces away from the restaurant, v runs along the facade."""
from math import sin, cos, pi
from random import Random
import bpy
import kit
from mathutils import Vector

class Batch:
    """Static street furniture and masonry share a mesh per editable assembly."""
    def __init__(self, transform):
        self.xyz = transform
        self.v, self.f, self.materials, self.ids = [], [], [], []

    def add(self, mat, pts, faces):
        if mat not in self.materials:
            self.materials.append(mat)
        base = len(self.v)
        self.v.extend(self.xyz(*p) for p in pts)
        self.f.extend(tuple(i+base for i in f) for f in faces)
        self.ids.extend([self.materials.index(mat)]*len(faces))

    def box(self, mat, u,v,z, a,b,c, tilt=0):
        points = [(u+x*a/2*cos(tilt)-h*c/2*sin(tilt), v+y*b/2,
                   z+h*c/2*cos(tilt)+x*a/2*sin(tilt))
                  for h in (-1,1) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.add(mat,points,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])

    def tube(self, mat, start, end, r, r2=None, n=10):
        axis=(Vector(end)-Vector(start)).normalized()
        left=axis.orthogonal().normalized()
        up=axis.cross(left)
        pts=[Vector(p)+radius*(cos(i*2*pi/n)*left+sin(i*2*pi/n)*up)
             for p,radius in ((start,r),(end,r2 or r)) for i in range(n)]
        self.add(mat,pts,[tuple(reversed(range(n))),tuple(range(n,n*2))]+
                 [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)])

    def finish(self,name,bevel=0):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        for m in self.materials:
            mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',self.ids)
        mesh.update()
        ob=bpy.data.objects.new(name,mesh)
        kit.link(ob)
        if bevel:
            edge=ob.modifiers.new('Machined edges','BEVEL')
            edge.width=bevel
            edge.segments=2
            edge.use_clamp_overlap=False
            edge.harden_normals=True
        return ob


def wet_surface(name, tint, wet, dry, scale, depth):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    nodes,link=mat.node_tree.nodes,mat.node_tree.links.new
    p=nodes.get('Principled BSDF')
    mat.diffuse_color=(*tint,1)
    p.inputs['Base Color'].default_value=(*tint,1)
    p.inputs['Coat Weight'].default_value=.45
    p.inputs['Coat IOR'].default_value=1.333
    tex=nodes.new('ShaderNodeTexCoord')
    tex.location=(-900,0)
    def noise(size,y):
        n=nodes.new('ShaderNodeTexNoise')
        n.location=(-665,y)
        n.inputs['Scale'].default_value=size
        n.inputs['Detail'].default_value=4
        link(tex.outputs['Object'],n.inputs['Vector'])
        return n.outputs['Fac']
    ramp=nodes.new('ShaderNodeValToRGB')
    ramp.location=(-410,300)
    ramp.color_ramp.interpolation='EASE'
    for e,t,rough in zip(ramp.color_ramp.elements,(.41,.57),(wet,dry)):
        e.position=t
        e.color=(rough,rough,rough,1)
    link(noise(scale,270),ramp.inputs['Fac'])
    link(ramp.outputs[0],p.inputs['Roughness'])
    link(ramp.outputs[0],p.inputs['Coat Roughness'])
    bump=nodes.new('ShaderNodeBump')
    bump.location=(-375,-90)
    bump.inputs['Strength'].default_value=.38
    bump.inputs['Distance'].default_value=depth
    link(noise(39,-150),bump.inputs['Height'])
    link(bump.outputs[0],p.inputs['Normal'])
    return mat

def pavement(xyz,m,label,south):
    b=Batch(xyz)
    box=b.box
    lo,hi=(-52,9.55) if south else (-52,52)
    if south:
        box(m['stone'],5.658,0,-.099,.098,11.4,.08)
    # Road crown and narrow gutter on each side.
    box(m['tar'],13.95,(lo+hi)/2,-.282,8.8,hi-lo,.20)
    walk=[(5.7,9.55,-52,-19.75),(5.7,9.55,-10.95,52),(18.35,22.58,-52,52)]
    if south:
        walk=[(5.7,9.55,-52,5.7),(18.35,22.58,-52,5.7)]
    for left,right,start,end in walk:
        edge=right-.11 if left<10 else left+.11
        a,c=(left,right-.22) if left<10 else (left+.22,right)
        box(m['coal'],(a+c)/2,(start+end)/2,-.177,c-a,end-start,.18)
        count=round(end-start)
        for i in range(count):
            v=start+(i+.5)*(end-start)/count
            box(m['stone'],edge,v,-.13,.22,(end-start)/count-.008,.128)
        # Large paving units with real expansion joints.
        w=(c-a)/3
        for row in range(3):
            n=round((end-start)/1.44)
            h=(end-start)/n
            for i in range(n):
                box(m['paving'],a+w*(row+.5),start+h*(i+.5),-.079,w-.008,h-.008,.04)
        for i in range(round((end-start)/6)):
            v=start+1.5+6*i
            x=edge+(.25 if left<10 else -.25)
            box(m['coal'],x,v,-.179,.26,.56,.008)
            for k in range(9):
                box(m['iron'],x,v-.24+k*.06,-.172,.25,.024,.009)
    for i in range(-16,17):
        v=i*3.1
        if not lo+1<v<hi-1 or (not south and -23<v<-5):
            continue
        box(m['stripe'],13.95,v,-.18,.1,1.42,.003)
    for x in (9.87,18.03):
        for a,c in ([(lo,hi-.4)] if south else [(lo,-21.5),(-9.24,hi)]):
            box(m['stripe'],x,(a+c)/2,-.179,.09,c-a,.003)
    for i in range(10):
        box(m['stripe'],10.22+.83*i,7.44 if south else -7.58,-.177,.44,3.06,.004)
    if not south:
        box(m['stripe'],16.03,-5.30,-.178,4.14,.33,.004)
        box(m['stripe'],11.88,-20.56,-.178,4.1,.33,.004)
    else:
        box(m['stripe'],16.03,5.19,-.178,4.14,.33,.004)
    for y in range(-40,int(hi)-1,16):
        b.tube(m['iron'],(12.5,y,-.185),(12.5,y,-.178),.35,n=24)
        b.tube(m['coal'],(12.5,y,-.178),(12.5,y,-.175),.31,n=24)
        for i in range(-5,6):
            box(m['iron'],12.5+.05*i,y,-.172,.018,2*(.09-(.05*i)**2)**.5,.006)
    b.finish(label+' • Granite, ironwork and road markings')


def letter(xyz,u,v,z,word,mat,south,size=.39):
    d=bpy.data.curves.new('Shop / '+word,'FONT')
    d.body=word
    d.align_x='CENTER'
    d.align_y='CENTER'
    d.size=size
    d.resolution_u=4
    d.space_character=1.27
    d.extrude=.01
    d.materials.append(mat)
    ob=bpy.data.objects.new('Shop / '+word,d)
    kit.link(ob)
    ob.location=xyz(u,v,z)
    ob.rotation_euler=(pi/2,0,pi if south else -pi/2)

def block(xyz,m,label,south,idx,start,end,rng):
    b=Batch(xyz)
    box=b.box
    w=end-start
    mid=(start+end)/2
    x=22.44+rng.uniform(.05,.30)
    levels=rng.randint(3,7)
    h=4+levels*3.1
    skin=m['wall'+str(idx%4)]
    box(skin,x+5,mid,(h+3.55)/2,10,w-.07,h-3.63)
    box(skin,x+6.05,mid,1.77,7.90,w-.07,3.69)
    for side in (-1,1):
        box(skin,x+1.23,mid+side*(w/2-.21),1.78,2.52,.38,3.68)
    box(m['stone'],x+1,mid,-.075,3.0,w-.1,.12)
    box(m['iron'],x-.06,mid,h,.28,w,.18)
    box(m['stone'],x-.19,mid,4.04,.49,w,.20)
    box(m['iron'],x-.29,mid,3.83,.41,w,.15)
    for side in (-1,1):
        p=mid+side*(w/2-.22)
        box(skin,x-.16,p,h/2,.35,.36,h-.04)
        b.tube(m['iron'],(x-.39,p,.04),(x-.39,p,h),.058)
        for i in range(levels+1):
            box(m['coal'],x-.38,p,2.1+i*3.1,.15,.15,.075)
    # Recessed curtain walls, mullions and patchwork lit apartments.
    count=round(w/2.36)
    pitch=(w-.85)/count
    for i in range(levels):
        z=5.56+i*3.1
        if idx%2:
            box(m['stone'],x-.04,mid,z-1.11,.16,w,.09)
        for j in range(count):
            v=mid+(j+.5-count/2)*pitch
            a=pitch*(.76 if idx%2 else .65)
            box(m['iron'],x-.064,v,z,.15,a+.19,2.03)
            box(rng.choice([m['nightglass']]*6+[m['amber'],m['frost']]),x-.15,v,z,.04,a,1.83)
            box(m['iron'],x-.18,v+.12,z,.045,.052,1.85)
            box(m['iron'],x-.18,v,z+.42,.045,a,.05)
            box(m['stone'],x-.18,v,z-1,.37,a+.24,.105)
            if rng.random()<.30:
                box(m['shade'],x-.19,v,z+.75,.02,a,.31)
            if i<2 and rng.random()<.22:
                box(m['iron'],x-.30,v,z-1.28,.49,.87,.45)
                for k in range(5):
                    box(m['stone'],x-.565,v,z-1.41+k*.07,.04,.68,.02)
    # Rooftop lift service enclosure and railing.
    box(skin,x+3,mid+.68,h+.74,3.5,w*.38,1.6)
    box(m['iron'],x+.12,mid,h+.62,.04,w,.05)
    for i in range(count+1):
        box(m['iron'],x+.12,mid+(i-count/2)*pitch,h+.33,.06,.06,.63)
    # Street level retail. Identical colors repeat only every fourth shop.
    color=m[['aqua','warm','white','green'][idx%4]]
    box(m['iron'],x-.18,mid,3.35,.41,w-.72,1.01)
    box(m['interior'],x+2.01,mid,1.40,.1,w-.76,2.97)
    box(m['iron'],x+.83,mid,2.94,2.50,w-.76,.19)
    for a in (-1,1):
        box(m['iron'],x-.18,mid+a*(w/2-.416),1.4,.4,.13,2.96)

    count=round(w/1.26)
    pitch=(w-.95)/count
    for j in range(count):
        v=mid+(j+.5-count/2)*pitch
        door=j in (count//2-1,count//2)
        gl=m['window'] if idx%3 else m['nightglass']
        box(m['iron'],x-.382,v-pitch/2,1.47,.112,.076,2.93)
        if j==count-1:
            box(m['iron'],x-.382,v+pitch/2,1.47,.112,.076,2.93)
        b.add(gl,[(x-.402,v-pitch/2,.045),(x-.402,v-pitch/2,2.89),
                  (x-.402,v+pitch/2,2.89),(x-.402,v+pitch/2,.045)],[(0,1,2,3)])
        # A second plane of detail inside the shops gives parallax in window shots.
        if idx%3:
            box(m['strip'],x+1.10,v,2.65,.35,pitch-.28,.047)
            box(m['iron'],x+1.73,v-pitch/2,1.41,.2,.08,2.8)
            box(m['shade'],x+1.88,v,2.03,.15,pitch-.12,.17)
            if door:
                box(m['coal'],x+1.81,v,1,.21,pitch,.25)
                for k in (-1,1):
                    box(m['steel'],x+1.71,v+k*.3,.47,.057,.058,.97)
            elif idx%2:
                for k in range(3):
                    box(m['coal'],x+.88,v,.72+.45*k,.45,pitch-.04,.063)
                    for product in range(4):
                        box(m[['timber','shade','stone','iron'][(product+j+k)%4]],
                            x+.88,v+(product-1.5)*.24,.91+.45*k,.24,.187,.307)
            else:
                # A row of lightboxes, including inset mat and graphic motif.
                box(m['iron'],x+.8,v,1.36,.1,pitch*.78,1.76)
                box(m['poster'],x+.735,v,1.36,.037,pitch*.67,1.61)
                for k in range(4):
                    box(m['shade'],x+.696,v,1.04+.119*k,.037,.5-.087*k,.054)
                b.tube(m['iron'],(x+.686,v,1.77),(x+.702,v,1.77),.219,n=16)
        box(m['coal'],x-.45,v,2.43,.08,pitch,.075)
        box(m['iron'],x-.44,v,.10,.13,pitch,.15)
        if door:
            handle=v+(.35 if j==count//2-1 else -.35)
            b.tube(m['steel'],(x-.542,handle,.75),(x-.542,handle,1.39),.023)
            for z in (.77,1.37):
                box(m['steel'],x-.491,handle,z,.10,.048,.045)
        else:
            box(m['shade'],x-.43,v,.38,.032,pitch-.08,.5)
            if j%3==0:
                box(m['shade'],x-.454,v,1.54,.02,.57,.84)
                for k in range(4):
                    box(color,x-.47,v,1.31+k*.14,.021,.34-.036*k,.024)
            else:
                for k in range(6):
                    box(m['iron'],x-.45,v,2.35-.064*k,.04,pitch-.08,.025)
    box(m['coal'],x-.47,mid,3.32,.19,w-.91,.87)
    box(color,x-.58,mid,2.94,.04,w-1.04,.029)
    word=['ORBIT','ATELIER','NORD','KIOSK','CINEMA','LYRA','METRO','STUDIO','SORA','NOVA'][idx%10]
    letter(xyz,x-.578,mid,3.38,word,color,south,.435)
    if idx%2:
        box(m['shade'],x-1.1,mid,2.78,1.38,w-1,.07,.17)
        box(m['coal'],x-1.77,mid,2.57,.087,w-1,.22)
        for sign in (-1,1):
            b.tube(m['steel'],(x-1.70,mid+sign*(w/2-.76),2.68),
                   (x-.52,mid+sign*(w/2-.76),3.64),.02)
    else:
        pos=start+1.01
        for z in (2.77,3.51):
            box(m['iron'],x-.98,pos,z,1.3,.09,.075)
        box(m['coal'],x-1.47,pos,3.18,.85,.23,1.12)
        for k in (-1,1):
            box(color,x-1.47,pos+k*.12,3.17,.71,.022,.915)
            box(m['iron'],x-1.47,pos+k*.14,3.17,.57,.03,.77)
            for t in range(3):
                box(color,x-1.47,pos+k*.16,3.34-t*.17,.35-.06*t,.03,.054)
    b.finish(label+' • '+word+' / '+str(idx))
    if abs(mid)<23:
        light=kit.area(label+' / '+word,xyz(x-.89,mid,2.38),xyz(x-3.5,mid,-.2),
                       0,[(.11,.72,1),(1,.42,.13),(.36,.65,1),(.2,1,.65)][idx%4],w*.45,1.2)
        kit.switch(light.data,'energy',0,84)


def lamp(xyz,m,label,v,x,sign):
    b=Batch(xyz)
    def post(z,h,r,mat='iron',r2=None):
        b.tube(m[mat],(x,v,z),(x,v,z+h),r,r2,n=16)
    post(-.07,.13,.245)
    post(.06,.68,.173,r2=.131)
    post(.74,.08,.17,'steel')
    post(.82,4.82,.095,r2=.058)
    post(5.58,.12,.08)
    for z in (1.17,1.30,4.97,5.08):
        post(z,.062,.105,'steel')
    for dy in (-.06,.06):
        b.tube(m['iron'],(x,v+dy,4.95),(x+sign*1.1,v+dy,5.61),.027)
    b.tube(m['iron'],(x,v,5.61),(x+sign*1.67,v,5.61),.053)
    tip=x+sign*1.9
    b.box(m['iron'],tip,v,5.61,.91,.39,.15)
    b.box(m['steel'],tip,v,5.525,.85,.345,.032)
    b.box(m['lamp'],tip,v,5.481,.72,.28,.064)
    for k in (-1,1):
        b.box(m['aqua'],tip,v+k*.2,5.615,.68,.015,.045)
    b.finish(label+' / lamp '+str(v),.005)
    if abs(v)<32:
        light=kit.area(label+' / wet road pool',xyz(tip,v,5.432),xyz(tip,v,-.2),
                       0,(.23,.71,1),1.2,.65)
        kit.switch(light.data,'energy',0,295)

def furniture(xyz,m,label):
    b=Batch(xyz)
    box=b.box
    for v in (4.8,-11.2,15,-26):
        for off in (-.79,.79):
            for x in (19.69,20.06):
                box(m['iron'],x,v+off,.134,.075,.09,.39)
            box(m['iron'],19.88,v+off,.33,.62,.084,.085)
            b.tube(m['iron'],(20.08,v+off,.34),(20.19,v+off,.90),.037)
        for k in range(6):
            box(m['timber'],19.628+.098*k,v,.394,.085,1.94,.054)
        for k in range(4):
            box(m['timber'],20.063+.022*k,v,.518+.108*k,.041,1.94,.092,-.16)
    for x,v in [(8.78,-5.64),(18.93,-9.59),(9.05,-20.4)]:
        b.tube(m['iron'],(x,v,-.055),(x,v,3.8),.066)
        b.tube(m['iron'],(x,v,-.055),(x,v,.41),.14,.097)
        box(m['steel'],x,v,3.36,.74,.087,.74)
        for d in (-1,1):
            box(m['blue'],x,v+d*.05,3.36,.665,.023,.665)
            y=v+d*.063
            points=[(x-.293,y,3.126),(x+.293,y,3.126),(x,y,3.644)]
            b.add(m['stripe'],points,[(0,1,2) if d<0 else (2,1,0)])
            for j in range(4):
                box(m['blue'],x-.147+j*.098,v+d*.066,3.176,.059,.006,.04)
            # Painted arrow inside the reflective crossing triangle.
            b.add(m['blue'],[(x-.087,v+d*.068,3.337),(x+.087,v+d*.068,3.337),
                             (x,v+d*.068,3.465)],[(0,1,2) if d<0 else (2,1,0)])
            box(m['blue'],x,v+d*.068,3.292,.063,.006,.136)
            box(m['coal'],x,v+d*.19,2.50,.293,.29,.84)
            for k in range(3):
                z=2.24+.254*k
                b.tube(m['coal'],(x,v+d*.31,z),(x,v+d*.417,z),.118,n=16)
                b.tube(m['stop' if k==2 else 'nightglass'],(x,v+d*.416,z),(x,v+d*.426,z),.095,n=16)
    for x,v in [(8.8,-4.75),(8.8,-2.82),(8.8,-.89),(8.8,3.44),(8.8,5.37),
                (19.1,1.1),(19.1,2.67),(19.1,-.47),(19.1,-2.04)]:
        for bottom,top,r,key in [(-.06,.035,.15,'iron'),(.035,.678,.075,'iron'),
                                 (.59,.643,.076,'steel'),(.68,.73,.081,'steel')]:
            b.tube(m[key],(x,v,bottom),(x,v,top),r,n=14)
    # Suspended electric feeder line, parabolic sag between anchor posts.
    for i in range(-2,2):
        for x in (17.7,18.05):
            kit.line(label+' / suspended line',
                [xyz(x,i*20+j,7.65-.006*j*(20-j)) for j in range(21)],.014,m['coal'])
    for i in range(-2,3):
        b.tube(m['iron'],(18.86,i*20,-.06),(18.86,i*20,7.88),.12,.071)
        box(m['iron'],18.27,i*20,7.65,1.47,.07,.07)
    b.finish(label+' / benches, signals and cables',.001)


def build():
    rng=Random(17091)
    m={}
    def surface(key,tint,rough=.42,metal=0,glow=0):
        m[key]=kit.mat('Street / '+key,tint,rough,metal)
        if glow:
            kit.night(m[key].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'],0,glow)
    m['tar']=wet_surface('Street / puddled asphalt',(.023,.031,.042),.044,.369,.66,.0033)
    m['paving']=wet_surface('Street / soaked concrete',(.097,.115,.132),.083,.315,1.41,.0017)
    for key,tint in [('stone','#727778'),('coal','#18222b'),('shade','#213343'),('timber','#674637'),
                     ('blue','#1461ac'),('stripe','#ddd8c6')]:
        surface(key,tint,.31)
    for i,tint in enumerate(['#475c67','#79665f','#5b6568','#948372']):
        surface('wall'+str(i),tint,.72)
    surface('distant','#344455',.68)
    surface('iron','#36444b',.26,.68)
    surface('steel','#95b3b9',.22,.81)
    surface('nightglass','#182938',.09,.32,.034)
    surface('window','#254553',.097,.43,.079)
    t=m['window'].node_tree
    surf=t.nodes.get('Principled BSDF')
    trans=t.nodes.new('ShaderNodeBsdfTransparent')
    trans.inputs[0].default_value=(.51,.80,.91,1)
    trans.location=(-55,-400)
    mix=t.nodes.new('ShaderNodeMixShader')
    mix.location=(320,30)
    mix.inputs[0].default_value=.57
    t.links.new(surf.outputs[0],mix.inputs[1])
    t.links.new(trans.outputs[0],mix.inputs[2])
    t.links.new(mix.outputs[0],t.nodes.get('Material Output').inputs[0])
    surface('interior','#5696ad',.31,0,.62)
    surface('strip','#a6f1ff',.31,0,3.88)
    surface('poster','#ddb184',.22,0,.79)
    surface('amber','#ffd39c',.18,.15,.41)
    surface('frost','#89c3d6',.18,.13,.38)
    for key in ('amber','frost'):
        p=m[key].node_tree.nodes['Principled BSDF']
        kit.night(p.inputs['Base Color'],(.034,.064,.093,1),tuple(p.inputs['Base Color'].default_value))
    for key,color,strength in [('warm','#ffaf59',4),('white','#bddcff',4),('aqua','#2de6ff',6),
                               ('green','#4dd4b6',4),('stop','#ff3927',4),('lamp','#9ee4ff',14)]:
        surface(key,color,.23,0,strength)
    for south in (False,True):
        xyz=(lambda u,v,z:(v,-u-1.4,z)) if south else (lambda u,v,z:(u,v,z))
        label='Street South' if south else 'Street East'
        kit.collection(label)
        pavement(xyz,m,label,south)
        skyline(xyz,m,label,-52,Random(9 if south else 12))
        if not south:
            skyline(xyz,m,label,52,Random(20))
        splits=[-52,-40,-30,-20,-9,2,11] if south else [-52,-41,-28,-19,-9,.5,11,22,32,41,52]
        for i,(start,end) in enumerate(zip(splits,splits[1:])):
            block(xyz,m,label,south,i+2*south,start,end,rng)
        lights=[-38,-25,-12,1] if south else [-43,-29,-16,-3.3,9,23,37]
        for i,v in enumerate(lights):
            lamp(xyz,m,label,v,18.85,-1)
            if not south and i in (0,1,3,4,5):
                lamp(xyz,m,label,v+4.4,9.03,1)
        if not south:
            furniture(xyz,m,label)


def skyline(xyz,m,label,end,rng):
    """Deep views along the street terminate at the next cross street."""
    b=Batch(xyz)
    side=1 if end>0 else -1
    b.box(m['tar'],12,end+side*5,-.285,46,10,.20)
    for i in range(-2,3):
        x=12+i*11
        floors=rng.randint(4,10)
        face=end+side*rng.uniform(9.4,11.8)
        b.box(m['distant'],x,face+side*5,1.53*floors-.11,10.96,10,3.06*floors+.2)
        b.box(m['iron'],x,face+side*5,3.06*floors,11.04,10.17,.23)
        b.box(m['distant'],x+.8,face+side*6,3.06*floors+1.23,5.6,4.4,2.52)
        for k in range(floors):
            for j in range(4):
                gl=rng.choice([m['nightglass']]*6+[m['amber'],m['frost']])
                b.box(gl,x+(j-1.5)*2.65,face-side*.05,1.59+k*3.06,1.72,.13,1.59)
        b.box(m['iron'],x,face-side*.25,3.14,10.88,.68,.26)
        if i%2==0:
            b.box(m['white'],x,face-side*.41,2.94,4.27,.09,.085)
    b.finish(label+' / distant junction '+str(end))
