"""Independent still pose in a copy of the active Blender scene."""
import bpy as b
from mathutils import Vector as V, Matrix, Quaternion
from math import radians
from pathlib import Path
s=b.context.scene
s.frame_set(1)
rig=next(o for o in s.objects if o.type=='ARMATURE')
for o in s.objects:
 if o.animation_data:o.animation_data_clear()
 if o.type=='MESH' and o.data.shape_keys:o.data.shape_keys.animation_data_clear()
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
H=basis(V((.09,.025,1)),V((-.99,-.12,0)))@U.transposed()
W=V((.004,-.18,1.551))-H@(J-C)
D=W-A;u=D.normalized()
l=((B-A).length_squared-(C-B).length_squared+D.length_squared)/(2*D.length)
down=V((-.3,-.25,-1))
E=A+u*l+(down-u*u.dot(down)).normalized()*((B-A).length_squared-l*l)**.5
upper=basis(E-A,W-E)@basis(B-A,C-B).transposed()
lower=basis(W-E,A-E)@basis(C-B,A-B).transposed()
setrot('upperarm01',upper)
setrot('lowerarm01',upper.transposed()@lower)
setrot('wrist',lower.transposed()@H)
for i in range(2,6):
 for j in range(1,4):
  angle=[63,80,54][j-1] if i>2 else 0
  setrot(f'finger{i}-{j}',Quaternion((start(f'finger{i}-3')-start(f'finger{i}-1')).cross(U.col[2]).normalized(),radians(-angle)).to_matrix())
for j in (1,2,3):setrot(f'finger1-{j}',Quaternion(U.col[0],radians([77,42,38][j-1])).to_matrix())
for obj in s.objects:
 if obj.name.startswith('Neck tape'):
  for v in obj.data.vertices:
   if v.co.z<1.38:v.co.y-=.012
s.frame_end=1
cam=s.camera;cam.location=(.22,-1.23,1.52);cam.rotation_euler=(V((0,-.099,1.52))-cam.location).to_track_quat('-Z','Y').to_euler()
s.cycles.samples=8
s.render.resolution_x=416;s.render.resolution_y=492
s.render.filepath='//review/reflection.png'
b.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'reflection.blend'),compress=True)
b.ops.render.render(write_still=True)
