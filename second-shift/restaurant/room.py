"""Architectural shell of the glass corner store. All dimensions in metres."""
from kit import *
from random import Random

def stone(name,a,b,roughness,frequency,aspect=(1,1,1)):
    m=mat(name,a,roughness,bump=.00042,scale=142)
    t=m.node_tree; p=t.nodes['Principled BSDF']
    tex=t.nodes.new('ShaderNodeTexCoord')
    xyz=t.nodes.new('ShaderNodeVectorMath')
    xyz.operation='MULTIPLY';xyz.inputs[1].default_value=aspect
    t.links.new(tex.outputs['Object'],xyz.inputs[0])
    noise=t.nodes.new('ShaderNodeTexNoise')
    t.links.new(xyz.outputs[0],noise.inputs[0])
    noise.inputs['Scale'].default_value=frequency
    noise.inputs['Detail'].default_value=5
    noise.inputs['Roughness'].default_value=.62
    tone=t.nodes.new('ShaderNodeValToRGB')
    for el,col,pos in zip(tone.color_ramp.elements,[a,b],[.19,.8]):
        el.position=pos;el.color=(*rgb(col),1)
    t.links.new(noise.outputs[0],tone.inputs[0]);t.links.new(tone.outputs[0],p.inputs[0])
    rr=t.nodes.new('ShaderNodeMapRange')
    rr.inputs['To Min'].default_value=roughness-.048;rr.inputs['To Max'].default_value=roughness+.056
    t.links.new(noise.outputs[0],rr.inputs[0]);t.links.new(rr.outputs[0],p.inputs['Roughness'])
    return m

def panels(name,rows,material,bevel=.002):
    verts=[];faces=[]
    for (x,y,z),(dx,dy,dz) in rows:
        k=len(verts)
        for h in (-1,1):
            for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                verts.append((x+dx*i/2,y+dy*j/2,z+dz*h/2))
        faces.extend(tuple(k+i for i in f) for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    return mesh(name,verts,faces,material,False,bevel)

def emitter(name,color,day,after):
    m=mat(name,color,.34,emit=day)
    night(m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'],day,after)
    m.cycles.emission_sampling='NONE'
    return m

def glazing():
    """Thin architectural glass. Fresnel-weighted transparent and glossy rays,
    with an antialiasable surface film rather than a second camera image."""
    m=mat('Low iron • wet pane','#e0f6fc')
    t=m.node_tree
    def n(kind):return t.nodes.new('ShaderNode'+kind)
    reflection=n('BsdfAnisotropic')
    reflection.inputs['Color'].default_value=(.94,.985,1.,1)
    reflection.inputs['Roughness'].default_value=.037
    clear=n('BsdfTransparent')
    night(clear.inputs[0],(.882,.933,.956,1),(.38,.57,.67,1))
    fres=n('Fresnel');fres.inputs[0].default_value=1.52
    # The two interfaces are approximated as a single pane. Slightly stronger
    # coating in state 2 for the reflected performance.
    ratio=n('Math');ratio.operation='MULTIPLY_ADD';ratio.use_clamp=True
    ratio.inputs[1].default_value=.9
    night(ratio.inputs[2],.042,.265)
    t.links.new(fres.outputs[0],ratio.inputs[0])
    coords=n('TexCoord');stretch=n('VectorMath');stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(1,1,.096)
    t.links.new(coords.outputs['Object'],stretch.inputs[0])
    streak=n('TexNoise');streak.inputs['Scale'].default_value=91
    t.links.new(stretch.outputs[0],streak.inputs[0])
    ramp=n('MapRange')
    ramp.inputs['From Min'].default_value=.46;ramp.inputs['From Max'].default_value=.73
    ramp.inputs['To Min'].default_value=.009;ramp.inputs['To Max'].default_value=.052
    t.links.new(streak.outputs[0],ramp.inputs[0])
    t.links.new(ramp.outputs[0],reflection.inputs['Roughness'])
    mix=n('MixShader')
    t.links.new(ratio.outputs[0],mix.inputs[0])
    t.links.new(clear.outputs[0],mix.inputs[1]);t.links.new(reflection.outputs[0],mix.inputs[2])
    t.links.new(mix.outputs[0],t.nodes['Material Output'].inputs[0])
    return m

def droplets():
    # Flattened ellipsoids on the outside of the main pane, including tails.
    rng=Random(625)
    verts=[];faces=[]
    for i in range(4200):
        y=rng.uniform(-2.87,3.49);z=rng.uniform(.8,2.77)
        radius=.00034+.00265*rng.random()**3
        height=radius*rng.uniform(1,2.15)
        tail=height*(rng.uniform(3,19) if i%43==0 else .7)
        k=len(verts)
        for u,w in [(-height,.05),(-height*.40,.94),(0,1),(.62*height,.53),(tail,.036)]:
            for a in range(5):
                v=2*pi*a/5
                verts.append((5.605+radius*w*.72*cos(v),y+radius*w*sin(v),z+u))
        for j in range(4):
            for a in range(5):
                s=k+j*5+a;e=k+j*5+(a+1)%5;faces.append((s,e,e+5,s+5))
    m=mat('Condensation • silver','#9ebed6',.08,.32)
    p=m.node_tree.nodes['Principled BSDF']
    p.inputs['Transmission Weight'].default_value=.44
    p.inputs['IOR'].default_value=1.33
    ob=mesh('Rain • catchlight beads',verts,faces,m,True)
    ob.visible_shadow=False
    switch(ob,'hide_render',True,False);switch(ob,'hide_viewport',True,False)

def build():
    collection('01 · Shell')
    alloy=mat('Manganese • satin','#343437',.29,.72)
    rubber=mat('Gasket','#15171b',.59)
    edge=mat('Extruded brass','#cc9951',.3,.86)
    inox=mat('Sill • brushed steel','#afaea5',.255,.87,bump=.000075,scale=480)
    plaster=mat('Lime wash','#e2d7be',.79,bump=.001,scale=45)
    ox=mat('Paprika','#9f2920',.47)
    gold=mat('Honey','#feb926',.52)
    basalt=mat('Anodised coal','#212123',.41,.2)
    walnut=stone('Walnut • vertical','#4d271b','#ad6642',.45,3.6,(24,23,1))
    oak=stone('Rift oak','#87502c','#e4bc7e',.44,2.1,(28,1.6,12))
    oak_x=stone('Rift oak • cut','#89442b','#d99454',.43,2.5,(1.6,21,17))
    quartz=stone('Terrazzo • warm grey','#847565','#b8ac9a',.325,3.6)
    tile=stone('Terrazzo • smoked','#4b4442','#85776c',.315,4)
    led=emitter('Concealed · 3000K','#ffc36a',3.6,4.1)
    white=emitter('Linear · opal','#ffdeac',6.9,4.8)
    glass=glazing()
    box('Slab • grout',(0,.25,-.086),(11.3,14.6,.15),basalt)
    panels('Large format stone • dining',[((-5.2+.8*i,-6.6375+.725*j,-.015),(.797,.722,.03)) for i in range(14) for j in range(20) if i not in (7,8,9)],quartz)
    panels('Walkway • graphite',[((-5.2+.8*i,-6.6375+.725*j,-.015),(.797,.722,.03)) for i in (7,8,9) for j in range(20)],tile)
    for x in (0,2.4):
        box('Copper inlay',(x,.25,.0002),(.013,14.49,.001),edge)
    # Back wall and service bay
    box('North wall',(0,7.58,1.825),(11.5,.16,3.65),plaster)
    box('West wall',(-5.69,.25,1.825),(.18,14.6,3.65),plaster)
    box('Kitchen return',(1.73,6.18,1.76),(.16,2.62,3.52),basalt,.008)
    box('Return • front',(1.73,4.855,1.77),(.17,.032,3.54),oak_x,.005)
    panels('Backsplash', [((-5.43+i*.36,7.477,.48+j*.187),(.354,.032,.18)) for j in range(13) for i in range(19)],plaster,.003)
    panels('Service screen',[((1.83,4.91+i*.078,1.7),(.054,.055,3.4)) for i in range(33)],walnut,.005)
    panels('Foyer battens',[((1.86+i*.084,7.443,1.724),(.071,.083,3.44)) for i in range(45)],walnut,.003)
    for x in [3.18,4.32]:
        box('Door • frame',(x,7.35,1.21),(1.05,.10,2.42),alloy,.01)
        box('Door • flush',(x,7.29,1.18),(.959,.038,2.29),basalt,.008)
        box('Door • plate',(x-.334,7.26,1.04),(.08,.02,.28),inox,.004)
        line('Pull',[(x-.334,7.24,1.05),(x-.334,7.17,1.05),(x-.14,7.17,1.05)],.018,inox)
        for z in [2.05,.36]:
            cyl('Hinge',(x+.482,7.266,z),.014,.15,inox)
    label('Guests','WC',(3.18,7.262,1.76),.252,white)
    label('Crew','ПЕРСОНАЛ',(4.32,7.262,1.76),.121,white)
    box('Foyer cove',(3.71,7.16,2.71),(3.68,.22,.07),basalt,.012)
    box('Foyer wash',(3.71,7.16,2.671),(3.48,.133,.018),led,.005)
    # Wall opposite the windows. A large graphic relief and fine timber flutes.
    collection('02 · Brand wall')
    panels('Wainscot',[((-5.558,-6.91+i*.122,.5),(.065,.115,1)) for i in range(85)],walnut,.005)
    box('Wainscot cap',(-5.507,-1.87,1.008),(.132,10.25,.04),oak,.005)
    box('Kick plate',(-5.511,-1.875,.068),(.04,10.25,.136),alloy)
    box('Wall chalk',(-5.574,-4.12,2.186),(.055,5.66,2.31),basalt)
    for y in [-6.91,-1.33]:
        box('Reveal • brass',(-5.526,y,2.19),(.03,.024,2.31),edge)
    def wall_disk(y,z,r,m):
        cyl('Relief',(-5.511,y,z),r,.025,m,.004,(0,pi/2,0),96)
    wall_disk(-5.72,2.21,.866,ox)
    wall_disk(-2.04,1.76,.576,gold)
    for j in range(5):
        line('Arches • relief',[(-5.478,-6.9+i*.035,1.355+j*.094+1.11*abs(sin(pi*i/79))) for i in range(159)],.014,plaster)
    label('Wordmark',"McDonald’s",(-5.45,-4.06,2.862),.496,white,(pi/2,0,pi/2))
    panels('Kiosk wall • ribs',[((-5.54,-1.21+i*.075,2.242),(.09,.043,2.44)) for i in range(61)],oak,.004)
    # Corner glazing, lower guards and sill
    collection('03 · Glass and entrance')
    box('East knee wall',(5.558,.25,.368),(.12,14.5,.736),basalt)
    panels('Sill • walnut panels',[((5.488,-6.64+.725*i,.394),(.036,.716,.645)) for i in range(20)],walnut,.004)
    box('Steel rail',(5.44,.25,.74),(.315,14.51,.062),inox,.012)
    box('Shadow seam',(5.48,.25,.69),(.034,14.5,.022),rubber)
    box('Trim • lower rail',(5.465,.25,.671),(.021,14.5,.018),edge,.003)
    box('East • head',(5.60,.25,3.446),(.202,14.52,.47),alloy)
    for z in (.796,3.182):
        box('Storefront • rail',(5.578,.25,z),(.124,14.52,.067),alloy,.006)
        box('Storefront • gold line',(5.516,.25,z),(.008,14.52,.009),edge)
    divisions=[-7,-4.87,-2.87,-.87,.34,3.48,5.56,7.5]
    for y in divisions:
        box('Mullion',(5.584,y,1.977),(.154,.085,2.457),alloy,.007)
        box('Extrusion • vertical inlay',(5.502,y-.019,1.977),(.008,.012,2.37),inox,.001)
    for i,(a,b) in enumerate(zip(divisions,divisions[1:])):
        o=mesh('Hero • glass' if i==4 else 'East pane',[(5.6,a,.79),(5.6,a,3.2),(5.6,b,3.2),(5.6,b,.79)],[(0,1,2,3)],glass)
        for y in (a+.05,b-.05):box('Seal',(5.579,y,1.98),(.07,.018,2.37),rubber,.001)
    droplets()
    box('Entrance • head',(0,-7,3.399),(11.27,.18,.525),alloy)
    for x in (-5.58,-3.52,-1.51,.51,1.57,2.63,4.11,5.58):
        box('Entrance • upright',(x,-7,1.57),(.084,.141,3.15),alloy,.005)
    mesh('South glass',[(-5.6,-7.006,0),(5.6,-7.006,0),(5.6,-7.006,3.17),(-5.6,-7.006,3.17)],[(0,1,2,3)],glass)
    for z in (.06,2.47,3.12):box('Transom',(0,-7,z),(11.26,.15,.096),alloy,.005)
    for x in (1.43,1.71):
        line('D pull',[(x,-6.98,.86),(x,-6.86,.86),(x,-6.86,1.55),(x,-6.98,1.55)],.024,inox)
    box('Entrance mat',(1.55,-6.34,.005),(2.81,1.28,.01),rubber,.004)
    panels('Entrance mat • rib',[((1.55,-6.94+i*.027,.012),(2.74,.015,.006)) for i in range(45)],alloy,.001)
    box('Exit • case',(1.57,-6.887,2.742),(.884,.14,.276),basalt,.012)
    box('Exit • opal',(1.57,-6.804,2.742),(.845,.032,.23),emitter('Exit green','#058853',1.8,1.9))
    label('Exit','ВЫХОД',(1.57,-6.78,2.745),.208,white,(pi/2,0,pi))
    ceiling(basalt,alloy,edge,oak,oak_x,led,white)

def ceiling(black,steel,edge,oak,across,led,white):
    collection('04 · Rafts and luminaires')
    box('Plenum',(0,.25,3.717),(11.4,14.7,.134),black)
    panels('Baffles • dining', [((-5.46+i*.136,-1.92,3.526),(.063,10.07,.21)) for i in range(47)],oak,.004)
    panels('Baffles • window', [((3.095+i*.129,.24,3.493),(.059,14.42,.235)) for i in range(19)],oak,.003)
    panels('Baffles • line', [((-1.94,1.34+.121*i,3.40),(7.22,.059,.245)) for i in range(27)],across,.002)
    panels('Tray • central ribs',[((1.99,y,3.546),(2.31,.064,.186)) for y in range(-6,8)],steel)
    for x in [.69,2.978]:
        box('Spine',(x,.23,3.38),(.136,14.4,.15),steel,.008)
        box('Spine • recessed light',(x,.23,3.299),(.055,14.4,.018),led,.004)
    for y in (-5.85,-3.85,-1.85,.15,2.15,4.15,6.15):
        for x in (4.39,):
            box('Window troffer',(x,y,3.28),(.44,1.72,.18),steel,.024)
            box('Window rim',(x,y,3.185),(.39,1.665,.036),edge,.012)
            box('Window diffuser',(x,y,3.163),(.344,1.612,.027),white,.009)
            for d in (-.136,.136):box('Tube channel',(x+d,y,3.145),(.008,1.61,.011),steel,.002)
        for x in (1.39,2.28):
            cyl('Can',(x,y,3.385),.102,.184,black,.008)
            cyl('Downlight',(x,y,3.288),.076,.016,white,.003)
    for y in (-4.80,-2.61):
        for x in (-3.7,-1.04):
            cyl('Ceiling rose',(x,y,3.415),.123,.06,steel,.01)
            cyl('Flex',(x,y,2.892),.009,1.05,black)
            cyl('Brass ferrule',(x,y,2.38),.052,.186,edge,.008)
            v=[];f=[]
            for j,(r,z) in enumerate([(.078,.158),(.106,.152),(.141,.117),(.185,.092),(.245,.023),(.25,.004),(.25,-.011),(.237,-.019)]):
                for i in range(48):
                    v.append((x+r*cos(tau*i/48),y+r*sin(tau*i/48),2.156+z))
                    k=j*48+i;q=j*48+(i+1)%48
                    if j:f.append((k-48,k,q,q-48))
            mesh('Spun shade',v,f,black,True)
            cyl('Reflector',(x,y,2.137),.236,.015,led,.005)
            ball('Pearl',(x,y,2.128),(.094,.094,.084),white)
    for x in (-4.34,-2.05,.26):
        box('Service • light well',(x,2.416,3.193),(2.06,.233,.15),black,.014)
        box('Service • opal',(x,2.416,3.109),(1.92,.17,.025),white,.008)
    for x,y in [(-2.41,.03),(1.86,-2.7),(1.86,3.6),(-3.55,-5.95)]:
        box('Air handler',(x,y,3.357),(.656,.646,.14),black,.016)
        panels('Vent • vanes',[((x-.27+i*.036,y,3.281),(.016,.551,.02)) for i in range(16)],steel,.002)
    for y in [5.46,6.87]:
        box('Prep • opal',(-1.85,y,3.47),(6.37,.346,.083),white,.023)
    collection('05 · Light rig')
    def key(name,pos,target,tint,size,day,dark,height=None):
        o=area(name,pos,target,day,tint,size,height)
        if name in ('Cool bounce','Blue hour','Street fill','Window daylight','Entry daylight','South sky','East sky'):
            o.visible_glossy=False
        switch(o.data,'energy',day,dark)
        return o
    for y in [-4.84,-2.61]:
        for x in (-3.7,-1.04):
            key('Dome lamp',(x,y,2.03),(x,y,.6),'#ffbc74',.423,21,13)
    for y in [-5.0,-1.4,2.25,5.75]:
        key('Window practical',(4.42,y,3.113),(4.38,y,.2),'#ffd195',.39,67,26,3.13)
    key('Register',(-1.98,2.38,3.06),(-1.96,3.72,.5),'#ffddac',6.5,162,69,.47)
    key('Kitchen fill',(-2.,5.44,3.38),(-2.,6.23,.7),'#fff2dc',6.1,172,78,1.7)
    key('Cool bounce',(1.83,-1.24,3.09),(1.66,1.1,.29),'#8fcdff',2.1,26,29,6)
    key('Foyer',(3.74,7.011,2.6),(3.73,7.43,1.2),'#ffc381',3.3,25,12,.21)
    key('West fill',( -4.92,-3.8,3.28),(-5.6,-4,1.61),'#ffd297',.21,40,19,4.52)
    key('Kiosk fill',(-3.9,-.51,3.18),(-4.3,.14,.72),'#ffddbe',2.3,37,8,1.3)
    for y in [-4.7,1.82,5.8]:
        key('Blue hour',(5.89,y,2.32),(2.42,y-.72,1.32),'#61bfff',2.35,0,85,3.1)
    key('Street fill',(1.54,-7.26,2.17),(1.69,-4.43,.88),'#457ed1',5.38,0,83,2.17)
    key('Window daylight',(5.87,.1,2.09),(1.44,.2,.79),'#e1f3ff',2.75,560,0,12.41)
    key('Entry daylight',(0,-7.24,2.145),(.3,-3.02,1.13),'#fff0dd',9.4,410,0,2.65)
    # Skylight over the two street canyons. The walls opposite are in shadow.
    key('East sky',(13.8,0,9),(22.6,0,1.52),'#fff3df',28,13600,0,10)
    key('South sky',(0,-14,9),(0,-23,1.52),'#fff3df',26,12200,0,10)
    # Exterior signs on the corner parapet.
    from counter import arches
    collection('06 · Exterior fascia')
    letter=emitter('Facade · warm white','#fff4da',1.8,3.8)
    gold=emitter('Facade · gold','#ffb911',1.6,3.)
    box('Parapet',(0,.25,3.92),(11.45,14.73,.45),steel,.008)
    for x in (-5.56,5.56):
        box('South pier',(x,-7.12,1.58),(.17,.18,3.22),black,.01)
    box('South sign',(0,-7.14,3.62),(11.55,.18,.96),black,.012)
    box('East sign',(5.73,.27,3.65),(.18,14.81,.903),black,.012)
    box('Roof cap',(0,.25,4.163),(11.74,15,.082),steel,.012)
    for x in (-3.82,4.36):
        arches(x,-7.25,3.275,.78,gold)
    for y in (-5.29,5.81):
        arches(5.85,y,3.29,.78,gold).rotation_euler.z=pi/2
    for pos,ang in [((.25,-7.252,3.599),0),((5.842,.25,3.633),pi/2)]:
        sign=label('Facade sign','McDonald’s',pos,1.,letter,(pi/2,0,ang))
        sign.data.extrude=.026
    box('South reveal',(0,-7.24,3.184),(11.49,.033,.014),led)
    box('East reveal',(5.824,.28,3.235),(.032,14.87,.016),led)
