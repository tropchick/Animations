"""Example: blender -b restaurant.blend -P render.py -- Hall:1 Window:2"""
import bpy as b, sys, os
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'src'))
from finish import renderer
s=b.context.scene
if os.environ.get('SCALE')=='1':
    sys.path.insert(0,str(root))
    from scale import add_standin
    add_standin()
s.render.use_persistent_data=True
s.render.resolution_percentage=100
s.cycles.samples=int(os.getenv('SPP','9'))
s.cycles.use_denoising=False
out=Path(os.getenv('OUT',str(root/'proof'))).resolve()
out.mkdir(parents=True,exist_ok=True)
render=renderer(s)
for arg in sys.argv[sys.argv.index('--')+1:]:
    view,mode=arg.split(':')
    s.frame_set(int(mode));s.camera=s.objects[view]
    assert s.camera.type=='CAMERA',view
    w,h=(int(x) for x in os.getenv('SIZE','512x288').split('x'))
    s.render.resolution_x=w;s.render.resolution_y=h
    render(out/(view+('-day' if mode=='1' else '-night')+'.png'))
