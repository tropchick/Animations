import bpy as b, math,sys,os
from pathlib import Path
from mathutils import Vector
s=b.context.scene;cam=s.camera
s.render.use_persistent_data=True
s.cycles.samples=int(os.getenv('SPP','8'))
out=Path(os.getenv('OUT','review'));out.mkdir(exist_ok=True,parents=True)
def shot(name,angle=0,z=1.575,r=.84,y=-.078,x=0,frame=1,w=400,h=480):
 s.frame_set(frame)
 a=math.radians(angle);cam.location=(x+r*math.sin(a),y-r*math.cos(a),z);cam.rotation_euler=(Vector((x,y,z))-cam.location).to_track_quat('-Z','Y').to_euler()
 s.render.resolution_x=w;s.render.resolution_y=h
 s.render.filepath=str((out/(name+'.png')).resolve());b.ops.render.render(write_still=True)
def mood(brow,lip,v):
 keys=b.data.objects['Shift'].data.shape_keys.key_blocks
 for k in keys:
  if k.name.startswith(('eyebrows','mouth')):k.value=0
 for side in ['left','right']:keys['eyebrows-'+side+'-'+brow].value=v
 keys['mouth-'+lip].value=v
for mode in sys.argv[sys.argv.index('--')+1:]:
 if mode=='motion':
  for i in range(48):shot('%03d'%i,16,1.53,1.08,frame=i+1,w=288,h=352)
 if mode=='spin':
  for i in range(72):shot('%03d'%i,i*5,.886,4.27,0,w=240,h=432)
 if mode=='check':
  shot('blink',0,frame=12);shot('turn',0,frame=20)
 if mode=='body':
  shot('full',0,.886,4.27,0,w=384,h=720);shot('back',180,.886,4.27,0,w=384,h=720)
  for sign in (-1,1):shot('hand'+str(sign),sign*59,.786,.61,-.117,.267*sign)
 if mode=='head':
  shot('front');shot('profile',90,r=1.04,y=-.066);shot('three',37,r=.97);shot('detail',-9,1.586,.53,-.115,w=540,h=540)
 if mode=='moods':
  for n,brow,lip,v in [('smile','up','corner-puller',.68),('alarm','inner-up','open',.46),('frown','down','compression',.77)]:
   mood(brow,lip,v);shot(n,12)
 if mode=='night':
  s.world.color=(.002,.008,.014)
  for light,color,power in zip(sorted(b.data.lights,key=lambda l:l.name),[(.95,.58,.32),(.19,.62,1),(1,.42,.12),(.08,.51,.73),(.25,.5,.75)],[5,1.9,22,4,1.2]):
   light.color=color;light.energy=power
  b.data.lights['Softbox'].size=.32
  s.view_settings.exposure=-.52
  shot('night',-32,1.54,1.05,-.094,w=512,h=696)
