"""Linear Cycles multilayer data -> oidnDenoise RT -> Blender display transform.

Temporary EXRs never go into the asset directory. Run inside Blender 4.3.
"""
import bpy
import numpy as np
import subprocess
import tempfile
from pathlib import Path


def configure(scene, scratch):
    scene.use_nodes=True
    layer=scene.view_layers[0]
    layer.cycles.denoising_store_passes=True
    tree=scene.node_tree
    passes=next(node for node in tree.nodes if node.type=='R_LAYERS')
    output=tree.nodes.new('CompositorNodeOutputFile')
    output.base_path=scratch
    output.format.file_format='OPEN_EXR'
    output.format.color_mode='RGB'
    output.format.color_depth='16'
    output.format.exr_codec='ZIP'
    output.file_slots.clear()
    for channel,name in [('beauty','Image'),('albedo','Denoising Albedo'),('normal','Denoising Normal')]:
        inp=output.file_slots.new(channel)
        tree.links.new(passes.outputs[name],inp)


def clean(scene, scratch, path):
    r=scene.render
    w,h=(n*r.resolution_percentage//100 for n in (r.resolution_x,r.resolution_y))
    def load(channel):
        temp=Path(scratch)/f'{channel}{scene.frame_current:04d}.exr'
        im=bpy.data.images.load(str(temp),check_existing=False)
        pixels=np.empty(w*h*4,dtype=np.float32)
        im.pixels.foreach_get(pixels)
        bpy.data.images.remove(im)
        temp.unlink()
        data=pixels.reshape(h,w,4)[:,:,:3]
        with open(Path(scratch)/(channel+'.pfm'),'wb') as f:
            f.write(f'PF\n{w} {h}\n-1.0\n'.encode())
            data.tofile(f)

    for name in ('beauty','normal','albedo'):
        load(name)
    subprocess.run(['oidnDenoise','--hdr','beauty.pfm','--alb','albedo.pfm','--nrm','normal.pfm',
                    '-o','result.pfm','--threads','2'],cwd=scratch,check=True,stdout=subprocess.DEVNULL)
    with open(Path(scratch)/'result.pfm','rb') as f:
        for i in range(3): f.readline()
        rgb=np.fromfile(f,'f').reshape(h,w,3)
    result=bpy.data.images.new('Grade',width=w,height=h,float_buffer=True,alpha=False)
    buffer=np.ones((h,w,4),dtype='f')
    buffer[:,:,:3]=rgb
    result.pixels.foreach_set(buffer.ravel())
    result.save_render(str(path),scene=scene)
    bpy.data.images.remove(result)


def renderer(scene):
    work=tempfile.TemporaryDirectory()
    configure(scene,work.name)
    def render(path):
        bpy.ops.render.render(write_still=False)
        clean(scene,work.name,path)
    return render
