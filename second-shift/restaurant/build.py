"""Rebuild the restaurant from an empty scene with no network access."""
import sys,os,importlib,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from kit import *
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='Second Shift · Restaurant'
s.frame_start=1;s.frame_end=2;s.render.fps=24
s.timeline_markers.new('DAY • shift',frame=1)
s.timeline_markers.new('NIGHT • after',frame=2)
s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=False
s.cycles.max_bounces=5;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=3
s.cycles.transparent_max_bounces=8;s.cycles.sample_clamp_indirect=7
s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=33
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Winter sky')
s.world.use_nodes=True
bg=s.world.node_tree.nodes['Background']
night(bg.inputs[0],(.55,.74,1,1),(.025,.072,.16,1))
night(bg.inputs[1],1.82,.24)
collection('00 · Daylight')
d=bpy.data.lights.new('Sun','SUN')
d.angle=.105;d.color=(1,.76,.53)
switch(d,'energy',5.1,.0)
sun=link(bpy.data.objects.new('Sun',d))
sun.rotation_euler=Vector((-1,.43,-.65)).to_track_quat('-Z','Y').to_euler()
for index,name in enumerate(('room','counter','dining','food','greenery','street','menus')):
    collection('%02d · %s'%(index+6,name.title()))
    t=time.time()
    importlib.import_module(name).build()
    print(name,len(s.objects),round(time.time()-t,1),flush=True)
collection('15 · Camera rack')
import shots
shots.cameras()
s.camera=s.objects['Hall']
s.frame_set(1)
s.render.filepath='//proof/'
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.getenv('BLEND',str(ROOT/'restaurant.blend')),compress=True)
