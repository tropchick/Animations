"""Save a self-contained, editable counterpart to the vertical test render."""
from pathlib import Path
import sys
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio

scene=bpy.context.scene
studio.setup(scene,scene.camera)
studio.acting(scene)
for frame in range(1,49):
    studio.pose(scene,10,frame,1.078)
    scene.camera.data.dof.keyframe_insert('focus_distance',frame=frame)
scene.render.resolution_x=1080
scene.render.resolution_y=1920
scene.render.resolution_percentage=30
scene.cycles.samples=5
scene.render.filepath='//frames/acting-'
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'acting.blend'),compress=True)
