"""Independent still pose in a copy of the active Blender scene."""
import bpy as b, sys, os
from mathutils import Vector as V, Matrix, Quaternion
from math import radians
from pathlib import Path
s=b.context.scene
s.frame_set(1)
rig=next(o for o in s.objects if o.type=='ARMATURE')
for o in s.objects:
 if o.animation_data:o.animation_data.action=None
 if o.type=='MESH' and o.data.shape_keys and o.data.shape_keys.animation_data:
  o.data.shape_keys.animation_data.action=None
bones=rig.pose.bones
def start(name):return bones[name+'.R'].bone.head_local
def basis(a,c):
 a=a.normalized();d=a.cross(c).normalized()
 return Matrix([a,d.cross(a),d]).transposed()
def setrot(name,m):
 bone=bones[name+'.R'];basis=bone.bone.matrix_local.to_3x3()
 bone.rotation_mode='QUATERNION'
 bone.rotation_quaternion=(basis.inverted()@m@basis).to_quaternion()
A,B,C=map(start,['upperarm01','lowerarm01','wrist'])
I=start('finger2-1');J=bones['finger2-3.R'].bone.tail_local
U=basis(J-I,start('finger5-1')-I)
H=basis(V((.18,-.087,1)),V((-.85,-.54,0)))@U.transposed()
def solve(depth):
 W=V((.002,depth,1.547))-H@(J-C)
 D=W-A;u=D.normalized()
 l=((B-A).length_squared-(C-B).length_squared+D.length_squared)/(2*D.length)
 down=V((.17,-.55,-1))
 E=A+u*l+(down-u*u.dot(down)).normalized()*((B-A).length_squared-l*l)**.5
 upper=basis(E-A,W-E)@basis(B-A,C-B).transposed()
 lower=basis(W-E,A-E)@basis(C-B,A-B).transposed()
 setrot('upperarm01',upper)
 setrot('lowerarm01',upper.transposed()@lower)
 # Spread pronation over the forearm instead of collapsing the wrist.
 rel=lower.transposed()@H
 q=rel.to_quaternion()
 axis=(C-B).normalized()
 along=axis*V((q.x,q.y,q.z)).dot(axis)
 twist=Quaternion((q.w,*along)).normalized()
 share=Quaternion().slerp(twist,.79).to_matrix()
 setrot('lowerarm02',share)
 setrot('wrist',share.transposed()@rel)
for i in range(2,6):
 for j in range(1,4):
  angle=[65+5*(i-3),78,52][j-1] if i>2 else 0
  setrot(f'finger{i}-{j}',Quaternion((start(f'finger{i}-3')-start(f'finger{i}-1')).cross(U.col[2]).normalized(),radians(-angle)).to_matrix())
for j in (1,2,3):setrot(f'finger1-{j}',Quaternion(U.col[0],radians([77,42,37][j-1])).to_matrix())
def measure():
    import numpy as np
    from mathutils.bvhtree import BVHTree
    b.context.view_layer.update()
    body=b.data.objects['Shift']
    geometry=body.evaluated_get(b.context.evaluated_depsgraph_get()).data
    verts=geometry.vertices
    xyz=np.empty((len(verts),3),np.float32)
    verts.foreach_get('co',xyz.ravel())
    x,y,z=xyz.T
    mask=(abs(x)<.03)&(z>1.49)&(z<1.582)&(y<-.131)
    arm=np.zeros(len(verts),bool)
    for i in np.flatnonzero(mask):
        arm[i]=any(body.vertex_groups[g.group].name.startswith('finger2') and g.weight>.1 for g in verts[i].groups)
    indices=np.empty(len(geometry.loops),dtype=np.int32)
    geometry.loops.foreach_get('vertex_index',indices)
    faces=indices.reshape(-1,4)
    def surface(selector):
        sub=faces[selector[faces].all(axis=1)]
        ids,new=np.unique(sub,return_inverse=True)
        return BVHTree.FromPolygons(xyz[ids].tolist(),new.reshape(-1,4).tolist())
    lips=surface(mask&~arm)
    finger=surface(arm)
    results=[]
    for z in np.arange(1.524,1.565,.0005):
        for x in np.arange(-.01,.012,.0005):
            p=lips.ray_cast((x,-.21,z),(0,1,0))[0]
            q=finger.ray_cast((x,-.12,z),(0,-1,0))[0]
            if p is not None and q is not None:results.append((p.y-q.y,x,z))
    closest=min(results)
    print('Finger clearance (mm) and contact (x,z):',closest[0]*1000,closest[1:],flush=True)
    return closest[0]

sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio
studio.setup(s,s.camera)
# Give the raised shoulder seam clearance during the arm lift.
for obj in s.objects:
    if obj.name.startswith("Collar • Stripe"):
        for vertex in obj.data.vertices:
            vertex.co.y-=.00135*max(0,min(1,-vertex.co.y*14))
studio.pose(s,-23,1,1.135)
b.data.objects['Focus • world'].location=s.camera.location
face=b.data.objects['Shift'].data.shape_keys.key_blocks
face['mouth-compression'].value=.17
face['eyebrows-right-down'].value=.25
face['eyebrows-left-inner-up'].value=.19
depth=-.178
# Signed clearance with the lower face, measured on the subdivided actor.
for _ in range(4):
    solve(depth)
    gap=measure()
    if abs(gap-.00032)<.00015:
        break
    depth+=gap-.00032
assert 0<gap<.00075, 'Check lip contact before saving'
s.frame_end=1
s.cycles.samples=int(os.getenv('SPP','12'))
s.render.resolution_x=int(os.getenv('WIDTH','470'))
s.render.resolution_y=int(s.render.resolution_x*1.35)
s.render.filepath='//review/reflection.png'
b.ops.wm.save_as_mainfile(filepath=os.getenv('BLEND',str(Path.cwd()/'reflection.blend')),compress=True)
from finish import renderer
renderer(s)(Path(os.getenv('OUT','review')).resolve()/'reflection.png')
