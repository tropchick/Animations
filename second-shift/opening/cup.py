"""A takeaway cup pivots over the lip and drops. 24 fps, metres."""
from math import sin, cos, radians
from mathutils import Vector, Euler
import bpy

def tumble(camera,key,linear):
    o=bpy.context.scene.objects['PROP_Cup_CounterEdge']
    # Coordinates are at the centre of mass. Parent origin is at the base.
    for f in range(276,326):
        a=yaw=roll=0
        x,y,z=.86,3.37,1.09
        if f<=292:
            u=max(0,(f-281)/11)
            y-=.106*u**1.48
            a=.435*max(0,(f-288)/4)**1.85
            z=1.02+.032*sin(a)+.07*cos(a)
        else:
            t=(f-292)/24
            x+=.083*t
            y=3.264-.486*t
            a=.435+2.25*t
            yaw=-.48*t
            z=1.097-.06*t-4.905*t*t
            if f>=303:
                u=f-303
                v=min(1,u/6)
                a=1.464+.264*sin(v*3.14159)
                yaw=-.22-.39*(1-(1-min(u/21,1))**2)
                roll=-.28*u**.583
                y=3.041-.152*(1-(1-min(u/21,1))**2)
                x=.898+.147*(1-(1-min(u/21,1))**2)
                h=max(.032*sin(a)+.07*cos(a),.048*sin(a)-.066*cos(a))
                z=h+.001+max(0,4.905/1152*u*(6-u))
                if 309 < f < 312:z+=4.905/1152*(u-6)*(9-u)
        rot=(Euler((a,0,yaw)).to_matrix() @ Euler((0,0,roll)).to_matrix()).to_euler('XYZ')
        o.rotation_mode='XYZ'
        key(o,'location',f,Vector((x,y,z))-rot.to_matrix()@Vector((0,0,.07)))
        key(o,'rotation_euler',f,rot)
    linear(o)
    camera('06 · Lip',[
        (277,(.598,2.724,1.155),(.842,3.37,1.112),67,.69),
        (289,(.59,2.700,1.133),(.86,3.32,1.11),67,.66),
        (297,(.58,2.652,1.05),(.868,3.19,.939),61,.58)],5)
    camera('07 · Tile',[
        (298,(1.49,2.737,.124),(.89,3.035,.199),41,.67),
        (303,(1.497,2.70,.117),(.923,3.01,.108),42,.64),
        (311,(1.539,2.591,.108),(.983,2.938,.099),43,.61),
        (324,(1.60,2.542,.112),(1.04,2.886,.112),45,.62)],6)
