"""Tailoring in metre space for the Second Shift hero."""
import numpy as np
from math import sin,cos,pi,exp
from base import lines

def build(V,F,N,mesh,mat,curve):
    wine=mat("Piqué • Garnet",(.098,.008,.013),.75)
    ox=mat("Rib • Plum",(.081,.006,.009),.72)
    gold=mat("Piping • Ochre",(.52,.222,.029),.52)
    canvas=mat("Canvas • Ink",(.018,.021,.024),.77)
    denim=mat("Denim • Coal",(.014,.019,.027),.74)
    seam=mat("Binding • Slate",(.045,.047,.05),.64)
    shoe=mat("Work leather",(.019,.015,.013),.4)
    grip=mat("Rubber sole",(.008,.007,.006),.53)
    for m in [wine,ox,canvas,denim,shoe]:
        m.use_nodes=True
        n=m.node_tree.nodes
        b=n.new('ShaderNodeBump')
        t=n.new('ShaderNodeTexNoise')
        t.inputs['Scale'].default_value=910
        # Warp and weft cross on the bias in object space.
        sock=m.node_tree.links.new
        coord=n.new('ShaderNodeTexCoord').outputs['Object']
        sock(coord,t.inputs[0])
        cross=n.new('ShaderNodeMath')
        cross.operation='MULTIPLY'
        for i in range(2):
            wave=n.new('ShaderNodeTexWave')
            wave.bands_direction='DIAGONAL'
            wave.inputs['Scale'].default_value=190+40*i
            wave.inputs['Distortion'].default_value=.21
            mapping=n.new('ShaderNodeMapping')
            mapping.inputs['Rotation'].default_value[1]=i*pi/2
            sock(coord,mapping.inputs[0])
            sock(mapping.outputs[0],wave.inputs[0])
            sock(wave.outputs[0],cross.inputs[i])
        mix=n.new('ShaderNodeMath')
        mix.operation='ADD'
        sock(t.outputs[0],mix.inputs[0])
        sock(cross.outputs[0],mix.inputs[1])
        p=next(i for i in n if i.type=='BSDF_PRINCIPLED')
        tint=n.new('ShaderNodeMixRGB')
        color=list(p.inputs[0].default_value)
        tint.inputs[1].default_value=[v*.71 for v in color[:3]]+[1.]
        tint.inputs[2].default_value=[v*1.26 for v in color[:3]]+[1.]
        sock(t.outputs[0],tint.inputs[0])
        sock(tint.outputs[0],p.inputs[0])
        p.inputs['Specular IOR Level'].default_value=.27
        if m!=shoe:
            p.inputs['Sheen Weight'].default_value=.024
        b.inputs['Strength'].default_value=.14
        b.inputs['Distance'].default_value=.0006
        m.node_tree.links.new(mix.outputs[0],b.inputs['Height'])
        m.node_tree.links.new(b.outputs[0],next(i for i in n if i.type=='BSDF_PRINCIPLED').inputs['Normal'])
    def panel(name,rows,m,closed=False,thick=.002):
        k=len(rows[0])
        fs=[(r*k+i,r*k+(i+1)%k,(r+1)*k+(i+1)%k,(r+1)*k+i)
             for r in range(len(rows)-1) for i in range(k if closed else k-1)]
        ob=mesh(name,sum(rows,[]),fs,m,2)
        if thick:
            mod=ob.modifiers.new("Cloth edge","SOLIDIFY")
            mod.thickness=thick
            mod.offset=0
        return ob
    helper='\n'.join(lines).split('g helper-tights\n')[1].split('\ng ')[0].splitlines()
    faces=[tuple(int(i.split('/')[0])-1 for i in l.split()[1:]) for l in helper if l.startswith('f ')]
    for shirt in [False,True]:
        selected=[]
        for f in faces:
            x,y,z=V[list(f)].mean(0)
            if shirt:
                if not (.916<z<1.449 and abs(x)-.72*(z-1.23)<.305): continue
            elif not (.102<z<.979 and abs(x)<.32): continue
            selected.append(f)
        ids,idx=np.unique(selected,return_inverse=True)
        p=V[ids].copy()
        idx=idx.reshape(-1,4)
        norm=np.zeros_like(p)
        for f in idx:
            a,b,c,d=p[f]
            nn=np.cross(c-a,d-b)
            norm[f]+=nn/(np.linalg.norm(nn)+1e-10)
        norm/=np.linalg.norm(norm,axis=1)[:,None]+1.e-10
        x,y,z=p.T
        s=np.abs(x)
        if shirt:
            w=.010+.003*np.sin(56*x+25*y+12*z)*np.cos(8*z)
            w+=np.exp(-((z-1.016)/.102)**2)*(.007+.011*np.sin(97*z-21*x+24*y))
            w+=.005*np.exp(-((s-.26)/.061)**2)*np.sin(94*z+32*x)
            w+=.004*np.exp(-((s-.154)/.047)**2)*np.sin(42*z+19*y+9*x)*np.sin(86*x)
            w*=np.clip((1.465-z)/.050,.23,1.)
        else:
            w=.017+.004*np.sin(46*x-14*y+20*z)
            w+=np.exp(-((z-.501)/.12)**2)*.009*np.sin(80*z-26*x+26*y)
            w+=np.exp(-((z-.17)/.09)**2)*(.009+.009*np.sin(90*z+30*x+20*y))
            w*=np.clip((s-.003)/.04,.22,1.)
        p+=norm*w[:,None]
        ob=mesh("Polo" if shirt else "Trousers",p.tolist(),idx.tolist(),wine if shirt else denim,2)
        mod=ob.modifiers.new("Turned edge","SOLIDIFY")
        mod.thickness=.003
        mod.offset=0
    # Sample the subdivided polo before posing so the button stand follows its slope.
    import bpy
    from mathutils.bvhtree import BVHTree
    surf=BVHTree.FromObject(ob,bpy.context.evaluated_depsgraph_get())
    def front(x,z):
        pt=surf.ray_cast((x,-.3,z),(0,1,0))[0]
        return pt.y if pt else -.088
    def top(x,y):
        pt=surf.ray_cast((x,y,1.56),(0,0,-1))[0]
        return pt.z if pt else 1.394
    # A folded stand and two tapered collar leaves. Curves in millimetres.
    for side in (-1,1):
        # Double topstitching across the shoulder saddle
        for offset in (-.003,.002):
            pts=[]
            for x in np.linspace(.103,.205,32):
                y=-.015+offset-.017*(x-.103)
                pts.append((side*x,y,top(side*x,y)+.00065))
            curve("Topstitching",pts,.00046,ox)

        def row(coords):
            return [(side*x*.001,y*.001,z*.001) for x,y,z in coords]
        band=row([(0,-86,1431),(17,-85,1437),(33,-78,1444),(53,-62,1458),(66,-42,1466),
                  (75,-18,1477),(72,4,1478),(56,21,1480),(30,30,1480),(0,32,1480)])
        base=row([(0,-94,1414),(19,-92,1416),(44,-86,1423),(69,-69,1431),(86,-47,1439),
                  (103,-17,1447),(98,13,1445),(80,38,1443),(48,49,1438),(0,50,1435)])
        def lerp(A,B,t):
            return [tuple((1-t)*a+t*b for a,b in zip(u,v)) for u,v in zip(A,B)]
        panel('Collar stand',[base,lerp(base,band,.52),band,[(x*.91,(y+.023)*.91-.023,z-.003) for x,y,z in band]],wine)
        upper=row([(12,-90,1432),(17,-90,1437),(34,-82,1446),(53,-65,1459),(68,-44,1468),
                   (77,-18,1479),(74,6,1480),(58,24,1482),(31,32,1482),(0,34,1482)])
        lower=row([(51,-118,1373),(54,-119,1373),(66,-110,1389),(87,-87,1413),(105,-55,1434),
                   (119,-16,1457),(116,23,1458),(97,58,1446),(51,64,1425),(0,60,1424)])
        rows=[]
        for t in (0,.05,.22,.46,.70,.84,.96,1):
            rows.append([(x*(1+.024*sin(t*pi)),y+.033*(y+.027)*sin(t*pi),z+.003*sin(t*pi)) for x,y,z in lerp(upper,lower,t)])
        panel('Collar',rows,ox)
        def smooth(row):
            a=np.array([row[0],*row,row[-1]])
            return [tuple(((1-t)**3*u+(3*t**3-6*t*t+4)*v+(-3*t**3+3*t*t+3*t+1)*w+t**3*q)/6)
                    for u,v,w,q in zip(a,a[1:],a[2:],a[3:]) for t in np.arange(0,1,.20)]+[row[-1]]
        curve('Collar • Stripe',smooth(rows[5]),.00185,gold)
        curve('Collar • Edge',smooth(rows[-1]),.0011,ox)
    panel('Placket',[[(x,front(x,z)-.0024,z) for x in [-.015,-.014,.014,.015]] for z in np.linspace(1.285,1.428,20)],wine)
    for x in [-.012,.012]:
        curve("Placket welt",[(x,front(x,z)-.0037,z) for z in np.linspace(1.29,1.425,28)],.00052,ox)
    for z in [1.315,1.357,1.399]:
        y=front(0,z)-.004
        slope=(front(0,z+.003)-front(0,z-.003))/.006
        panel('Button',[[(r*sin(a),y+d+r*cos(a)*slope,z+r*cos(a)) for a in np.linspace(0,2*pi,16,endpoint=False)] for r,d in [(0,.001),(.006,0),(.006,-.003),(0,-.003)]],shoe,True,0)
    # Rib-knit cuff, aligned with the actual open sleeve loops.
    from collections import Counter
    boundary=Counter(tuple(sorted((i,j))) for f in idx for i,j in zip(f,(*f[1:],f[0])))
    for side in (-1,1):
        edges={e for e,count in boundary.items() if count==1 and p[e[0],0]*side>.23}
        root,i=edges.pop()
        loop=[root]
        while i!=root:
            loop.append(i)
            e=next((e for e in edges if i in e),None)
            if e is None: break
            edges.remove(e)
            i=e[1] if i==e[0] else e[0]
        if i==root:
            bottom=p[loop]
            center=bottom.mean(axis=0)
            rows=[]
            for t in (0,.05,.79,.98,1):
                rows.append((center+(bottom-center)*(1.053+.035*t)+np.array([.002-.014*t,-.002+.003*t,-.002+.010*t])*[side,1,1]).tolist())
            panel("Sleeve cuff",rows,ox,True)
    # Bib, waist and apron skirt
    profile=np.array([[.53,.237,-.019,.136],[.775,.222,-.023,.137],[.865,.197,-.012,.145],[.925,.177,-.019,.143],[.987,.164,-.034,.137],[1.042,.171,-.04,.135],[1.14,.183,-.04,.136],[1.25,.2,-.036,.14],[1.302,.19,-.031,.137]])
    def apron(a,z,offset=0):
        rx,cy,ry=[np.interp(z,profile[:,0],p) for p in profile.T[1:]]
        dr=offset+min(1,max(0,(z-1.10)*10))*.017*(a/.64)**2+.004*sin(11*a+4*z)+.004*sin(17*a-5*z)*max(0,(.96-z)*2)
        return ((rx+dr)*sin(a),cy-(ry+dr)*cos(a),z)
    for zs,span in [(np.linspace(.538,.994,27),1.58),(np.linspace(.973,1.295,18),.64)]:
        rows=[[apron(a,z) for a in np.linspace(-span,span,45)] for z in zs]
        panel("Apron",rows,canvas)
        for i in [0,-1]:
            curve('Selvedge',[r[i] for r in rows],.0018,seam)
            curve('Hem',rows[i],.0016,seam)
    panel("Waist",[[apron(a,z,.007) for a in np.linspace(0,2*pi,64,endpoint=False)] for z in [.957,.96,.993,.996]],canvas,True)
    pocket=[[apron(a,z,.008) for a in np.linspace(-.51,.51,21)] for z in [.739,.75,.891,.899]]
    panel("Pocket",pocket,canvas)
    curve('Pocket binding',pocket[-1],.002,seam)
    curve('Divider',[r[8] for r in pocket],.0013,seam)
    for s in [-1,1]:
        strap=[]
        for z in np.linspace(1.282,1.408,18):
            cx=.107-.009*(z-1.282)/.126
            strap.append([(s*(cx+d),front(s*(cx+d),z)-.004-.011*exp(-((z-1.291)/.028)**2),z) for d in (-.012,-.011,0,.011,.012)])
        for y in np.linspace(-.064,.018,15):
            cx=.095-.02*(y+.064)/.116
            strap.append([(s*(cx+d),y,top(s*(cx+d),y)+.003) for d in (-.012,-.011,0,.011,.012)])
        panel("Neck tape",strap,canvas)
        for i in (0,-1):
            curve("Tape seam",[r[i] for r in strap],.00064,seam)
        panel('Ties',[[(s*(x+d),y,z) for d in (-.014,-.011,.011,.014)] for x,y,z in [(0,.107,.98),(.032,.118,.952),(.055,.127,.883),(.079,.114,.82),(.069,.103,.682+s*.036)]],canvas)
        angles=np.linspace(0,2*pi,36,endpoint=False)
        def ring(z,w,cy,l):
            return [(s*(.197+w*sin(a)*(1+.12*cos(a)+.32*cos(a)**6)+l*.035*cos(a)),cy-l*cos(a),z) for a in angles]
        panel('Sole',[ring(*r) for r in [(-.017,0,-.077,0),(-.017,.067,-.077,.153),(-.013,.068,-.077,.154),(.01,.068,-.077,.154),(.013,.066,-.077,.152),(.014,0,-.077,0)]],grip,True,0)
        panel('Shoe',[ring(*r) for r in [(0,.065,-.077,.151),(.025,.067,-.077,.151),(.051,.064,-.073,.148),(.072,.054,-.057,.115),(.104,.047,-.017,.07),(.133,.046,-.012,.062),(.134,.039,-.012,.057)]],shoe,True)
        curve('Welt',ring(.012,.068,-.077,.154),.0014,seam)
        for j in range(5):
            curve('Lace',[(s*(.198+x),-.145+j*.014+.012*(x/.031)**2,.082+j*.006-.011*(x/.031)**2) for x in np.linspace(-.031,.031,7)],.002,seam)
