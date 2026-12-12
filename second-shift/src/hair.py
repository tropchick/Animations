"""Tailored six-panel cap and deterministic short layered groom, dimensions in metres."""
import numpy as np
from math import sin,cos,pi,sqrt,exp
from random import Random

def build(V,F,N,mesh,mat,curve):
    rand=Random(81).uniform
    wine=mat('Crown • oxblood cotton',(.142,.017,.024),.71)
    trim=mat('Waxed thread',(.206,.039,.037),.56)
    gold=mat('Antique brass',(.46,.22,.059),.37)
    dark=mat('Eyelet',(.016,.004,.003),.64)
    if gold.use_nodes:
        gold.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.68
    if wine.use_nodes:
        tree=wine.node_tree
        bs=tree.nodes.get('Principled BSDF')
        if bs:
            noise=tree.nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value=235
            bump=tree.nodes.new('ShaderNodeBump')
            bump.inputs['Distance'].default_value=.00017
            bump.inputs['Strength'].default_value=.33
            tree.links.new(noise.outputs[0],bump.inputs['Height'])
            tree.links.new(bump.outputs[0],bs.inputs['Normal'])
            bs.inputs['Sheen Weight'].default_value=.11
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
    def crown(a,t,d=0):
        t=t+(1-t)*.156*sqrt(max(0,1-((a%(2*pi)-pi)/.49)**2))
        r=cos(1.57*t)**.84
        r*=1+.011*sin(14*a+4*t)*sin(pi*t)**2-.013*exp(-20*(sin(a*3)**2))
        return (.086*sin(a)*(r+d),-.05-.115*cos(a)*(r+d),1.633+.022*cos(a)*r+.104*sin(1.57*t)+d*.085*t)
    patch('Six panels',144,24,lambda u,t:crown(u*2*pi,t),wine,.002,True)
    row(lambda u:crown(2*pi*u,0),.0014,wine,180)
    for i in range(6):
        a=i*pi/3
        row(lambda t:crown(a,t,.012),.00068,wine)
        for side in (-1,1):
            row(lambda t:crown(a+side*.022,t*.93,.014),.00019,trim)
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
        row(lambda u:np.array(visor(u,.925-j*.052))+[0,0,.00197],.00024,trim)
    for i in (0,1):
        row(lambda u:visor(i*.993+.003,.7+.3*u),.0024,gold)
    def strap(u,t):
        a=pi+(.5-u)*1.13
        return (.086*sin(a),-.05-.116*cos(a),1.611+.016*t)
    patch('Adjuster',40,4,strap,wine,.003)
    for i in (.09,.91):
        row(lambda u:np.array(strap(u,i))+[0,.0015,0],.00024,trim)
    curve('Buckle',[np.array(strap(u,t))+[0,.003,0] for u,t in [(.64,-.1),(.82,-.1),(.82,1.1),(.64,1.1),(.64,-.1)]],.00145,gold)
    # Crescent locks, tapered along their growth path, with individual raised fibres
    shades=[mat('Sable %d'%i,(c,c*.78,c*.72),.51+i*.019) for i,c in enumerate([.009,.013,.017,.021])]
    groups=[([],[]) for _ in shades]
    def sweep(g,path,widths,normal,rings):
        vs,fs=groups[g]
        off=len(vs)
        angles=np.arange(rings)*2*pi/rings
        across=np.cross(normal,[0,0,1])
        ring=normal[:,None,:]*np.cos(angles)[None,:,None]*.56+across[:,None,:]*np.sin(angles)[None,:,None]
        vs.extend((path[:,None,:]+ring*widths[:,None,None]).reshape(-1,3).tolist())
        idx=off+np.arange(len(path)*rings).reshape(-1,rings)
        a=idx[:-1].ravel()
        b=np.roll(idx[:-1],-1,axis=1).ravel()
        fs.extend(np.column_stack((a,b,b+rings,a+rings)).tolist())
    fine=Random(892).uniform
    for layer in range(3):
        for i in range(54):
            a=2*pi*(i+rand(-.4,.4))/54
            f=cos(a)
            ear=exp(-((f-.06)/.21)**2)
            low=1.543+.064*f+.012*f*f+.068*ear+rand(-.01,.01)+.008*layer
            if f<-.65: low+=.02
            if f<-.25: low=max(low,1.518+fine(-.005,.004))
            if f>.5: low=max(low,1.612+.010*layer+.016*exp(-((abs(sin(a))-.36)/.235)**2))
            if -.16<f<.2: low=max(low,1.608)
            top=1.644+.021*f
            phase=rand(-2,2)
            drift=rand(-.19,.18)+.115*sin(a)+.08*f
            P=[];W=[];R=[]
            width=rand(.006,.011)
            for t in np.linspace(0,1,17):
                b=a+drift*t+.125*sin(t*7+phase)*t
                z=top+(low-top)*t
                d=-.009+.010*sin(pi*t)+.004*layer+.005*sin(9*t+phase)+.012*t**7
                d-=max(0,1.58-z)*.275
                if f>.4: d=max(d,.004+.003*layer)
                d=min(d,.001-max(0,z-1.633-.022*cos(b))*.7+max(0,1.633+.022*cos(b)-z)*.7)
                P.append([sin(b)*(.078+d),-.05-cos(b)*(.107+d),z])
                R.append([sin(b),-cos(b),0])
                W.append(width*(.01+sin(pi*t)**.69))
            P=np.array(P); W=np.array(W); R=np.array(R)
            sweep(int(rand(0,3)),P,W,R,8)
            for k in range(7):
                u=rand(-1,1)
                Q=P+W[:,None]*(R*sqrt(1-u*u)*.55+np.cross(R,[0,0,1])*u)
                Q+=R*np.linspace(0,1,17)[:,None]**3*rand(-.002,.007)
                sweep(int(rand(1,4)),Q,W*rand(.016,.043),R,3)
            if layer>0:
                # Fine single flyaway fibres branch off and rejoin the dark masses.
                for k in range(3):
                    t=np.linspace(0,1,17)
                    q=fine(-1.4,1.4)+np.sin(t*5)*.4
                    h=np.sin(pi*t)*fine(.002,.006)
                    Q=P+R*((W*.53+h)*np.cos(q))[:,None]+np.cross(R,[0,0,1])*((W+h)*np.sin(q))[:,None]
                    Q[:,2]-=t**5*fine(-.002,.007)
                    sweep(3,Q,((1-t)**.38)*fine(.00009,.00017)+.000008,R,3)
    for i,(vs,fs) in enumerate(groups):
        mesh('Groom • %d'%i,vs,fs,shades[i],0)
