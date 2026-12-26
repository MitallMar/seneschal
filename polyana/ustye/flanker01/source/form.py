"""M2-2 shape. Use the existing M retopology with the original UVs. Coordinates in metres."""
import bpy,bmesh,numpy as np
from math import *
from mathutils import Vector
from pathlib import Path

def sat(x):return min(1.,max(0.,x))
def ease(x):
    x=sat(x);return x*x*(3-2*x)
def curve(x,a,b):return ease((x-a)/(b-a))
def fwd(y):
    # Nose stays at 1.09. Extra length is behind the ribs.
    return y-.108*curve(y,.33,-.395)
def height(y,z):
    return z-(.090+.002*curve(y,.3,.79)-.046*curve(y,.12,-.36))*curve(z,.095,.84)

def morph(name,p):
    x,y,z=p
    k=name.split('.')[0]
    v=Vector((x,fwd(y),height(y,z)))
    # Slender flanks, longer hind chain, narrow head and smaller scapular blades.
    if k in ('Head','Jaw','Ear'):
        v.x=x*.93
        v.z=z-.092
    if k in ('Body','Ridge','Plate'):
        tuck=exp(-((y+.095)/.214)**2)
        v.x=x*(.916-.136*tuck+.052*curve(y,.66,1.04))
        v.z+=.049*tuck*curve(z,.86,.54)
        if k=='Body' and y<-.593:
            t=curve(y,-.593,-.85)
            u=sat((-y-.593)/.567)
            v.y=-.701-u*.327
            v.z=(1-t)*v.z+t*(.832+.064*u+(z-(.85+.2*u))*.7)
        if k=='Plate':
            v.y+=.047*curve(y,.52,.06)
            v.z-=.016*curve(y,.36,.078)
    if k in ('Fore','Hind','PawFore','PawHind'):
        h='Hind' in k
        side=1 if x>0 else -1
        radius=.15 if h else .158
        mid=side*radius
        v.x=mid*.914+(x-mid)*(.84 if h else .91)
        if h:
            v.y=y-.108 + .054*exp(-((z-.505)/.12)**2) - .070*exp(-((z-.265)/.126)**2)*curve(z,.086,.2)
            v.z+=.018*exp(-((z-.49)/.135)**2)
            if z<.095:v.y=y-.108
        else:v.y=y
    return v

def four_toes(obj):
    # Duplicate only the centre toe, its pad and nail. Preserve existing painterly UVs.
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    centre=(.158 if 'Fore' in obj.name else .15)*(-1 if obj.name.endswith('.L') else 1)
    unseen=set(bm.verts)
    delta=.033 if 'Fore' in obj.name else .031
    groups=[]
    while unseen:
        stack=[unseen.pop()];g=[]
        while stack:
            a=stack.pop();g.append(a)
            for e in a.link_edges:
                b=e.other_vert(a)
                if b in unseen:unseen.remove(b);stack.append(b)
        x=sum(a.co.x for a in g)/len(g)
        groups.append((g,x))
    assert len(groups)==9
    for g,x in groups:
        if abs(x-centre)<.017:
            faces={f for v in g for f in v.link_faces}
            edges={e for v in g for e in v.link_edges}
            res=bmesh.ops.duplicate(bm,geom=list(g)+list(edges)+list(faces))
            other=[a for a in res['geom'] if isinstance(a,bmesh.types.BMVert)]
            for vs,d in [(g,-.5),(other,.5)]:
                for v in vs:
                    v.co.x=centre+(v.co.x-centre)*.887+d*delta
                    if d>0:v.co.y-=.002
        else:
            sign=-1. if x<centre else 1.
            for v in g:v.co.x=centre+(v.co.x-centre)*.864+sign*.015
    bm.to_mesh(obj.data);bm.free();obj.data.update()

def material(name):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    return m

def tex(m,p,linear=False):
    im=bpy.data.images.load(str(p),check_existing=False)
    if linear:im.colorspace_settings.name='Non-Color'
    im.pack()
    tree=m.node_tree
    node=tree.nodes.new('ShaderNodeTexImage')
    node.image=im
    return node

def shade(donor):
    m=bpy.data.materials['Hound']
    tree=m.node_tree
    pr=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    dye=tex(m,donor/'albedo.png')
    normal=tex(m,donor/'normal.png',True)
    orm=tex(m,donor/'orm.png',True)
    normalmap=tree.nodes.new('ShaderNodeNormalMap')
    split=tree.nodes.new('ShaderNodeSeparateColor')
    link=tree.links.new
    link(dye.outputs[0],pr.inputs['Base Color'])
    link(normal.outputs[0],normalmap.inputs['Color'])
    link(normalmap.outputs[0],pr.inputs['Normal'])
    link(orm.outputs[0],split.inputs[0])
    link(split.outputs['Green'],pr.inputs['Roughness'])
    link(split.outputs['Blue'],pr.inputs['Metallic'])
    dye.location=(-580,340);normal.location=(-810,-310);normalmap.location=(-450,-310)
    orm.location=(-810,48);split.location=(-465,42)
    m.name="Flanker"
    return m

def leaf_paint(path):
    # A procedural streak field following the length of the fin. Separate pigmented edge.
    n=512
    y,x=np.mgrid[0:n,0:n]/float(n-1)
    across=np.cos(2*pi*y)
    facet=np.round(across*6)/6
    grain=np.random.default_rng(20261226).normal(0,.014,(n,n))
    flow=across*1.7+x*.92+.27*np.sin(6*x)+.055*np.sin(x*23+across*2)
    s=.103*np.sin(10*flow)+.072*np.sin(18*flow+x*4)+.034*np.sin(66*flow)+.028*np.cos(130*flow+4*x)+grain
    bright=.78+.12*np.sin(pi*x)+s+.14*np.exp(-abs(across)*4)+.10*facet
    edge=x+.075*across**2+.012*np.sin(17*flow)+.021*np.sin(6*flow+x*13)
    gold=np.clip((edge-.835)*55,0,1)
    tip=np.clip((edge-.946)*13,0,1)
    band=np.exp(-np.abs(edge-.843)*110)
    z=np.clip((abs(across)-.934)*13,0,1)
    base=np.array([126.,75.,73.])*(1-.09*abs(across[...,None]))
    warm=base+(np.array([191.,103.,45.])-base)*gold[...,None]
    warm+=(np.array([238.,170.,79.])-warm)*tip[...,None]
    rgb=(warm*bright[...,None]+z[...,None]*np.array([34,19,10])+band[...,None]*[27,16,6])/255.
    im=bpy.data.images.new("FlankerTail",width=n,height=n,alpha=False)
    rgba=np.ones((n,n,4),dtype=np.float32)
    rgba[:,:,:3]=np.clip(rgb,0,1)
    im.pixels.foreach_set(rgba.ravel())
    im.filepath_raw=str(path)
    im.file_format='PNG'
    im.save()
    im.pack()
    m=material('Amber fins')
    pr=m.node_tree.nodes.get('Principled BSDF')
    node=m.node_tree.nodes.new('ShaderNodeTexImage')
    node.image=im;node.location=(-420,230)
    m.node_tree.links.new(node.outputs[0],pr.inputs['Base Color'])
    pr.inputs['Roughness'].default_value=.57
    return m

def fins(rig,material,uv_name):
    # Broad swept lobes, spoon-like section, closed tips. They bend on the original chain.
    verts=[];faces=[];uvs=[];T=34;N=18
    for sign in (-1,1):
        offset=len(verts)
        for j in range(T+1):
            t=j/T
            u=t*t*(3-2*t)
            breadth=(.009+.092*sin(pi*t)**.86)*(1+.23*sin(pi*(t-.33)))
            thickness=.003+.036*(1-t)**.56+.01*sin(pi*t)
            x=.002+.212*u+.036*sin(1.6*pi*t)-.021*curve(t,.78,1.)
            y=-.835-.695*t
            z=.85+.163*t-.049*sin(pi*t)+sign*.022*sin(pi*t)+.023*curve(t,.83,1.)
            for i in range(N):
                angle=2*pi*i/N
                xa=cos(angle)
                bulge=sin(angle)*(1+.25*exp(-abs(xa)*6))
                v=Vector((sign*x+breadth*xa,y,z+thickness*bulge+sign*xa*.041*sin(pi*t)-.018*xa*xa*sin(pi*t)))
                verts.append(tuple(v))
        for j in range(T):
            for i in range(N):
                k=offset+j*N
                q=(i+1)%N
                faces.append((k+i,k+q,k+N+q,k+N+i))
                uvs.append([(j/T,i/N),(j/T,(i+1)/N),((j+1)/T,(i+1)/N),((j+1)/T,i/N)])
        for j in (0,T):
            ids=list(range(offset+j*N,offset+(j+1)*N))
            center=sum((Vector(verts[k]) for k in ids),Vector())/N
            center.y=-.833 if j==0 else -1.53
            cap=len(verts);verts.append(tuple(center))
            for i in range(N):
                faces.append((ids[i],ids[(i+1)%N],cap))
                uvs.append([(j/T,i/N),(j/T,(i+1)/N),(.003 if not j else .997,(i+.5)/N)])
    me=bpy.data.meshes.new("Tail vanes")
    me.from_pydata(verts,[],faces);me.update()
    uv=me.uv_layers.new(name=uv_name)
    for face,coords in zip(me.polygons,uvs):
        face.use_smooth=True
        for k,pos in zip(face.loop_indices,coords):uv.data[k].uv=pos
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    me.materials.append(material)
    ob=bpy.data.objects.new("Fins",me)
    bpy.context.collection.objects.link(ob)
    ob.parent=rig
    mod=ob.modifiers.new("Skin","ARMATURE");mod.object=rig
    groups={key:ob.vertex_groups.new(name=key) for key in ("Tail0","Tail1","Tail2","Tail3")}
    for v in me.vertices:
        d=-v.co.y
        q=curve(d,.79,.991);r=curve(d,1.02,1.36)
        for name,value in [('Tail1',1-q),('Tail2',q*(1-r)),('Tail3',r)]:
            if value>1e-7:groups[name].add([v.index],value,'REPLACE')
    return ob
