"""Rest-space FK and analytic two-link arm IK with a hand frame on each gusset."""
from pathlib import Path
from math import sin, cos, radians as deg
from mathutils import Vector as V, Quaternion as Q, Matrix
import bpy
import kit

A=(.46,4.797,.017)
def bring():
    src=Path(__file__).resolve().parents[1]/'hero.blend'
    group=kit.collection('Opening • cashier')
    with bpy.data.libraries.load(str(src),link=False) as (avail, take):
        take.objects=[n for n in avail.objects if not n.startswith(('Softbox','Camera'))]
    for o in take.objects:
        group.objects.link(o)
        for data in (o,getattr(o.data,'shape_keys',None)):
            if data and data.animation_data:
                data.animation_data.action=None
    rig=bpy.data.objects['Shift | Performer']
    for pb in rig.pose.bones:
        pb.matrix_basis=Matrix.Identity(4)
    return rig

def performance(rig, key):
    # Shelf on the employee side. The crimp of the bag faces the customer.
    kit.collection('Opening • shelf')
    kit.box('Hold for order 103',(.46,4.284,.707),(.535,.26,.025),
            kit.mat('Pass • ledge','#838482',.31,.78),.006)
    bag=bpy.data.objects['PROP_KraftBag_Hero']
    bag.rotation_euler.z=0
    rest=rig.data.bones
    def head(n):return rest[n].head_local
    prev={}
    # Frame, spine flexion, neck flexion, yaw, reach, lift, gaze roll
    beats=[
        (1,7,5,-11,0,0,0),(26,4,0,-8,.04,0,1),(41,5,4,-6,.12,0,0),
        (59,4,1,-6,.07,0,0),(70,3,-1,-5,.03,0,1),(83,3,-2,-4,.04,0,1.3),
        (91,5,4,-6,.05,0,1.2),(98,4,0,-5,.07,0,.8),(103,5,7,-4,.1,0,0),
        (110,11,16,-2,.21,0,-.8),(121,26,22,1,.47,0,-1),
        (130,36,19,1,.74,0,0),(137,39,19,0,.946,0,.3),
        (141,39,19,0,1,0,0),(146,38,19,0,1,.034,0),
        (154,35,18,0,1,.203,0),(162,30,17,0,1,.47,0),
        (171,18,15,-3,1,.819,-1),(183,6,6,-5,1,.98,0),
        (190,3,1,-4,1,1.014,.5),(198,4,-.78,-3,1,1,1),
        (207,3.8,-1,1,1,.99,1),(218,4,0,6,1,.986,1.8),
        (242,3,0,11,1,.995,2),(266,3,1,28,1,.968,1.2),
        (283,3.5,1,28,1,.96,.8),(302,4,1,27,1,.964,.6),
        (309,5,5,20,1,.954,.5),(321,5,12,12,1,.93,1.1),
        (330,6,14,10,1,.912,1.8),(340,5,13,9,1,.911,1.6),
        (345,4,8,2,1,.932,.2),(353,3,-1,-12,1,.94,-1.2),
        (360,3,0,-14,1,.94,-1.1)]
    for f,lean,nod,yaw,reach,lift,roll in beats:
        root=V(A)
        # Work from rest coordinates, with each joint's local roll removed.
        def pose(n,q):
            basis=rest[n].matrix_local.to_quaternion()
            local=basis.inverted() @ q @ basis
            if n in prev:local.make_compatible(prev[n])
            prev[n]=local
            pb=rig.pose.bones[n]
            pb.rotation_mode='QUATERNION'
            key(pb,'rotation_quaternion',f,local)
        rig.location=root
        q=Q()
        t=V()
        for n,factor in [('spine05',.41),('spine04',.22),('spine03',.19),('spine02',.12),('spine01',.06)]:
            p=head(n)
            r=Q((1,0,0),deg(lean*factor)) @ Q((0,0,1),deg(yaw*.13*factor))
            pose(n,r)
            t+=q@(p-r@p)
            q=q@r
        for n,factor in [('neck01',.17),('neck02',.13),('neck03',.15),('head',.55)]:
            pose(n,Q((0,0,1),deg(yaw*.87*factor)) @ Q((1,0,0),deg(nod*factor)) @ Q((0,1,0),deg(roll*factor)))
        # Hands come to rest first, then the bag follows the arc of both wrists.
        center=V((.46+.012*lift,4.305+.027*sin(lift*3.14)-.026*lift**3,.7195+.368*lift))
        key(bag,'location',f,center)
        for side,sign in [('.L',1),('.R',-1)]:
            upper='upperarm01'+side
            lower='lowerarm01'+side
            hand='wrist'+side
            a0,b0,c0=map(head,(upper,lower,hand))
            shoulder=q@a0+t
            # Reconstruct the local metacarpal basis (thumb on top, palm inward).
            index=head('finger2-1'+side)
            pinky=head('finger5-1'+side)
            yy=(c0-(index+pinky)*.5).normalized()
            xx=yy.cross(index-pinky).normalized()
            zz=xx.cross(yy)
            palm=Matrix([xx,yy,zz]).to_quaternion()
            grip=min(1,max(0,(reach-.70)/.3))
            palm=Q((1,0,0),deg((1-reach)*26-5+lift*9)) @ Q((0,0,1),deg(sign*(5-4*grip))) @ palm
            start=V((.46+sign*(.169+.018*sin(f*.085)),4.436+.029*sign,1.085+.026*sign+.026*cos(f*.09)))
            target=center+V((.107*sign,.083,.106+sign*.012))
            wrist=start.lerp(target,reach)-root
            delta=wrist-shoulder
            L=(b0-a0).length
            M=(c0-b0).length
            d=min(L+M-.0003,delta.length)
            axis=delta.normalized()
            pole=V((sign*.55,.54,-.74))
            elbowdir=(pole-axis*pole.dot(axis)).normalized()
            along=(L**2-M**2+d**2)/(2*d)
            elbow=shoulder+axis*along+elbowdir*max(0,L**2-along**2)**.5
            first=(b0-a0).rotation_difference(elbow-shoulder)
            second=(c0-b0).rotation_difference(shoulder+axis*d-elbow)
            pose(upper,q.inverted()@first)
            pose(lower,first.inverted()@second)
            pose(hand,second.inverted()@palm)
            for i in range(2,6):
                for j,amount in enumerate((.18,.57,.45),1):
                    theta=deg(-sign*(16+grip*(30+(i-2)*1.5))*amount)
                    adduct=deg(([0,0,11,4,-3,-9][i] if j==1 else 0)*(.55+.45*grip))
                    pose(f'finger{i}-{j}'+side,palm.inverted()@Q((1,0,0),adduct)@Q((0,0,1),theta)@palm)
            pose('finger1-1'+side,Q((0,1,-1),deg(-sign*(10-grip*5))))
    expression(key)

def expression(key):
    face=bpy.data.objects['Shift'].data.shape_keys.key_blocks
    focus=bpy.data.objects['Focus • world']
    for f,x,y,z in [(1,-.28,3.18,1.4),(37,.23,2.77,1.61),(75,.28,2.77,1.625),
              (96,.3,2.77,1.577),(101,.46,3.65,1.07),(117,.46,4.12,.77),
              (152,.46,4.15,.84),(168,.46,4.04,1.09),(179,.26,2.78,1.6),
              (195,.28,2.78,1.61),(201,.98,1.44,1.52),(217,1.14,1.47,1.56),
              (245,2.1,1.,1.4),(260,4.5,-1.37,1.6),(302,4.45,-1.37,1.6),
              (307,1.31,1.22,.11),(336,1.23,1.18,.13),(340,1.22,1.18,.13),
              (344,-.44,2.28,1.61),(360,-.71,2.33,1.62)]:
        key(focus,'location',f,(x,y,z))
    def form(n,values):
        for f,v in values:key(face[n],'value',f,v)
    for side,k in [('left',1),('right',.74)]:
        for blink in [46,104,181,306,343]:
            form('eye-'+side+'-closure',[(blink-3,0),(blink,1),(blink+1,1),(blink+5,0)])
        form('eyebrows-'+side+'-inner-up',[(1,.06),(69,.11),(84,.2*k),(101,0),(178,0),(191,.46*k),(207,.61*k),(303,.4),(335,.25*k),(352,.61*k)])
        form('eyebrows-'+side+'-down',[(1,.04),(126,.12),(171,.03),(211,0),(331,.24),(348,.04)])
        form('eye-'+side+'-opened-up',[(1,0),(183,0),(193,.33),(214,.29),(302,.25),(306,0),(329,0),(351,.31)])
    form('mouth-corner-puller',[(1,.05),(60,.11),(79,.23),(93,.18),(115,0)])
    form('mouth-open',[(1,0),(183,0),(194,.068),(208,.085),(306,.082),(332,.06),(351,.092)])
    form('mouth-compression',[(1,.05),(81,.01),(115,.14),(182,0),(329,.035),(348,0)])
