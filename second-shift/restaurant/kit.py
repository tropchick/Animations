"""Small data-API builders. Metres, sRGB hex or scene-linear tuples."""
import bpy, math, random
from math import *
from mathutils import Vector, Matrix
from pathlib import Path
from functools import lru_cache

_group=None
def collection(name):
    global _group
    _group=bpy.data.collections.get(name)
    if _group is None:
        _group=bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(_group)
    return _group

def link(obj):
    (_group or bpy.context.scene.collection).objects.link(obj)
    return obj

def rgb(color):
    if not isinstance(color,str):return tuple(color[:3])
    h=color.strip('#')
    if len(h)==3:h=''.join(c*2 for c in h)
    def linear(c):
        return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    return tuple(linear(int(h[i:i+2],16)/255) for i in (0,2,4))

def switch(obj,attr,day_value,night_value):
    for frame,val in [(1,day_value),(2,night_value)]:
        setattr(obj,attr,val)
        obj.keyframe_insert(data_path=attr,frame=frame)

def night(socket,day_value,night_value):
    switch(socket,'default_value',day_value,night_value)

def mat(name,color,rough=.5,metal=0,emit=0,bump=0,scale=100):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*rgb(color),1)
    t=m.node_tree
    p=t.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    p.inputs['Emission Color'].default_value=m.diffuse_color
    p.inputs['Emission Strength'].default_value=emit
    if bump:
        coord=t.nodes.new('ShaderNodeTexCoord')
        noise=t.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=scale
        noise.inputs['Detail'].default_value=3
        h=t.nodes.new('ShaderNodeBump')
        h.inputs['Strength'].default_value=.31
        h.inputs['Distance'].default_value=bump
        t.links.new(coord.outputs['Object'],noise.inputs['Vector'])
        t.links.new(noise.outputs[0],h.inputs['Height'])
        t.links.new(h.outputs[0],p.inputs['Normal'])
    return m

def mesh(name,verts,faces,material,smooth=False,bevel=0):
    d=bpy.data.meshes.new(name)
    d.from_pydata(verts,[],faces)
    d.update()
    if material:d.materials.append(material)
    if smooth:d.polygons.foreach_set('use_smooth',[True]*len(faces))
    o=link(bpy.data.objects.new(name,d))
    if bevel:
        b=o.modifiers.new('Edge • radius','BEVEL')
        b.width=bevel;b.segments=3 if bevel>.003 else 2
        b.harden_normals=True
    return o

def box(name,loc,size,material,bevel=0,rot=(0,0,0)):
    x,y,z=(v*.5 for v in size)
    o=mesh(name,[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
                 (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],
           [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],material,False,bevel)
    o.location=loc;o.rotation_euler=rot;return o

def cyl(name,loc,radius,depth,material,bevel=0,rot=(0,0,0),n=32):
    v=[(radius*cos(2*pi*i/n),radius*sin(2*pi*i/n),z) for z in (-depth*.5,depth*.5) for i in range(n)]
    f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(reversed(range(n))),tuple(range(n,n*2))]
    o=mesh(name,v,f,material,True,bevel)
    for i in (-1,-2):o.data.polygons[i].use_smooth=False
    o.location=loc;o.rotation_euler=rot;return o

def ball(name,loc,radii,material,n=20):
    x,y,z=radii
    a=max(4,n//2)
    v=[(x*cos(2*pi*i/n)*sin(j*pi/a),y*sin(2*pi*i/n)*sin(j*pi/a),z*cos(j*pi/a)) for j in range(1,a) for i in range(n)]
    f=[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for j in range(a-2) for i in range(n)]
    k=len(v);v.extend([(0,0,z),(0,0,-z)])
    for i in range(n):
        f.extend([(k,i,(i+1)%n),(k+1,k-n+(i+1)%n,k-n+i)])
    o=mesh(name,v,f,material,True)
    o.location=loc;return o

def line(name,points,radius,material,cyclic=False):
    d=bpy.data.curves.new(name,'CURVE')
    d.dimensions='3D';d.bevel_depth=radius;d.bevel_resolution=2;d.use_fill_caps=True
    a=d.splines.new('POLY');a.points.add(len(points)-1)
    for p,v in zip(a.points,points):p.co=(*v,1)
    a.use_cyclic_u=cyclic
    d.materials.append(material)
    return link(bpy.data.objects.new(name,d))

@lru_cache(None)
def typeface():
    return bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')

def label(name,text,loc,size,material,rot=(pi/2,0,0),align='CENTER'):
    d=bpy.data.curves.new(name,'FONT')
    d.font=typeface();d.body=text
    d.align_x=align;d.align_y='CENTER'
    d.size=size;d.resolution_u=6
    d.materials.append(material)
    o=link(bpy.data.objects.new(name,d))
    o.location=loc;o.rotation_euler=rot
    return o

def area(name,loc,target,power,color,size,height=None):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=power;data.color=rgb(color);data.size=size
    if height is not None:data.shape='RECTANGLE';data.size_y=height
    o=link(bpy.data.objects.new(name,data));o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o
