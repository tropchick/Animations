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
import portrait
if not os.getenv('CAST'):portrait.sculpt()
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
if not os.getenv('CAST'):portrait.skin_material(body)
body.shape_key_add(name='Basis')
keys={}
for f in (D/'targets/expression/units/caucasian').glob('*.target'):
 data=np.loadtxt(f)
 if not data.size:continue
 k=keys[f.stem]=body.shape_key_add(name=f.stem,from_mix=False)
 for i,x,y,z in data:
  if i<N:k.data[int(i)].co+=Vector((x,-z,y))*.1
if not os.getenv('CAST'):portrait.expression_adjustments(keys)
for side in ('left','right'):
 k=keys['eye-'+side+'-closure']
 for frame,v in [(1,0),(10,0),(12,1),(13,1),(16,0),(48,0)]:
  k.value=v;k.keyframe_insert('value',frame=frame)
start=set(s.objects)
if os.getenv('CAST'):
 import legacy_eyes
 legacy_eyes.build(mesh,mat,curve)
else:
 target=portrait.eyes(body,mesh,mat)
 import oral
 oral.build(body,mesh,mat,curve)
if os.getenv('ALL'):
 import hair,clothes,rig
 hair.build(V,F,N,mesh,mat,curve)
 head=list(set(s.objects)-start-{target});start=set(s.objects)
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
light((-.56,-.74,2.03),(1,.78,.62),10,.47)
light((.61,-.51,1.65),(.49,.74,1),2,.46)
light((.31,.45,1.98),(1,.52,.24),16,.41)
light((-.54,.32,1.4),(.28,.65,1),5,.48)
light((0,-2,.7),(1,.85,.77),12,2)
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
if os.getenv('ALL'):
 b.ops.wm.save_as_mainfile(filepath=os.getenv('BLEND',str(P.parent/'hero.blend')),compress=True)
if os.getenv('PREVIEW'):
 s.render.filepath=os.environ['PREVIEW']
 b.ops.render.render(write_still=True)
