import bpy as b, sys, os, math, random
from mathutils import Vector
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
from base import *
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
def link(o):
 s.collection.objects.link(o);return o
def mat(name,linearRGB,rough=.5):
 m=b.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*linearRGB,1)
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs[0].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=rough
 return m
def mesh(name,verts,faces,material,sub=1):
 d=b.data.meshes.new(name);d.from_pydata(verts,[],faces);d.update()
 o=link(b.data.objects.new(name,d));d.materials.append(material)
 for f in d.polygons:f.use_smooth=True
 if sub:
  m=o.modifiers.new('Silk','SUBSURF');m.levels=m.render_levels=sub
 return o
def curve(name,points,radius,material):
 d=b.data.curves.new(name,'CURVE');d.dimensions='3D';d.bevel_depth=radius;d.bevel_resolution=1
 a=d.splines.new('POLY');a.points.add(len(points)-1)
 for p,v in zip(a.points,points):p.co=(*v,1)
 d.materials.append(material);return link(b.data.objects.new(name,d))
skin=mat('Sienna',(.48,.236,.153),.52)
body=mesh('Shift',V[:N].tolist(),F,skin,2)
d=body.data
a=d.color_attributes.new(name='Flush',type='FLOAT_COLOR',domain='POINT')
for i,(x,y,z) in enumerate(V[:N]):
 x=abs(x)
 def spot(u,v,r,h):return math.exp(-((x-u)/r)**2-((z-v)/h)**2) if y<-.10 else 0
 lip=spot(0,1.535,.023,.009)
 eye=spot(.032,1.602,.024,.012)
 cheek=spot(.044,1.579,.022,.018)+spot(0,1.564,.014,.013)
 a.data[i].color=(.425-.11*lip-.26*eye+.045*cheek,.202-.143*lip-.165*eye-.034*cheek,.14-.067*lip-.09*eye,1)
t=skin.node_tree;p=t.nodes.get('Principled BSDF')
c=t.nodes.new('ShaderNodeVertexColor');c.layer_name='Flush';t.links.new(c.outputs[0],p.inputs[0])
p.inputs['Subsurface Weight'].default_value=.012;p.inputs['Subsurface Scale'].default_value=.006
def grain(m,scale,strength):
 t=m.node_tree;n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale
 t.links.new(t.nodes.new('ShaderNodeTexCoord').outputs['Object'],n.inputs[0])
 h=t.nodes.new('ShaderNodeBump');h.inputs['Strength'].default_value=strength;h.inputs['Distance'].default_value=.00016
 t.links.new(n.outputs[0],h.inputs['Height']);t.links.new(h.outputs[0],t.nodes.get('Principled BSDF').inputs['Normal'])
grain(skin,1200,.22)
body.shape_key_add(name='Basis')
keys={}
for f in (D/'targets/expression/units/caucasian').glob('*.target'):
 data=np.loadtxt(f)
 if not data.size:continue
 k=keys[f.stem]=body.shape_key_add(name=f.stem,from_mix=False)
 for i,x,y,z in data:
  if i<N:k.data[int(i)].co+=Vector((x,-z,y))*.1
for side in ('left','right'):
 k=keys['eye-'+side+'-closure']
 for frame,v in [(1,0),(10,0),(12,1),(13,1),(16,0),(48,0)]:
  k.value=v;k.keyframe_insert('value',frame=frame)
start=set(s.objects)
brown=mat('Espresso',(.018,.009,.007),.51)
random.seed(8)
for sign in [-1,1]:
 for j in range(120):
  u=random.random();v=random.random()
  pts=[]
  for w in np.linspace(u,u+.14,6):
   x=.013+.043*w
   z=1.612+.006*math.sin(3.1*w)-.002*w+(.0045*v-.002)*(1-w*.5)+.0015*(w-u)/.14
   near=V[:N];dist=(near[:,0]-sign*x)**2+(near[:,2]-z)**2
   y=np.min(near[:,1]+dist*70)
   pts.append((sign*x,y-.00155,z))
  curve('Brow',pts,.00032,brown)
 # parameterised cornea with radial iris fibres
 verts=[];faces=[];cols=[]
 for j in range(81):
  th=j*.012 if j<40 else .48+(j-40)*(math.pi-.48)/40
  for i in range(96):
   q=i*math.pi/48;r=.01585*math.sin(th)
   verts.append((r*math.cos(q)*.94,-.01585*math.cos(th),r*math.sin(q)*.91))
   col=(.32,.29,.26)
   if th<.455:
    f=(.68+.26*math.sin(i*12.23)+random.random()*.23)*(.65-.35*math.sin(q))
    col=(.095*f,.037*f,.011*f) if .185<th<.405 else (.002,.001,.001)
   cols.append((*col,1))
   if j:
    l=j*96+i;h=j*96+(i+1)%96;faces.append((l-96,l,h,h-96))
 m=mat('Tea',(.2,.1,.04),.19)
 o=mesh('Gaze',verts,faces,m,0);o.location=(sign*.030,-.12624,1.60115)
 a=o.data.color_attributes.new(name='Iris',type='FLOAT_COLOR',domain='POINT')
 for point,col in zip(a.data,cols):point.color=col
 t=m.node_tree;c=t.nodes.new('ShaderNodeVertexColor');c.layer_name='Iris';t.links.new(c.outputs[0],t.nodes.get('Principled BSDF').inputs[0])
 for frame,v in [(1,0),(7,0),(9,.22),(20,0),(30,0),(33,-.18),(46,0)]:
  o.rotation_euler.x=.145;o.rotation_euler.z=v;o.keyframe_insert('rotation_euler',frame=frame)
if os.getenv('ALL'):
 import hair,clothes,rig
 hair.build(V,F,N,mesh,mat,curve)
 head=list(set(s.objects)-start);start=set(s.objects)
 clothes.build(V,F,N,mesh,mat,curve)
 cloth=list(set(s.objects)-start)
 arm=rig.build(body,cloth,head)
 rig.relaxed(arm)
s.world=b.data.worlds.new('Petrol');s.world.color=(.012,.028,.041)
s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=False;s.cycles.max_bounces=3
s.render.resolution_percentage=100;s.render.fps=24;s.frame_end=48
s.view_settings.look='AgX - Medium High Contrast'
def light(loc,color,power,size):
 d=b.data.lights.new('Softbox','AREA');d.energy=power;d.color=color;d.shape='DISK';d.size=size
 o=link(b.data.objects.new('Softbox',d));o.location=loc;o.rotation_euler=(Vector((0,-.08,1.52))-o.location).to_track_quat('-Z','Y').to_euler()
light((-.56,-.74,2.03),(1,.78,.62),14,.56)
light((.61,-.51,1.65),(.49,.74,1),3,.47)
light((.31,.45,1.98),(1,.52,.24),23,.41)
light((-.54,.32,1.4),(.28,.65,1),8,.48)
light((0,-2,.7),(1,.85,.77),18,2)
cam=s.camera=link(b.data.objects.new('Camera',b.data.cameras.new('Lens')))
cam.data.lens=80;cam.data.clip_start=.01
def shot(angle=0,z=1.588,r=.74,y=-.078,x=0):
 a=math.radians(angle);cam.location=(x+r*math.sin(a),y-r*math.cos(a),z);cam.rotation_euler=(Vector((x,y,z))-cam.location).to_track_quat('-Z','Y').to_euler()
shot();s.frame_set(1)
s.render.resolution_x=400;s.render.resolution_y=460
if os.getenv('CAST'):
 import cast
 cast.build(int(os.environ['CAST']),s,body,mesh,mat,curve,shot)
 sys.exit(0)
if os.getenv('ALL'):b.ops.wm.save_as_mainfile(filepath=str(P.parent/'hero.blend'),compress=True)
s.render.filepath='/tmp/face.png';b.ops.render.render(write_still=True)
