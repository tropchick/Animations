"""Check the self-contained production file in a fresh Blender process."""
import bpy
from mathutils import Vector
s=bpy.context.scene
o=s.objects
assert (s.frame_start,s.frame_end,s.render.fps)==(1,360,24)
assert len(s.timeline_markers)==8
assert not bpy.data.libraries
assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
assert len(s.sequence_editor.sequences)==1
snd=s.sequence_editor.sequences[0]
assert snd.sound.packed_file and snd.frame_final_duration==360
rig=o['Shift | Performer']
cup=o['PROP_Cup_CounterEdge']
bag=o['PROP_KraftBag_Hero']
assert len(rig.pose.bones)==163
people=[x for x in o if x.type=='ARMATURE' and x!=rig]
assert len(people)==4
for f,c in [(1,1),(60,1),(61,2),(126,2),(127,3),(162,3),(163,4),(216,4),
            (217,5),(276,5),(277,6),(297,6),(298,7),(324,7),(325,8),(360,8)]:
    s.frame_set(f)
    assert s.camera.name.startswith(f'{c:02d} '),(f,s.camera.name)
    assert (o['Sun'].data.energy>0)==(f<163)
    assert all(x.hide_render==(f>=163) for x in people)
    assert all((rig.matrix_world @ b.head).length < 10 for b in rig.pose.bones)
    if f<127: assert abs(bag.location.z-.7195)<.001
    if f>215: assert bag.location.z>1.045
    if f<277: assert abs(cup.location.z-1.02)<.0001
    if f>324: assert cup.location.z<.06
    print(f'{f} | {s.camera.name} | day={f<163}')
for f in [141,154,163,185,208,325,360]:
    s.frame_set(f)
    for side in ['L','R']:
        wrist=rig.pose.bones['wrist.'+side]
        delta=rig.matrix_world@wrist.head-bag.location
        assert .088 < abs(delta.x) < .128 and .05 < delta.y < .12 and .06 < delta.z < .15,(f,side,delta)
# Verify gravity applied to the centre, not to the moving base of the cup.
for f in range(293,303):
    s.frame_set(f)
    t=(f-292)/24
    z=(cup.matrix_world@Vector((0,0,.07))).z
    assert abs(z-(1.097-.06*t-4.905*t*t)) < .00001
s.frame_set(303)
assert 0.036 < (cup.matrix_world@Vector((0,0,.07))).z < .055
print('PASS | 8 shots, packed audio and images, light switch, disappearance, wrist paths, cup flight')
