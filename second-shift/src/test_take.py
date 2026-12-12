"""Reopen the actor study, verify its animation and render a larger still."""
import bpy
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.resolve()))
from finish import renderer

s=bpy.context.scene
assert s.frame_end==48 and s.render.fps==24
assert s.camera.data.dof.use_dof
focus=[]
for frame in (1,9,12,20,37,48):
    s.frame_set(frame)
    state=bpy.data.objects['Shift'].data.shape_keys.key_blocks
    focus.append(s.camera.data.dof.focus_distance)
    if frame==12:
        assert state['eye-left-closure'].value>.99
    if frame==20:
        assert state['mouth-open'].value>.08 and state['eyebrows-left-inner-up'].value>.45
    if frame==37:
        assert state['eyebrows-right-down'].value>.15
assert max(focus)-min(focus)>.001
print('Take OK, focus range:',min(focus),max(focus))
s.frame_set(21)
s.render.resolution_percentage=40
s.cycles.samples=10
renderer(s)(Path.cwd()/'review/night.png')
