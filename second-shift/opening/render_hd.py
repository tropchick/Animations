"""Resumable native 1080 x 1920 render using Blender's official bpy and OIDN."""
import os
import sys
import time
from pathlib import Path
import bpy
from edit import SHOTS, HD_SIZE

here=Path(__file__).resolve().parent
destination=Path(sys.argv[1]).resolve()
for name in ('CLOSE','INSERTS','SOLO','SAVE'):
    os.environ.pop(name,None)
# Reuse the same off-camera exclusions as the preview. Rendering three sets in
# separate processes bounds memory use and keeps every shot's light rig intact.
view=sys.argv[2]
assert view in ('day','close','inserts')
if view=='inserts':
    os.environ['INSERTS']='1'
if view=='close':
    os.environ['SOLO']='1'
bpy.ops.wm.open_mainfile(filepath=str(here.parent/'restaurant/restaurant.blend'),
                        load_ui=False,use_scripts=False)
from take import s

if view=='close':
    for group in bpy.data.collections:
        if group.name.startswith(('Street ', 'Greenery', 'Menus • kiosk','Opening • waiting','03 · Glass')):
            group.hide_render=True
s.render.resolution_x,s.render.resolution_y=HD_SIZE
s.render.resolution_percentage=100
s.render.threads_mode='FIXED'
s.render.threads=3
s.cycles.use_denoising=True
s.cycles.denoiser='OPENIMAGEDENOISE'
s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
s.cycles.denoising_prefilter='FAST'
s.cycles.samples=4 if view=='close' else 3
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=15

def render(path,frame):
    # A frame is published to the sequence only after write_still succeeds.
    if path.exists():
        with path.open('rb') as f:
            start=f.read(24)
            f.seek(-12,os.SEEK_END)
            end=f.read(12)
        if (start.startswith(b'\x89PNG\r\n\x1a\n') and
                int.from_bytes(start[16:20],'big')==1080 and
                int.from_bytes(start[20:24],'big')==1920 and end[4:8]==b'IEND'):
            return
    s.frame_set(frame)
    partial=path.with_suffix('.partial.png')
    s.render.filepath=str(partial)
    t=time.monotonic()
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(f'Render failed for frame {frame}')
    partial.replace(path)
    print(f'HD {frame:03d} | {s.camera.name} | {time.monotonic()-t:.1f} s',flush=True)

for start,end,folder in SHOTS:
    mode={'day':'day','hero':'close','lift':'close','night':'inserts','cup':'inserts'}[folder]
    if mode!=view:
        continue
    out=destination/('opening-'+folder)
    out.mkdir(parents=True,exist_ok=True)
    for frame in range(start,end+1,1 if folder=='cup' else 2):
        render(out/f'{frame:03d}.png',frame)
