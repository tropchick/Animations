"""Tailored six-panel cap and deterministic short layered groom, dimensions in metres."""
import numpy as np
from math import sin,cos,pi,sqrt,exp
from random import Random

def build(V,F,N,mesh,mat,curve):
    rand=Random(81).uniform
    wine=mat('Crown • oxblood cotton',(.094,.009,.021),.78)
    trim=mat('Waxed thread',(.228,.041,.046),.69)
    gold=mat('Antique brass',(.46,.22,.059),.37)
    dark=mat('Eyelet',(.016,.004,.003),.64)
    if gold.use_nodes:
        gold.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.68
    if wine.use_nodes:
        tree=wine.node_tree
        bs=tree.nodes.get('Principled BSDF')
        if bs:
            noise=tree.nodes.new('ShaderNodeTexNoise')
            tex=tree.nodes.new('ShaderNodeTexCoord')
            tree.links.new(tex.outputs['Object'],noise.inputs['Vector'])
            noise.inputs['Scale'].default_value=790
            noise.inputs['Detail'].default_value=2.3
            # A larger scale dye variation remains visible in medium shots.
            dye=tree.nodes.new('ShaderNodeTexNoise')
            tree.links.new(tex.outputs['Object'],dye.inputs['Vector'])
            dye.inputs['Scale'].default_value=160
            palette=tree.nodes.new('ShaderNodeValToRGB')
            c=palette.color_ramp.elements
            c[0].position=.24
            c[0].color=(.069,.007,.015,1)
            c[1].position=.76
            c[1].color=(.101,.011,.022,1)
            tree.links.new(dye.outputs[0],palette.inputs[0])
            tree.links.new(palette.outputs[0],bs.inputs['Base Color'])
            bs.inputs['Specular IOR Level'].default_value=.24
            bump=tree.nodes.new('ShaderNodeBump')
            bump.inputs['Distance'].default_value=.00042
            bump.inputs['Strength'].default_value=.66
            tree.links.new(noise.outputs[0],bump.inputs['Height'])
            tree.links.new(bump.outputs[0],bs.inputs['Normal'])
            bs.inputs['Sheen Weight'].default_value=.042
    def patch(name,m,n,func,material,thick=0,wrap=False):
        vs=[func(i/m,j/n) for j in range(n+1) for i in range(m+1-wrap)]
        fs=[]
        for j in range(n):
            for i in range(m):
                a=j*(m+1-wrap)+i
                b=a+1 if not wrap or i<m-1 else a+1-m
                fs.append((a,b,b+m+1-wrap,a+m+1-wrap))
        o=mesh(name,vs,fs,material)
        if thick:
            mod=o.modifiers.new('Canvas thickness','SOLIDIFY')
            mod.thickness=thick
            mod.offset=0
            mod=o.modifiers.new('Rolled hem','BEVEL')
            mod.width=thick*.4
            mod.segments=2
    def row(func,r,material,count=54):
        curve('Cord',[func(i/count) for i in range(count+1)],r,material)
    def stitch(func,steps,thickness=.00037):
        # Three-point cotton dashes, one curve object per seam.
        thread=None
        for i in range(steps):
            pts=[func((i+u)/steps) for u in (.106,.5,.894)]
            if thread is None:
                thread=curve('Topstitch',pts,thickness,trim)
                thread.data.bevel_resolution=0
                spline=thread.data.splines[0]
            else:
                spline=thread.data.splines.new('POLY')
                spline.points.add(2)
                for v,co in zip(spline.points,pts):
                    v.co=(*co,1)
            spline.points[0].radius=spline.points[-1].radius=.28
    def crown(a,t,d=0):
        t=t+(1-t)*.156*sqrt(max(0,1-((a%(2*pi)-pi)/.49)**2))
        r=cos(1.57*t)**.84
        r*=1+.014*sin(21*a+8*t)*exp(-((t-.108)/.096)**2)+.012*sin(14*a+4*t)*sin(pi*t)**2-.013*exp(-20*(sin(a*3)**2))
        return (.086*sin(a)*(r+d),-.05-.115*cos(a)*(r+d),1.633+.022*cos(a)*r+.104*sin(1.57*t)+d*.085*t)
    patch('Six panels',144,24,lambda u,t:crown(u*2*pi,t),wine,.002,True)
    row(lambda u:crown(2*pi*u,0),.0014,wine,180)
    stitch(lambda u:crown(2*pi*u,.033,.0115),172)
    for i in range(6):
        a=i*pi/3
        row(lambda t:crown(a,t,.012),.00068,wine)
        for side in (-1,1):
            stitch(lambda t:crown(a+side*.031/(1-.72*t),t*.92,.012),42)
        for size,material in [(.003,wine),(.0017,dark)]:
            row(lambda u:crown(a+.52+size*13*cos(6.283*u),.47+size*8*sin(6.283*u),.012),.00085,material,22)
    patch('Covered button',20,8,lambda u,t:(.007*cos(6.283*u)*sin(pi*t),-.05+.007*sin(6.283*u)*sin(pi*t),1.737-.004*cos(pi*t)),wine,0,True)
    def visor(u,v):
        x=u*2-1
        a=x*1.03
        px,py,pz=crown(a,0)
        return (px*(1+.095*v),py-v*(.06*sqrt(max(0,1-x*x))+.01)+.002,pz-.012*v-.006*v*x*x+.002*sin(pi*v))
    patch('Visor',64,10,visor,wine,.0038)
    row(lambda u:visor(u,1),.00205,wine)
    for j in range(3):
        stitch(lambda u:np.array(visor(.012+.976*u,.925-j*.07))+[0,0,.0021],72)
    for i in (0,1):
        row(lambda u:visor(i*.993+.003,.7+.3*u),.0024,gold)
    def strap(u,t):
        a=pi+(.5-u)*1.13
        return (.086*sin(a),-.05-.116*cos(a),1.611+.016*t)
    patch('Adjuster',40,4,strap,wine,.003)
    for i in (.09,.91):
        stitch(lambda u:np.array(strap(u,i))+[0,.00162,0],30)
    curve('Buckle',[np.array(strap(u,t))+[0,.003,0] for u,t in [(.64,-.1),(.82,-.1),(.82,1.1),(.64,1.1),(.64,-.1)]],.00145,gold)
    # Native Blender Hair Curves. One guide per clump, never a tube of hair.
    import bpy
    # Nape lining follows the skull below the fibre layers. It blocks light
    # leaking through sparse areas and stops short of the ears.
    def lining(u,t):
        a=1.35+u*(2*pi-2.7)
        f=cos(a)
        z=1.64-t*(.099-.078*exp(-((f+.05)/.33)**2))
        d=.0004-max(0,1.58-z)*.42
        return (sin(a)*(.075+d),-.05-cos(a)*(.106+d),z)
    patch('Nape • roots',44,8,lining,mat('Root shadow',(.006,.004,.003),.84))
    rng=np.random.default_rng(591)
    paths=[]
    radii=[]
    t=np.linspace(0,1,13)[None,:]
    def lock(a,layer,count,temple=False):
        a=(a+pi)%(2*pi)-pi
        f=cos(a)
        direction=1 if sin(a)>0 else -1
        # The part sits off the centre line. The front is swept away from the brow.
        side=1 if sin(a)>-.18 else -1
        ear=exp(-((f-.065)/.22)**2)
        low=1.526+.049*f+.018*f*f+.078*ear+rand(-.01,.01)+.013*layer
        if f<-.25: low=max(low,1.502+rand(-.008,.007)+.013*layer)
        if f>.5: low=max(low,1.601+.008*layer+.017*exp(-((abs(sin(a))-.35)/.27)**2))
        if -.22<f<.2: low=max(low,1.608)
        if temple: low=rand(1.564,1.589)
        top=1.644+.021*f
        phase=rand(-1.6,1.6)
        drift=direction*rand(.12,.42) if f<.5 else side*rand(.1,.44)
        if f<-.8: drift*=.36
        if temple: drift=direction*rand(-.04,.04)
        def noise():return rng.normal(size=(count,1))
        # Individual paths converge partway and loosen near the tips.
        scatter=noise()
        length=noise()
        curl=noise()
        fly=rng.uniform(size=(count,1))<.06
        w=rand(.028,.072) if not temple else .03
        b=a+drift*(t-.75)+direction*(.152 if not temple else .04)*np.sin(6*t+phase)*t
        b=b+w*scatter*(1-.79*np.sin(t*pi*.8))+.017*curl*t**3
        b+=.006*np.sin(10*t+noise()*3)+fly*noise()*.058*np.sin(pi*t)
        if f<-.15:
            b=direction*np.maximum(direction*b,1.95)
        z=top+(low-top+length*.003)*t
        z+=rand(.001,.016)*t**5+noise()*.002*np.sin(6*t)
        d=-.008+.012*np.sin(pi*t)+.004*layer+.005*np.sin(8*t+phase)+.017*t**6
        d=d-np.maximum(0,1.58-z)*.33
        if f>.4: d=np.maximum(d,.003+.003*layer)
        if temple: d=.001+.002*np.sin(t*7)+t*-.005
        d=d+noise()*.001+fly*noise()*.005*np.sin(t*pi)+.0006*np.sin(t*10+noise()*3)
        d=np.minimum(d,.0005-(z-1.633-.022*np.cos(b))*.86)
        # Guide fibres behind the helix, leaving the concha visible.
        avoid=np.clip((1.614-z)/.02,0,1)
        if f<-.06:
            b=direction*np.maximum(direction*b,1.5+avoid*.52)
        else:
            b=direction*np.minimum(direction*b,1.61-avoid*.28)
        paths.append(np.stack([np.sin(b)*(.078+d),-.05-np.cos(b)*(.107+d),z],axis=-1))
        radii.append(rng.uniform(.000085,.000205,size=(count,1))*(1-fly*.52)*(1-t**4*.96))
    for layer,count in enumerate([56,42,30]):
        for i in range(60):
            lock(2*pi*(i+rand(-.4,.4))/60,layer,count)
    for sign in (-1,1):
        for i in range(6): lock(sign*rand(1.08,1.29),0,45,True)
        for i in range(6): lock(sign*rand(1.34,1.66),i%3,39)
    material=mat('Sable • natural fibre',(.011,.009,.009),.58)
    tree=material.node_tree
    tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value=.14
    data=bpy.data.hair_curves.new('Groom • sable')
    xyz=np.concatenate(paths)
    data.add_curves([xyz.shape[1]]*xyz.shape[0])
    data.attributes['position'].data.foreach_set('vector',xyz.astype(np.float32).ravel())
    attr=data.attributes.new('radius','FLOAT','POINT')
    attr.data.foreach_set('value',np.concatenate(radii).astype(np.float32).ravel())
    data.materials.append(material)
    bpy.context.collection.objects.link(bpy.data.objects.new('Groom • sable',data))
