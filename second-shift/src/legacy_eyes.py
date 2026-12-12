"""Static preliminary busts use the original fixed brows."""
import math,random
from base import *
def build(mesh,mat,curve):
 brown=mat('Espresso',(.018,.009,.007),.51)
 random.seed(8)
 for sign in [-1,1]:
  for j in range(120):
   u=random.random();v=random.random()
   pts=[]
   for w in np.linspace(u,u+.14,6):
    x=.013+.043*w
    z=1.612+.006*math.sin(3.1*w)-.002*w+(.0045*v-.002)*(1-w*.5)+.0015*(w-u)/.14
    near=V[:N];dist=(near[:,0]-sign*x)**2+(near[:,2]-z)**2
    y=np.min(near[:,1]+dist*70)
    pts.append((sign*x,y-.00155,z))
   curve('Brow',pts,.00032,brown)
  # parameterised cornea with radial iris fibres
  verts=[];faces=[];cols=[]
  for j in range(81):
   th=j*.012 if j<40 else .48+(j-40)*(math.pi-.48)/40
   for i in range(96):
    q=i*math.pi/48;r=.01585*math.sin(th)
    verts.append((r*math.cos(q)*.94,-.01585*math.cos(th),r*math.sin(q)*.91))
    col=(.32,.29,.26)
    if th<.455:
     f=(.68+.26*math.sin(i*12.23)+random.random()*.23)*(.65-.35*math.sin(q))
     col=(.095*f,.037*f,.011*f) if .185<th<.405 else (.002,.001,.001)
    cols.append((*col,1))
    if j:
     l=j*96+i;h=j*96+(i+1)%96;faces.append((l-96,l,h,h-96))
  m=mat('Tea',(.2,.1,.04),.19)
  o=mesh('Gaze',verts,faces,m,0);o.location=(sign*.030,-.12624,1.60115)
  a=o.data.color_attributes.new(name='Iris',type='FLOAT_COLOR',domain='POINT')
  for point,col in zip(a.data,cols):point.color=col
  t=m.node_tree;c=t.nodes.new('ShaderNodeVertexColor');c.layer_name='Iris';t.links.new(c.outputs[0],t.nodes.get('Principled BSDF').inputs[0])
  for frame,v in [(1,0),(7,0),(9,.22),(20,0),(30,0),(33,-.18),(46,0)]:
   o.rotation_euler.x=.145;o.rotation_euler.z=v;o.keyframe_insert('rotation_euler',frame=frame)
