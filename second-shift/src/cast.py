"""Exploratory static costume busts only."""
from mathutils import Vector
from base import *
from math import sin,cos,pi,exp
import bpy as b
def build(k,s,body,mesh,mat,curve,shot):
 name=['Coach','Arc','Wedge'][k]
 fabric=mat(name,[(.03,.067,.102),(.045,.157,.129),(.29,.181,.085)][k],.72)
 accent=mat('Porcelain',(.68,.57,.37),.29)
 hair=mat('Root',[(.052,.044,.036),(.233,.052,.016),(.035,.021,.014)][k])
 silver=mat('Highlight',[(.32,.29,.26),(.34,.096,.03),(.22,.19,.15)][k])
 delta=np.zeros_like(V)
 if k==1:
  for sex,sign in [('male',-1),('female',1)]:
   t=np.loadtxt(D/f'targets/macrodetails/caucasian-{sex}-young.target')
   delta[t[:,0].astype(int)]+=t[:,[1,3,2]]*[.074,-.074,.074]*sign
 for i,p in enumerate(body.data.shape_keys.key_blocks[0].data):
  x,y,z=V[i]
  c=body.data.color_attributes['Flush'].data[i]
  fac=[(.33,.25,.23),(1,.95,.94),(.75,.74,.72)][k]
  c.color=(*(np.array(c.color[:3])*fac),1)
  if z<1.46:continue
  t=exp(-((z-1.6)/.024)**2)
  p.co.x+=x*[.055,-.05,.235][k]*(1-t)
  p.co.z+=[-.013,.004,-.004][k]*exp(-((z-1.505)/.042)**2)
  if k==1:p.co+=Vector(delta[i]*(1-t))
 # Crop the working bust below the shoulder line
 import bmesh
 body.shape_key_clear()
 bm=bmesh.new();bm.from_mesh(body.data)
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<1.435 or (abs(v.co.x)>.079 and v.co.z<1.5)],context='VERTS')
 bm.to_mesh(body.data);bm.free()
 def coat(a,t):
  w=[.262,.284,.347][k];slope=[0,.014,.078][k]
  return ((.079+w*t**2)*sin(a),-.027-(.087+.14*t**2)*cos(a),1.49-.014*sin(t*pi)-.227*t**3+slope*sin(a)*t-.019*cos(a))
 n=96
 rows=[[coat(i*pi/48,t) for i in range(n)] for t in np.linspace(0,1,25)]
 o=mesh('Mantle',sum(rows,[]),[(i,i+n,i//n*n+(i+1)%n+n,i//n*n+(i+1)%n) for i in range(24*n)],fabric)
 o.modifiers.new('Lining','SOLIDIFY').thickness=.004
 curve('Edge',rows[0]+rows[0][:1],.003,accent)
 curve('Seam',[coat([.17,.77,-.44][k]+t*[0,-.8,1.08][k],t) for t in np.linspace(0,1,48)],.003,accent)
 rng=np.random.default_rng(42)
 if k!=2:
  for i in range(490):
   a=i*2*pi/490
   bound=1.44-.51*cos(a)+.11*sin(4*a)
   strand=[]
   for u in np.linspace(0,1,18):
    r=.01+u*bound
    v=a+.59*(1-u)
    strand.append((.087*sin(r)*sin(v),-.044-.114*sin(r)*cos(v),1.598+(.132 if k else .123)*cos(r)))
   curve('Sweep',strand,rng.uniform(.002,.004),silver if (i%7==0 or k==0 and abs(cos(a))<.32) else hair)
 if k==1:
  for j in range(3):
   curve('Braid',[((.102+.009*sin(18*a+2*j))*cos(a),.019+.012*cos(18*a+2*j),1.62+(.104+.009*sin(18*a+2*j))*sin(a)) for a in np.linspace(0,2*pi,240)],.012,[hair,silver,hair][j])
 if k==2:
  for i in range(530):
   a=rng.uniform(-1.32,1.32)
   z=rng.uniform(1.506,1.524)+.017*abs(a)
   x=.058*sin(a)
   near=V[:N];y=min(near[:,1]+88*((near[:,0]-x/1.22)**2+(near[:,2]-z)**2))
   curve('Stubble',[(x,y,z),(x*.95,y-.005,z-.009),(x*.88,y-.003,z-.014)],.0019,silver if -.026<x<-.019 else hair)
 shot([23,-19,20][k],1.53,1.125,-.054)
 s.render.resolution_x=380;s.render.resolution_y=440;s.cycles.samples=8
 s.render.filepath='//review/'+name+'.png'
 b.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/(name+'.blend')),compress=True)
 b.ops.render.render(write_still=True)
