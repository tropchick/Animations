"""Portable night portrait stage. All distances in metres. Not an episode set."""
import math
import random
from mathutils import Vector
import bpy as b

def setup(s,cam):
    s.world.color=(.003,.009,.021)
    s.view_settings.exposure=-.25
    # A strip under the visor, skylight from the wet street, two edge lights
    # and soft bounce from the counter.
    settings=[
        ((-.68,-.60,1.825),(1,.657,.411),6.4,.46,.255),
        ((.8,-.25,1.84),(.185,.61,1),2.65,.43,.69),
        ((.35,.27,1.825),(.23,.72,1),13,.32,.49),
        ((-.47,.17,1.895),(1,.436,.154),16,.10,.46),
        ((.08,-1.23,1.325),(.74,.82,1),1.87,.585,.19)]
    for obj,(xyz,tint,power,w,h) in zip(sorted([o for o in s.objects if o.type=='LIGHT'],key=lambda x:x.name),settings):
        obj.location=xyz
        obj.rotation_euler=(Vector((0,-.08,1.56))-obj.location).to_track_quat('-Z','Y').to_euler()
        light=obj.data
        light.color=tint;light.energy=power
        light.shape='RECTANGLE';light.size=w;light.size_y=h
    cam.data.dof.use_dof=True
    cam.data.dof.aperture_fstop=3.8
    cam.data.dof.aperture_blades=8
    # Stage practicals are real pieces of geometry in camera space. They do
    # not participate in GI sampling, which keeps the performance test clean.
    rng=random.Random(492)
    stage=b.data.collections.new('Stage | Practical lights')
    s.collection.children.link(stage)
    def panel(x,y,d,w,h,color,power):
        verts=[(x+u*w,y+v*h,-d) for u,v in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
        me=b.data.meshes.new('Bounce card')
        me.from_pydata(verts,[],[(0,1,2,3)])
        ob=b.data.objects.new('Practical',me)
        stage.objects.link(ob)
        ob.parent=cam
        ob.visible_diffuse=ob.visible_transmission=ob.visible_shadow=ob.visible_glossy=False
        ma=b.data.materials.new('Gel');ma.use_nodes=True
        ma.cycles.emission_sampling='NONE'
        nt=ma.node_tree
        lamp=nt.nodes.new('ShaderNodeEmission')
        lamp.inputs[0].default_value=(*color,1)
        lamp.inputs[1].default_value=power
        nt.links.new(lamp.outputs[0],nt.nodes['Material Output'].inputs[0])
        me.materials.append(ma)
    panel(0,0,6,6,6,(.006,.023,.042),1)
    for i in range(24):
        x=rng.uniform(-1.06,1.06)
        tint=rng.choice([(.008,.066,.094),(.009,.031,.048),(.002,.015,.029)])
        panel(x,-.2,5.9-.04*i,rng.uniform(.012,.28),rng.uniform(1,3),tint,rng.uniform(.35,1))
    for k in range(33):
        x=rng.uniform(-.88,.88)
        hue=rng.choice([(.09,.65,1),(.12,1,.86),(.52,.83,1),(1,.38,.096)])
        panel(x,rng.uniform(-.56,.36),rng.uniform(3.1,4.7),rng.uniform(.01,.04),rng.uniform(.008,.032),hue,rng.uniform(.48,5.8))
    # warm frame on left, cool pool on right
    panel(-.382,0,2.38,.164,1.8,(.038,.017,.012),1.4)
    panel(-.339,.02,2.32,.014,1.8,(1,.34,.097),1)
    panel(-.294,.02,2.29,.061,1.8,(.02,.022,.028),.32)
    panel(.30,.01,2.71,.031,1.8,(.007,.019,.027),.3)
    panel(.441,.406,3.54,.136,.017,(.19,.74,1),4.3)
    panel(.5,.367,3.50,.195,.005,(.13,.85,1),2.1)

def pose(s,angle=31,frame=1,distance=1.112):
    s.frame_set(frame)
    cam=s.camera
    a=math.radians(angle)
    aim=Vector((.008,-.099,1.528))
    cam.location=aim+distance*Vector((math.sin(a),-math.cos(a),.023))
    cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    rig=next(o for o in s.objects if o.type=='ARMATURE')
    eye=min((o for o in s.objects if o.name.startswith('Gaze.')),key=lambda o:(o.matrix_world.translation-cam.location).length)
    cam.data.dof.focus_distance=(eye.matrix_world.translation-cam.location).dot(cam.rotation_euler.to_matrix()@Vector((0,0,-1)))

def acting(s):
    """A slight smile stalls, eyes acquire the sound, then the head moves."""
    keys=b.data.objects['Shift'].data.shape_keys.key_blocks
    def key(name,pairs):
        channel=keys[name]
        for frame,value in pairs:
            channel.value=value
            channel.keyframe_insert('value',frame=frame,group='Acting')
    key('mouth-corner-puller',[(1,.155),(5,.187),(12,.014),(21,0),(48,0)])
    key('mouth-compression',[(1,.05),(10,.17),(17,0),(32,0),(42,.15),(48,.08)])
    key('mouth-open',[(1,0),(12,0),(19,.088),(25,.118),(30,.096),(39,.023),(46,.008),(48,.01)])
    for side,k in [('left',1),('right',.72)]:
        key('eyebrows-'+side+'-inner-up',[(1,0),(7,0),(11,.19*k),(18,.62*k),
                                                (26,.51*k),(33,.39*k),(43,.14*k),(48,.13*k)])
        key('eyebrows-'+side+'-down',[(1,0),(27,0),(35,.27*k),(40,.3*k),(48,.25*k)])
        key('eye-'+side+'-opened-up',[(1,0),(13,0),(16,.24),(24,.32),(31,.22),(40,0),(48,0)])
    for frame,label in [(1,'Routine'),(7,'Sound'),(12,'Blink'),(19,'Recognition'),(32,'Doubt')]:
        s.timeline_markers.new(label,frame=frame)
    s.frame_set(1)
