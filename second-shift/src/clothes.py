"""Tailoring in metre space for the Second Shift hero."""
import numpy as np
from math import sin,cos,pi,exp
from base import lines

def build(V,F,N,mesh,mat,curve):
    wine=mat("Piqué • Garnet",(.208,.018,.026),.68)
    ox=mat("Rib • Plum",(.13,.009,.016),.63)
    gold=mat("Piping • Ochre",(.67,.309,.045),.52)
    canvas=mat("Canvas • Ink",(.025,.028,.032),.77)
    denim=mat("Denim • Coal",(.014,.019,.027),.74)
    seam=mat("Binding • Slate",(.045,.047,.05),.64)
    shoe=mat("Work leather",(.019,.015,.013),.4)
    grip=mat("Rubber sole",(.008,.007,.006),.53)
    for m in [wine,ox,canvas,denim,shoe]:
        m.use_nodes=True
        n=m.node_tree.nodes
        b=n.new('ShaderNodeBump')
        t=n.new('ShaderNodeTexNoise')
        t.inputs['Scale'].default_value=480
        b.inputs['Strength'].default_value=.22
        b.inputs['Distance'].default_value=.0006
        m.node_tree.links.new(t.outputs[0],b.inputs['Height'])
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
                if not (.916<z<1.46 and abs(x)-.72*(z-1.23)<.305): continue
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
            w=.011+.004*np.sin(56*x+25*y+12*z)*np.cos(8*z)
            w+=np.exp(-((z-1.016)/.102)**2)*(.008+.008*np.sin(90*z-18*x+20*y))
            w+=.004*np.exp(-((s-.26)/.04)**2)*np.sin(80*z+30*x)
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
    # Fold-over collar, split points and stripe
    for side in (-1,1):
        rows=[]
        for t in (0,.08,.54,.79,.87,.96,1):
            row=[]
            for a in np.linspace(.035,pi+.035,31):
                point=exp(-((a-.34)/.32)**2)
                x=side*((.078+.033*t)*sin(a)+(.014+.034*t)*exp(-(a/.48)**2))
                y=-.03-(.083+.032*t)*cos(a)-.018*t*point
                z=1.473-.018*cos(a)-(.044+.041*point)*t
                row.append((x,y,z))
            rows.append(row)
        panel('Collar',rows,ox)
        curve('Collar • Stripe',rows[4],.0021,gold)
    panel('Placket',[[(x,y,z) for x in [-.016,-.014,.014,.016]] for y,z in [(-.154,1.30),(-.155,1.306),(-.137,1.34),(-.116,1.395),(-.103,1.434)]],ox)
    for y,z in [(-.155,1.32),(-.128,1.372),(-.113,1.416)]:
        panel('Button',[[(r*sin(a),y+d,z+r*cos(a)) for a in np.linspace(0,2*pi,16,endpoint=False)] for r,d in [(0,.001),(.007,0),(.007,-.004),(0,-.005)]],shoe,True,0)
    # Bib, waist and apron skirt
    profile=np.array([[.53,.237,-.019,.136],[.775,.222,-.023,.137],[.865,.197,-.012,.145],[.925,.182,-.019,.143],[.987,.179,-.034,.137],[1.042,.171,-.04,.135],[1.14,.183,-.04,.136],[1.25,.2,-.036,.14],[1.302,.19,-.031,.137]])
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
        path=[(.088,-.156,1.284),(.086,-.15,1.30),(.086,-.125,1.35),(.082,-.108,1.399),(.088,-.083,1.44),(.089,-.018,1.484),(.078,.05,1.457),(.051,.068,1.44),(0,.074,1.432)]
        panel("Neck tape",[[(s*(x+d),y,z) for d in (-.013,-.012,.012,.013)] for x,y,z in path],canvas)
        panel('Ties',[[(s*(x+d),y,z) for d in (-.014,-.011,.011,.014)] for x,y,z in [(0,.107,.98),(.032,.118,.952),(.055,.127,.883),(.079,.114,.82),(.069,.103,.682+s*.036)]],canvas)
        angles=np.linspace(0,2*pi,36,endpoint=False)
        def ring(z,w,cy,l):
            return [(s*(.197+w*sin(a)*(1+.12*cos(a)+.32*cos(a)**6)+l*.035*cos(a)),cy-l*cos(a),z) for a in angles]
        panel('Sole',[ring(*r) for r in [(-.017,0,-.077,0),(-.017,.067,-.077,.153),(-.013,.068,-.077,.154),(.01,.068,-.077,.154),(.013,.066,-.077,.152),(.014,0,-.077,0)]],grip,True,0)
        panel('Shoe',[ring(*r) for r in [(0,.065,-.077,.151),(.025,.067,-.077,.151),(.051,.064,-.073,.148),(.072,.054,-.057,.115),(.104,.047,-.017,.07),(.133,.046,-.012,.062),(.134,.039,-.012,.057)]],shoe,True)
        curve('Welt',ring(.012,.068,-.077,.154),.0014,seam)
        for j in range(5):
            curve('Lace',[(s*(.198+x),-.145+j*.014+.012*(x/.031)**2,.082+j*.006-.011*(x/.031)**2) for x in np.linspace(-.031,.031,7)],.002,seam)
