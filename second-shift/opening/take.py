"""15 s at 24 fps. Build on a pristine copy of the packed environment."""
from pathlib import Path
import bpy as b, sys, os, math
from mathutils import Vector, Quaternion, Matrix
from math import radians as rad, sin, cos, pi
here = Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'src'),str(here.parent/'restaurant')]
s=b.context.scene
O=s.objects
s.frame_start=1
s.frame_end=360
s.render.fps=24
s.timeline_markers.clear()
# Stretch the two set presets, but hold their values right up to the sound cut.
for action in b.data.actions:
    for c in action.fcurves:
        for p in c.keyframe_points:
            p.co.x = 1 if p.co.x==1 else 163
            p.interpolation='CONSTANT'
        c.update()
s.frame_set(1)
s.render.resolution_x=1080
s.render.resolution_y=1920
s.render.resolution_percentage=25
s.cycles.samples=6
s.cycles.use_denoising=False
s.cycles.max_bounces=3
s.cycles.diffuse_bounces=1
s.cycles.glossy_bounces=2
s.cycles.sample_clamp_indirect=3.0
s.render.use_persistent_data=True
s.view_settings.exposure=-.28
s.cycles.debug_bvh_type='DYNAMIC_BVH'
s.render.use_simplify=True
s.render.simplify_subdivision_render=1
s.render.filepath='//frames/'

def key(obj, attr, frame, value):
    setattr(obj,attr,value)
    obj.keyframe_insert(attr,frame=frame)

def linear(obj):
    for fc in obj.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation='LINEAR'

def camera(name,stops,aperture=4.5):
    data=b.data.cameras.new(name)
    cam=b.data.objects.new(name,data)
    s.collection.objects.link(cam)
    data.clip_start=.018
    data.dof.use_dof=True
    data.dof.aperture_fstop=aperture
    data.dof.aperture_blades=8
    for f,eye,aim,lens,focus in stops:
        d=Vector(aim)-Vector(eye)
        key(cam,'location',f,eye)
        key(cam,'rotation_euler',f,d.to_track_quat('-Z','Y').to_euler())
        key(data,'lens',f,lens)
        key(data.dof,'focus_distance',f,focus if focus else d.length)
    s.timeline_markers.new(name,frame=stops[0][0]).camera=cam
    if len(stops)==2:
        linear(cam)
        linear(data)
    return cam

def empty_hall():
    # The shopper's side of the counter as seen by the cashier.
    camera('05 · Where did they go',[
        (217,(.452,4.331,1.58),(1.57,-1.7,1.18),24,3.8),
        (241,(.49,4.29,1.631),(2.24,-1.7,1.31),24,5.6),
        (266,(.535,4.28,1.647),(4.36,-1.75,1.43),25,6.6),
        (276,(.545,4.275,1.642),(4.48,-1.76,1.40),25,6.6)],5.6)

def readout():
    from finish import renderer
    if os.getenv('CLOSE'):
        for group in b.data.collections:
            if group.name.startswith(('Street ', 'Greenery', 'Menus • kiosk','Opening • waiting','03 · Glass')):
                group.hide_render=True
    out=Path(os.environ['OUT'])
    out.mkdir(exist_ok=True,parents=True)
    s.render.resolution_percentage=100
    w=int(os.getenv('W','216'))
    s.render.resolution_x=w
    s.render.resolution_y=w*16//9
    s.cycles.samples=int(os.getenv('SPP','3'))
    render=renderer(s)
    for arg in sys.argv[sys.argv.index('--')+1:]:
        span=list(map(int,arg.split('-')))
        for frame in range(span[0],span[-1]+1,int(os.getenv('STEP','1'))):
            s.frame_set(frame)
            print('SHOT',frame,s.camera.name,flush=True)
            render(out/f'{frame:03d}.png')

empty_hall()
from cup import tumble
tumble(camera,key,linear)
import actor, guests, kit
# The POV and cup inserts do not require the actor or his portrait lights.
if os.getenv('INSERTS'):
    O['PROP_KraftBag_Hero'].location=(.46,4.217,1.08)
else:
    rig=actor.bring()
    if not os.environ.get('SOLO'):
        guests.add_guests()
    actor.performance(rig,key)
    kit.collection('Opening • under brim')
    for name,pos,tint,watts,night,w,h in [
        ('Pass amber',(-.12,3.98,1.90),'#ffbd88',7.4,.63,.41,.42),
        ('Door blue',(1.25,4.14,1.65),'#93d8ff',2.8,6.1,.56,.81),
        ('Backlight',(1.11,5.1,1.93),'#ffbd74',11,2.4,.28,.53),
        ('Catchlight',(.34,3.88,1.4),'#d0ecff',1.45,.67,.51,.12),
        ('Sleeve',(.93,4.45,1.14),'#ffd0a1',1.8,.47,.35,.15)]:
        o=kit.area(name,pos,(.46,4.67,1.55 if name!='Sleeve' else .89),watts,tint,w,h)
        o.visible_glossy=(name=='Catchlight')
        for f,value in [(1,watts),(162,watts),(163,night)]:
            key(o.data,'energy',f,value)
    # Keep the kitchen running but remove warm bounce on the performer at the cut.
    for o in O:
        if o.type=='LIGHT' and o.name.startswith(('Register','Kitchen fill','Window practical')):
            for f, col in [(1,tuple(o.data.color)),(162,tuple(o.data.color)),(163,(.28,.59,1.))]:
                key(o.data,'color',f,col)
s.camera=camera('01 · Lunch',[
    (1,(1.26,-5.736,1.43),(-.84,3.81,1.495),32,8.5),
    (60,(1.036,-3.78,1.548),(-.635,3.95,1.459),34,7.23)],6)
camera('02 · Number 103',[
    (61,(.935,3.11,1.582),(.448,4.62,1.466),66,1.58),
    (90,(.85,3.133,1.60),(.443,4.59,1.491),68,1.526),
    (106,(.807,3.134,1.60),(.445,4.56,1.47),68,1.465),
    (126,(.775,3.147,1.492),(.449,4.41,1.307),66,1.22)],3.8)
camera('03 · Paper',[
    (127,(1.19,4.212,.847),(.456,4.333,.894),54,.694),
    (143,(1.142,4.207,.85),(.448,4.329,.865),54,.67),
    (155,(1.126,4.213,.89),(.45,4.326,.952),54,.658),
    (162,(1.11,4.222,.971),(.45,4.33,1.051),53,.65)],5.4)
camera('04 · Missing',[
    (163,(.108,3.26,1.399),(.458,4.46,1.229),53,1.14),
    (172,(.113,3.244,1.423),(.458,4.50,1.331),54,1.195),
    (189,(.155,3.203,1.48),(.46,4.56,1.426),58,1.469),
    (216,(.191,3.268,1.501),(.449,4.57,1.459),62,1.398)],3.5)
camera('08 · Still running',[
    (325,(1.084,3.802,1.541),(.459,4.606,1.566),78,.96),
    (342,(1.066,3.837,1.552),(.459,4.61,1.56),78,.948),
    (354,(1.023,3.843,1.57),(.446,4.614,1.584),78,.965),
    (360,(1.006,3.843,1.583),(.447,4.614,1.59),78,.968)],4.4)
s.frame_set(1)
if os.getenv('SAVE'):
    assert not any(os.getenv(v) for v in ['SOLO','INSERTS','CLOSE'])
    se=s.sequence_editor_create()
    track=se.sequences.new_sound('Opening • effects', str(here/'sound.wav'),channel=1,frame_start=1)
    s.render.use_sequencer=False
    s.sync_mode='AUDIO_SYNC'
    for area in b.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='MATERIAL'
    b.ops.file.pack_all()
    b.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'],compress=True)
if '--' in sys.argv:
    readout()
