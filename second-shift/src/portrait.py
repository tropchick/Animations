"""Second Shift: portrait sculpt and HM08 vertex correspondences (metres)."""
from base import V, N, D, lines, F
import numpy as np
from math import pi, sin, cos, exp
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy

# IDs are from the outer margin, before subdivision. Do not recover these
# with nearest-neighbour searches on a blinking face.
UPPER = [6847,6886,6844,6841,6838,6785,6784,6790,6793,6796,6799,6802,6805]
LOWER = [6853,6856,6837,6834,6831,6828,6825,6820,6817,6814,6811,6808,6805]

def sculpt():
    x,y,z = V[:N].copy().T
    X = abs(x)
    front = np.clip((-y-.078)/.044, 0,1)
    def falloff(cx,cz,rx,rz):
        return front*np.exp(-((X-cx)/rx)**2-((z-cz)/rz)**2)
    # Relaxed, gently lifted outer canthus. Keep inner corners and bridge separate.
    orbit = front*np.exp(-((X-.030)/.021)**4-((z-1.601)/.014)**4)
    V[:N,0] += np.sign(x)*(X-.030)*.18*orbit
    V[:N,2] += ((z-1.601)*.30+(X-.030)*.067)*orbit
    # Nose, malar plane, chin and masseter. The lip line stays fixed for speech.
    V[:N,0] -= x*(.14*falloff(0,1.565,.021,.022)+.063*falloff(.05,1.529,.039,.037))
    V[:N,1] += .0035*falloff(0,1.564,.014,.017)-.002*falloff(.042,1.582,.014,.015)
    V[:N,2] += .0048*falloff(.012,1.495,.056,.016)
    V[:N,1] -= .0014*falloff(.005,1.506,.022,.011)
    V[:N,1] -= .0015*falloff(.004,1.543,.014,.005)

def expression_adjustments(keys):
    for side in ('left','right'):
        for tail in ('closure','slit','opened-up'):
            key=keys['eye-'+side+'-'+tail]
            for i,pt in enumerate(key.data):
                if abs(pt.co.z-V[i,2])>1.e-6:
                    pt.co.z = V[i,2]+(pt.co.z-V[i,2])*(1.095 if tail=='closure' else 1.09)

def uv(body):
    uv=np.array([line.split()[1:3] for line in lines if line.startswith('vt ')],float)
    face_lines='\n'.join(lines).split('g body\n')[1].split('\ng ')[0].splitlines()
    ix=[int(token.split('/')[1])-1 for line in face_lines if line.startswith('f ') for token in line.split()[1:]]
    layer=body.data.uv_layers.new(name='HM08')
    layer.data.foreach_set('uv',uv[ix].astype('f').ravel())

def skin_material(body):
    uv(body)
    t=body.data.materials[0].node_tree
    p=t.nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value=.49
    p.inputs['Subsurface Weight'].default_value=.024
    p.inputs['Subsurface Scale'].default_value=.003
    p.inputs['Specular IOR Level'].default_value=.29
    color=t.nodes.new('ShaderNodeTexImage')
    color.image=bpy.data.images.load(str(D/'skin/young_lightskinned_male_diffuse.png'))
    color.image.pack()
    grade=t.nodes.new('ShaderNodeMixRGB')
    grade.blend_type='MIX'
    grade.inputs[0].default_value=.67
    t.links.new(next(n for n in t.nodes if n.type=='VERTEX_COLOR').outputs[0],grade.inputs[1])
    t.links.new(color.outputs[0],grade.inputs[2])
    # Small asymmetry for identifying the mirror direction. Rest coordinates
    # stored on the mesh avoid sliding when the actor turns.
    anchor=body.data.attributes.new('Cheek reference','FLOAT_VECTOR','POINT')
    pos=V[:N].copy()
    pos[:,1]=np.maximum(pos[:,1]+.103,0)
    anchor.data.foreach_set('vector',pos.astype('f').ravel())
    attr=t.nodes.new('ShaderNodeAttribute')
    attr.attribute_name=anchor.name
    dist=t.nodes.new('ShaderNodeVectorMath')
    dist.operation='DISTANCE'
    dist.inputs[1].default_value=(.042,0,1.5817)
    t.links.new(attr.outputs['Vector'],dist.inputs[0])
    mask=t.nodes.new('ShaderNodeMapRange')
    mask.inputs['From Min'].default_value=.00043
    mask.inputs['From Max'].default_value=.00103
    t.links.new(dist.outputs['Value'],mask.inputs['Value'])
    tint=t.nodes.new('ShaderNodeMixRGB')
    tint.inputs[1].default_value=(.05,.018,.009,1)
    t.links.new(mask.outputs[0],tint.inputs[0])
    t.links.new(grade.outputs[0],tint.inputs[2])
    t.links.new(tint.outputs[0],p.inputs[0])
    # Use rest position for pores so that the texture stays on the skin.
    coords=t.nodes.new('ShaderNodeTexCoord')
    noise=next(n for n in t.nodes if n.type=='TEX_NOISE')
    t.links.new(coords.outputs['Generated'],noise.inputs[0])
    noise.inputs['Scale'].default_value=1120
    noise.inputs['Detail'].default_value=2.2
    bump=next(n for n in t.nodes if n.type=='BUMP')
    bump.inputs['Strength'].default_value=.19
    bump.inputs['Distance'].default_value=.00024
    rough=t.nodes.new('ShaderNodeMapRange')
    rough.inputs['To Min'].default_value=.36
    rough.inputs['To Max'].default_value=.61
    t.links.new(noise.outputs[0],rough.inputs[0])
    t.links.new(rough.outputs[0],p.inputs['Roughness'])

def driven_form(obj,body,key,points):
    if not obj.data.shape_keys: obj.shape_key_add(name='Basis')
    k=obj.shape_key_add(name=key,from_mix=False)
    k.data.foreach_set('co',np.asarray(points,'f').ravel())
    d=k.driver_add('value').driver
    d.type='AVERAGE'
    var=d.variables.new()
    var.type='SINGLE_PROP'
    target=var.targets[0]
    target.id_type='KEY'
    target.id=body.data.shape_keys
    target.data_path='key_blocks["'+key+'"].value'

def tube(points,widths,verts,faces,n=5):
    """Sweep a pointed hair. Depend only on neighbouring tangents at each sample."""
    points=np.asarray(points)
    tangent=np.gradient(points,axis=0)
    tangent/=np.maximum(np.linalg.norm(tangent,axis=1,keepdims=True),1e-10)
    normal=np.cross(tangent,[0,1,0])
    normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-10)
    lateral=np.cross(tangent,normal)
    angle=np.arange(n)*2*pi/n
    ring=normal[:,None,:]*np.cos(angle)[None,:,None]+lateral[:,None,:]*np.sin(angle)[None,:,None]
    offset=len(verts)
    verts.extend((points[:,None,:]+ring*np.array(widths)[:,None,None]).reshape(-1,3))
    if faces is None:return
    for i in range(len(points)-1):
        for j in range(n):
            l=offset+n*i+j; r=offset+n*i+(j+1)%n
            faces.append((l,r,r+n,l+n))

def sample_key(body,key,indices):
    return np.array([body.data.shape_keys.key_blocks[key].data[i].co[:] for i in indices])

def eyebrows(body,mesh,mat,sign,side):
    tree=BVHTree.FromPolygons(V[:N].tolist(),F)
    rng=np.random.default_rng(413+sign)
    verts=[];faces=[];binding=[]
    for j in range(310):
        u=rng.uniform(-.026,.939); f=rng.uniform(-1,1)
        control=[]
        for t in (0,.28,.66,1):
            w=u+(.07+.063*u)*t
            x=sign*(.0124+w*.043+.001*f)
            z=1.612+.005*sin(2.39*w)-.0016*w-.0024*w**6
            z+=(.00258*f+.0023*(t-.5))*(1-.63*w*w)
            z+=rng.uniform(-.00016,.00016)
            hit,normal,i,_=tree.ray_cast((x,-.21,z),(0,1,0))
            ids=F[i]
            weights=np.linalg.lstsq(np.array([*V[list(ids)].T,np.ones(4)]),[*hit,1.0],rcond=None)[0]
            binding.extend([(ids,weights)]*4)
            control.append((x,hit.y-.00066-.00065*sin(pi*t),z))
        r=rng.uniform(.000074,.000142)*min(1,.66+u*3)
        tube(control,[r*.78,r,r*.79,r*.09],verts,faces,4)
    brow=mesh('Brow.'+side,verts,faces,mat('Umber.'+side,(.018,.010,.008),.6),0)
    indices=np.array([ids for ids,w in binding])
    weights=np.array([w for ids,w in binding])
    for key in body.data.shape_keys.key_blocks:
        if key.name.startswith('eyebrows-'+side):
            ids=np.unique(indices)
            delta=np.zeros_like(V)
            delta[ids]=sample_key(body,key.name,ids.tolist())-V[ids]
            driven_form(brow,body,key.name,verts+np.sum(delta[indices]*weights[:,:,None],axis=1))

def eyelids(body,mesh,mat,sign,side):
    ink=mat('Waterline.'+side,(.026,.009,.007),.39)
    soft=mat('Wet edge.'+side,(.29,.097,.063),.226)
    upper=[i-(6784 if sign<0 else 0) for i in UPPER]
    lower=[i-(6784 if sign<0 else 0) for i in LOWER]
    for top,indices in [(True,upper),(False,lower)]:
        def make(key):
            P=sample_key(body,key,indices)
            verts=[];faces=[]
            count=37
            def interpolate(index):
                j=int(index); t=index-j
                a,b,c,d=P[max(0,j-1)],P[j],P[j+1],P[min(j+2,len(P)-1)]
                return b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(-a+3*b-3*c+d)))
            edge=np.array([interpolate(i) for i in np.linspace(.04,11.98,count)])
            edge[:,1]-=.00018
            widths=(.00041 if top else .00021)*np.sin(np.linspace(.03,3.10,count))**.45
            tube(edge,widths,verts,faces,8)
            rng=np.random.default_rng(341+sign)
            for i in range(62 if top else 25):
                w=rng.uniform(.16,.97)
                point=interpolate(w*11.97)
                length=rng.uniform(.0024,.005)*(.65+.4*w) if top else rng.uniform(.0006,.0023)
                flex=-.88 if key.endswith('closure') else .32
                direction=np.array([sign*(.8*w-.32),-.89,flex if top else -.65])
                tangent=np.array([sign*(.8*w-.33),-.84,-.25 if top else -.44])
                coords=[point+length*t*((1-t)*tangent+t*direction) for t in [0,.28,.58,.82,1]]
                tube(coords,[.000113,.000105,.000081,.000052,.00001],verts,faces,4)
            return verts,faces
        v,f=make('Basis')
        obj=mesh(('Upper lashes.' if top else 'Lower lashes.')+side,v,f,ink,0)
        if not top:
            obj.data.materials.append(soft)
            for p in list(obj.data.polygons)[:36*8]:p.material_index=1
        for key in body.data.shape_keys.key_blocks:
            if key.name.startswith('eye-'+side+'-') or key.name.startswith('eyebrows-'+side+'-'):
                v,_=make(key.name)
                driven_form(obj,body,key.name,v)

def eyes(body,mesh,mat):
    # The target is deliberately outside the head hierarchy. Both eyes converge.
    target=bpy.data.objects.new('Focus • world',None)
    bpy.context.scene.collection.objects.link(target)
    target.empty_display_size=.04
    for frame,xyz in [(1,(0,-1.88,1.55)),(6,(0,-1.88,1.55)),(9,(.86,-1.59,1.61)),
                      (24,(.86,-1.59,1.61)),(30,(.91,-1.59,1.59)),
                      (33,(0,-1.88,1.55)),(48,(0,-1.88,1.55))]:
        target.location=xyz;target.keyframe_insert('location',frame=frame)
    for sign,side in [(-1,'right'),(1,'left')]:
        eyebrows(body,mesh,mat,sign,side)
        eyelids(body,mesh,mat,sign,side)
        verts=[];faces=[];cols=[]
        rng=np.random.default_rng(38+sign)
        n=144
        flute=rng.uniform(.42,1.44,n)
        for j,theta in enumerate(np.r_[np.linspace(.0001,.55,46),np.linspace(.58,pi-.001,46)]):
            for i in range(n):
                q=i*2*pi/n
                r=.016*sin(theta)
                # Raised corneal dome, integrated into the wet outer surface.
                dome=.00058*max(0,1-(theta/.425)**2)**1.8
                verts.append((r*cos(q)*1.084,-.016*cos(theta)-dome,r*sin(q)))
                if theta<.166: col=(.0015,.0009,.0006)
                elif theta<.42:
                    f=flute[i]*(.85-.40*sin(q))*rng.uniform(.77,1.22)
                    f*=.7+.3*sin(pi*(theta-.166)/.254)
                    col=(.149*f,.054*f,.012*f)
                elif theta<.457: col=(.011,.005,.003)
                else: col=(.37,.316,.291)
                cols.append((*col,1))
                if j:
                    l=j*n+i;h=j*n+(i+1)%n;faces.append((l-n,l,h,h-n))
        m=mat('Honey.'+side,(.1,.05,.01),.132)
        eye=mesh('Gaze.'+side,verts,faces,m,0)
        eye.location=(sign*.030,-.12582,1.60145)
        c=eye.data.color_attributes.new(name='Iris',type='FLOAT_COLOR',domain='POINT')
        c.data.foreach_set('color',np.array(cols,'f').ravel())
        t=m.node_tree;v=t.nodes.new('ShaderNodeVertexColor');v.layer_name='Iris'
        p=t.nodes.get('Principled BSDF')
        t.links.new(v.outputs[0],p.inputs[0])
        p.inputs['IOR'].default_value=1.38
        aim=eye.constraints.new('DAMPED_TRACK')
        aim.target=target;aim.track_axis='TRACK_NEGATIVE_Y'
    return target
