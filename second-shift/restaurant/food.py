"""Original table dressing for Second Shift. Dimensions in metres, Z up."""
import bpy, kit
import random
from math import cos, sin, tau, pi, copysign, exp, sqrt

R = random.Random(771)
M = {}


def material(name, color, rough=.53, fleck=0, size=165):
    m = bpy.data.materials.new('Kitchen • '+name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    n, link = m.node_tree.nodes, m.node_tree.links.new
    p = n.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    if fleck:
        tex = n.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = size
        tex.inputs['Detail'].default_value = 4
        link(n.new('ShaderNodeTexCoord').outputs['Object'], tex.inputs['Vector'])
        ramp = n.new('ShaderNodeValToRGB')
        for el, val, t in zip(ramp.color_ramp.elements, (1-fleck,1+fleck), (.26,.74)):
            el.position = t
            el.color = (*[v*val for v in color],1)
        link(tex.outputs['Fac'], ramp.inputs[0])
        link(ramp.outputs[0], p.inputs['Base Color'])
        bump = n.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .35*fleck
        bump.inputs['Distance'].default_value = .001
        link(tex.outputs['Fac'], bump.inputs['Height'])
        link(bump.outputs[0],p.inputs['Normal'])
    M[name] = m
    return m


def item(parent,name,loc=(0,0,0),data=None):
    obj = bpy.data.objects.new(name, data)
    kit.link(obj)
    obj.parent = parent
    obj.location = loc
    if not data:
        obj.empty_display_size = .035
    return obj


def loft(parent,name,mat,rings,cap=True,smooth=True):
    n = len(rings[0])
    faces = []
    for j in range(len(rings)-1):
        for i in range(n):
            p, q = j*n+i, j*n+(i+1)%n
            faces.append((p,q,q+n,p+n))
    if cap:
        faces.extend([tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))])
    data = bpy.data.meshes.new(name)
    data.from_pydata([v for ring in rings for v in ring], [], faces)
    data.materials.append(M[mat])
    data.update()
    if smooth:
        for i, face in enumerate(data.polygons):
            face.use_smooth = i < (len(rings)-1)*n
    return item(parent,name,data=data)


def power(x,q):
    return copysign(abs(x)**q,x)


def loop(w,d,h,q=1,n=48):
    return [(w*power(cos(tau*i/n),q), d*power(sin(tau*i/n),q), h) for i in range(n)]


def lathe(p,name,mat,profile,cap=True,n=48):
    return loft(p,name,mat,[loop(r,r,h,n=n) for r,h in profile],cap)


def box(p,name,mat,loc,dims,r=.001):
    w,d,h = (s*.5 for s in dims)
    o = loft(p,name,mat,[[(w*x,d*y,z) for x,y in [(1,1),(-1,1),(-1,-1),(1,-1)]] for z in (-h,h)],smooth=False)
    o.location = loc
    if r:
        m=o.modifiers.new('Soft cut','BEVEL')
        m.width=r
        m.segments=2
    return o


def stroke(p,name,mat,coords,width):
    d = bpy.data.curves.new(name,'CURVE')
    d.dimensions = '3D'
    d.bevel_depth = width
    d.bevel_resolution = 2
    sp = d.splines.new('POLY')
    sp.points.add(len(coords)-1)
    for point,pos in zip(sp.points,coords):
        point.co = (*pos,1)
    d.materials.append(M[mat])
    return item(p,name,data=d)


def drink(p,loc,name):
    cup = item(p,name,loc)
    lathe(cup,'Paper • tapered wall','Cherry',[(.031,0),(.032,.002),(.032,.006),(.045,.135),(.044,.136),(.031,.007)])
    for h in (.014,.019,.116):
        r=.03155+h*.1008
        lathe(cup,'Print','Cream',[(r,h),(r+.00032,h+.003)],False)
    lathe(cup,'Rolled rim','Cream',[(.044,.131),(.047,.1325),(.047,.135),(.045,.136),(.043,.136),(.043,.132)],False)
    lathe(cup,'Cola','Cola',[(.0309,.008),(.043,.126),(.042,.1257)])
    for i in range(7):
        a=tau*i/7
        ice=box(cup,'Ice','Ice',(.028*cos(a),.028*sin(a),.127+R.uniform(-.002,.002)),(.018,.017,.016),.003)
        ice.rotation_euler = (R.uniform(-.32,.32),R.uniform(-.32,.32),a)
    lathe(cup,'Snap lid','PET',[(.048,.130),(.048,.135),(.046,.1375),(.042,.1375),(.039,.140),(.036,.140),(.035,.138),(.012,.138),(.009,.140),(.003,.14)],False)
    straw = lathe(cup,'Straw • hollow','Cream',[(.0031,0),(.0031,.12),(.0027,.12),(.0027,0)],False,20)
    straw.location=(.005,0,.10)
    straw.rotation_euler.y=-.12
    for j in range(4):
        t=tau*j/4
        stroke(straw,'Straw ink','Cherry',[(.00309*cos(t),.00309*sin(t),z) for z in (0,.12)],.00022)
    arches(cup,.044,.03615,.025,True)
    return cup


def ink(parent,project,steps=1):
    # Printed ribbons conform to each curved or crumpled substrate.
    for side in (-1,1):
        verts,faces=[],[]
        count=48 if steps==1 else 118
        for i in range(count+1):
            a=pi*i/count
            for j in range(steps+1):
                offset=2*j/steps-1
                u=side*(.454+(.454+.099*offset)*cos(a))
                v=(1.61+.083*offset)*sin(a)**.75+.11*(1-cos(a))
                verts.append(project(u,v))
                if i*j:
                    k=len(verts)-1
                    faces.append((k-steps-2,k-steps-1,k,k-1))
        o=kit.mesh('Golden arches • print',verts,faces,M['Gold'],smooth=True)
        o.parent=parent


def arches(p,h,r,scale,curved):
    def project(u,v):
        x,z=scale*u,h+scale*v
        if curved:
            y=-sqrt((r+.1008*(z-h))**2-x*x)
        else:
            y=-(r+.18*(z-h))*(1-abs(x/(.035+.20*z))**3.51)**.285
        return (x,y-.00038,z)
    ink(p,project)


def burger(p,loc):
    bun=item(p,'Double • sesame',loc)
    def layer(label,mat,profile,noise=.0007,ruffle=0):
        rings=[]
        phase=R.random()*tau
        for radius,z in profile:
            ring=[]
            for j in range(72):
                a=tau*j/72
                r=radius+noise*(.5*sin(7*a+phase)+.35*sin(14*a)+R.uniform(-.42,.42))
                wave=ruffle*(sin(9*a+phase)+.55*cos(19*a+.1*radius))
                ring.append((r*cos(a),r*sin(a),z+wave+noise*R.uniform(-.35,.35)))
            rings.append(ring)
        return loft(bun,label,mat,rings)
    layer('Toasted heel','Brioche',[(.042,0),(.049,.002),(.052,.009),(.051,.014),(.049,.016)])
    layer('Charred beef','Beef',[(.047,.015),(.052,.017),(.054,.022),(.053,.026),(.050,.029)],.003)
    rings=[]
    for r in (.005,.029,.035,.038,.040,.043,.046):
        rings.append([(x,y,.0307-.017*(max(0,sqrt(x*x+y*y)-.054)/.010)**1.32) for x,y,z in loop(r,r,0,.12,56)])
    cheese=loft(bun,'Melting cheddar','Cheddar',rings[::-1],False)
    cheese.modifiers.new('Slice','SOLIDIFY').thickness=.0016
    cheese.rotation_euler.z=.22
    layer('Charred beef','Beef',[(.048,.030),(.052,.032),(.053,.038),(.051,.042)],.0026)
    layer('Sliced tomato','Tomato',[(.046,.042),(.050,.043),(.051,.047),(.047,.048)])
    for i in range(2):
        leaf=layer('Ruffled lettuce','Lettuce',[(.035,.048+i*.002),(.046,.048+i*.002),(.058,.048+i*.002)],.004,.0035)
        leaf.modifiers.new('Leaf','SOLIDIFY').thickness=.0008
    layer('House sauce','Sauce',[(.042,.048),(.052,.05),(.051,.054),(.039,.055)],.002,.0008)
    layer('Glazed crown','Brioche',[(.048,.053),(.052,.056),(.052,.059),(.048,.066),(.040,.072),(.031,.076),(.021,.079),(.009,.0807),(.002,.081)])
    # One combined mesh for the visible sesame, aligned to the crown.
    v,f=[],[]
    for _ in range(64):
        theta=R.uniform(0,tau)
        tilt=R.uniform(0,tau)
        r=.043*sqrt(R.random())
        for j in range(5):
            phi=pi*(j+.03)/4.06
            for k in range(6):
                a=tau*k/6
                u=.002*cos(phi)
                w=.00081*sin(phi)*cos(a)
                x=r*cos(theta)+u*cos(tilt)-w*sin(tilt)
                y=r*sin(theta)+u*sin(tilt)+w*cos(tilt)
                z=.0815-5.22*(x*x+y*y)-207*(x*x+y*y)**2
                v.append((x,y,z+.00066*sin(phi)*sin(a)))
                if j:
                    i=len(v)-1
                    m=i+1 if k!=5 else i-5
                    f.append((i-6,m-6,m,i))
    kit.mesh('Sesame',v,f,M['Cream'],smooth=True).parent=bun


def fries(p,loc):
    carton=item(p,'Fries • small',loc)
    rings=[]
    for h in (0,.002,.058,.068):
        ring=[]
        for x,y,z in loop(.035+.20*h,.013+.18*h,h,.57):
            curve=.011*(abs(x)/.049)**2 if y<0 else .015*(1-(abs(x)/.049)**2)
            ring.append((x,y,z+curve*(h/.068)**4))
        rings.append(ring)
    o=loft(carton,'Folded carton','Cherry',rings,False)
    o.modifiers.new('Cardstock','SOLIDIFY').thickness=.0006
    arches(carton,.014,.01582,.019,False)
    for i in range(-4,5):
        for j in (-1,0,1):
            h=R.uniform(.063,.10)
            fry=box(carton,'Fry',R.choice(['Fried','Fried','Crisp']),(i*.0085,j*.009,.019+h/2),(.0076,.0078,h),.0011)
            fry.rotation_euler=(R.uniform(-.09,.09)-j*.085,R.uniform(-.1,.1)+i*.051,R.uniform(-.28,.28))


def foil(parent,loc,w,d,bump,label='Paper wrap'):
    # Mesh of folded paper with corner creases and raised perimeter.
    v,f=[],[]
    for j in range(21):
        for i in range(25):
            u,vv=(i-12)/12,(j-10)/10
            edge=max(abs(u),abs(vv))
            h=bump*(.31+.25*cos(17*u+7*vv)+.16*sin(23*vv)+R.uniform(-.12,.14))
            v.append((w*u,d*vv,h*edge**5))
            k=len(v)-1
            if i*j:
                f.append((k-26,k-25,k,k-1))
    o=kit.mesh(label,v,f,M['Paper'],smooth=True)
    o.parent=parent
    o.location=loc
    if label=='Paper wrap':
        o.data.materials.append(M['Gold'])
        o.data.materials.append(M['Cherry'])
        for j,face in enumerate(o.data.polygons):
            col,row=j%24,j//24
            if row in (1,18) and col%4!=3:
                face.material_index=1 if col%4!=1 else 2
    return o


def wrapped(p,loc):
    # Twisted paper pleats closed over the top of a takeout sandwich.
    rings=[]
    for r,h in [(.039,0),(.050,.006),(.054,.028),(.053,.056),(.042,.065),(.029,.069),(.011,.071),(.003,.071)]:
        ring=[]
        for i in range(60):
            a=tau*i/60
            q=r+.0024*sin(15*a+h*49)+R.uniform(-.001,.001)
            ring.append((q*cos(a),q*sin(a),h+R.uniform(-.002,.002)*(h>0)))
        rings.append(ring)
    o=loft(p,'Pleated wrapper','Paper',rings,True,False)
    o.data.materials.append(M['Gold'])
    o.data.materials.append(M['Cherry'])
    for j,f in enumerate(o.data.polygons):
        if j//60 in (2,4) and j%5!=4:
            f.material_index=1+(j%5==1)
    o.location=loc
    seal=lathe(o,'Paper tab','Cherry',[(.012,.073),(.012,.0733)])
    seal.location.x=-.003


def lunch(loc,angle,variant=0):
    tray=item(None,'Tray • meal',loc)
    tray.rotation_euler.z=angle
    loft(tray,'Bevelled tray','Resin',[loop(.187+r,.123+r,h,.145,64) for r,h in
                  [(0,0),(.006,.002),(.016,.017),(.017,.020),(.016,.022),(.012,.022),(.009,.018),(.002,.006),(0,.005)]])
    foil(tray,(0,0,.0054),.178,.114,.002,'Tray liner')
    for j in range(4):
        box(tray,'Liner stripe','Cherry',(-.036,-.104+j*.003,.00625),(.257,.0011,.00004),0)
    wrap=foil(tray,(-.082,-.008,.0065),.084,.081,.017)
    wrap.rotation_euler.z=.192
    if variant in (2,4):
        wrapped(tray,(-.082,-.008,.0068))
    else:
        burger(tray,(-.082,-.008,.0068))
    if variant!=3:
        fries(tray,(.064,.041,.0068))
    else:
        foil(tray,(.071,.041,.0069),.064,.047,.044)
    for j in range(3):
        loose=box(tray,'Dropped fry','Fried',(-.002+j*.035,-.054-.016*j,.011),(.008,.060,.008),.0012)
        loose.rotation_euler.z=1.36+j*.22
    for j in range(3):
        paper=box(tray,'Napkin','Paper',(-.051,.088,.0066+j*.0006),(.112,.042,.0006),.00028)
        paper.rotation_euler.z=.053*j
    return tray


def bag(loc):
    obj=item(None,'PROP_KraftBag_Hero',loc)
    obj.rotation_euler.z=-.137
    def panel(u,v,sign):
        # Pinched top, two diagonal creases from the bottom corners.
        shift=.012*v*v+.003*sin(14*v+u)
        x=.078*u+shift
        z=.245*v+.004*sin(6*u+sign)*v**4+.002*sin(17*u)*v**4
        pinch=.98/(1+exp(-32*(v-.73)))
        edge=.051*(1-.916*pinch)
        valley=exp(-((abs(u)+3*v-1)/.090)**2)*.005
        ridge=exp(-((u+1.9*v-1.17)/.074)**2)*.003
        y=edge-valley+ridge+.0032*sin(9*u+17*v)*sin(11*v+u)
        y+=.003*sin(33*u+5*v)*pinch
        return (x,sign*max(y,.002),z)

    def side(sign,v,t):
        x,y,z=panel(sign,v,1 if t>=0 else -1)
        indent=(1-abs(t))*.019*(1-exp(-v*10))
        return x-sign*indent,y*abs(t),z

    rings=[]
    for j in range(81):
        v=j/80
        ring=[panel(i/40-1,v,-1) for i in range(81)]
        ring.extend(side(1,v,i/6) for i in range(-5,6))
        ring.extend(panel(1-i/18,v,1) for i in range(37))
        ring.extend(side(-1,v,-i/6) for i in range(-5,6))
        rings.append(ring)
    paper=loft(obj,'Kraft • gusset and creases','Kraft',rings,False,False)
    paper.modifiers.new('Paper thickness','SOLIDIFY').thickness=.00031
    box(obj,'Base fold','Kraft',(0,0,.001),(.153,.098,.002))
    # Fold-over lip and a second turn over the closure.
    for j in (0,1):
        vv,ff=[],[]
        for k in range(7):
            for i in range(37):
                x,y,z=panel(i/18-1,1,-1)
                vv.append((x,y-.003*j-.002*sin(pi*k/6)-.001,z-.004*j-k*.0033))
                idx=len(vv)-1
                if k*i:
                    ff.append((idx-38,idx-37,idx,idx-1))
        fold=kit.mesh('Crimped lip',vv,ff,M['Kraft'])
        fold.parent=obj
        fold.modifiers.new('Turned edge','SOLIDIFY').thickness=.0004
    def project(u,v):
        x,y,z = panel(u*.54,.265+.177*v,-1)
        return x,y-.00077,z
    ink(obj,project,7)
    # Paper seal held against the rolled top seam.
    sticker=box(obj,'Seal', 'Cherry',(.048,-.014,.223),(.041,.0011,.024),.00042)
    sticker.rotation_euler.x=-.08
    tag=kit.label('Order no.','103',(0,-.00065,0),.018,M['Cream'])
    tag.parent=sticker
    return obj


def build():
    R.seed(771)
    kit.collection('Food • counter and dining')
    for args in [
        ('Cream',(.97,.89,.73)),('Cherry',(.59,.009,.014),.35),
        ('Cola',(.051,.008,.003),.1),('Gold',(.99,.52,.008),.36),
        ('Brioche',(.64,.212,.04),.41,.57,160),('Beef',(.096,.024,.006),.44,.95,430),
        ('Cheddar',(.97,.324,.004),.37),('Tomato',(.57,.019,.005),.28),
        ('Lettuce',(.19,.42,.023),.4,.46,209),('Sauce',(.93,.65,.36),.29),
        ('Crisp',(.95,.39,.032),.42,.4,250),('Fried',(.99,.59,.133),.45,.31,260),
        ('Kraft',(.49,.261,.106),.64,.24,405),('Paper',(.84,.72,.56),.62,.12,320),
        ('Resin',(.038,.023,.022),.41,.205,430)]:
        material(*args)
    ice=material('Ice',(.88,.95,1),.155)
    shader=ice.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Transmission Weight'].default_value=.84
    shader.inputs['IOR'].default_value=1.36
    lid=material('PET',(.85,.91,.93),.21)
    n=lid.node_tree.nodes
    link=lid.node_tree.links.new
    mix=n.new('ShaderNodeMixShader')
    mix.inputs[0].default_value=.79
    link(n.get('Principled BSDF').outputs[0],mix.inputs[1])
    link(n.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[2])
    link(mix.outputs[0],n.get('Material Output').inputs[0])
    bag((.44,3.75,1.02))
    counter=lunch((1.12,3.71,1.02),.044)
    drink(counter,(.133,-.054,.0067),'Counter • takeaway')
    drink(None,(.86,3.37,1.02),'PROP_Cup_CounterEdge')
    for j,(x,y,a) in enumerate([(4.26,-5.87,-.09),(4.26,-1.87,.136),
                                (-3.70,-4.80,.041),(-1.04,-2.61,-.13)]):
        lunch((x-.04,y,.755),a,j+1)
        if j:
            drink(None,(x+.264,y-.078,.755),'Dine in')
        else:
            drink(None,(x+.25,y-.312,.755),'PROP_Cup_WindowEdge')
    for x,y in [(-1.04,-4.80),(4.26,-3.87)]:
        drink(None,(x-.19,y+.093,.755),'Half full')
        foil(None,(x-.019,y,.7555),.091,.066,.047)
        for i in range(4):
            scrap=box(None,'Discarded fry','Crisp',(x+.113+i*.023,y-.06,.759),(.007,.062,.007))
            scrap.rotation_euler.z=R.uniform(-.42,.42)
