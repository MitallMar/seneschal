"""Controlled geometric trial. Columns share dimensions, camera, scale and light."""
import bpy,numpy as np,sys,json,math,random
from mathutils import Vector
from pathlib import Path
from math import *
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from finish import projection,tint,shade_inputs
from wear import normals,norm,tooling
R,W=map(Path,sys.argv[-2:])
out=R/'Study'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX';pref.get_devices()
for d in pref.devices:d.use=(d.type=='OPTIX')
sc.cycles.device='GPU' if any(d.use for d in pref.devices) else 'CPU'
sc.cycles.use_denoising=True;sc.cycles.samples=36
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Vault');sc.world.color=(.114,.132,.168)
mats={}
def mat(k):
    if k in mats:return mats[k]
    m=bpy.data.materials.new(k);m.use_nodes=True;mats[k]=m
    node=m.node_tree.nodes.new
    col=node('ShaderNodeVertexColor');col.layer_name='Stone'
    shade_inputs(m,'ash' if k=='course' else k,R)
    if k=='course':
        for tx in m.node_tree.nodes:
            if tx.type=='TEX_IMAGE' and not 'Rough' in tx.image.name:
                flag='Color' if 'Color' in tx.image.name else 'Normal'
                tx.image=bpy.data.images.load(str(out/(flag+'.jpg')))
                if flag=='Normal':tx.image.colorspace_settings.name='Non-Color'
                tx.image.pack()
    return m
d=np.load(W/'build/ready.npz')
test={}
def put(key,k,v,f,uv,color,slot):
    m=bpy.data.meshes.new(key);m.from_pydata(v.tolist(),[],f.tolist());m.update()
    lay=m.uv_layers.new(name='Surface');lay.data.foreach_set('uv',np.asarray(uv,'f').ravel())
    attr=m.color_attributes.new(name='Stone',domain='POINT',type='FLOAT_COLOR')
    attr.data.foreach_set('color',np.c_[color,np.ones(len(v))].astype('f').ravel())
    m.materials.append(mat(k))
    m.shade_smooth()
    n,wn=normals(v,f);blend=norm(.79*wn+.21*n)
    fn=norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]))
    loop=blend[f];low=(loop*fn[:,None,:]).sum(2)<.405
    loop[low]=np.broadcast_to(fn[:,None,:],loop.shape)[low]
    m.normals_split_custom_set(loop.reshape(-1,3))
    o=bpy.data.objects.new(key,m)
    sc.collection.objects.link(o)
    o.location.x=(slot-1)*1.69
    return o
def select(slot):
    obs=[]
    for i,(g,k) in enumerate(d['keys']):
        if g!='08 Buried gallery' or k not in ('ash','band','trim','voussoir'):continue
        p,f,col,ids=[d[q+str(i)] for q in 'vfci']
        for q in np.unique(ids[(abs(p[:,0]+1.93)<.58)&(abs(p[:,1]-22.66)<.62)&(p[:,2]<-.59)]):
            v=p[ids==q]
            if v[:,2].max()>-.58 or np.ptp(v,axis=0).max()>1.62:continue
            if slot!=0 and k=='ash':continue
            faces=np.searchsorted(np.flatnonzero(ids==q),f[ids[f[:,0]]==q])
            colors=tint(k,v,col[ids==q],ids[ids==q])
            o=put('Ring '+str(q),k,v+[1.93,-22.66,3.02],faces,projection(k,v,faces,ids[ids==q]),colors,slot)
            o['shaft']=k=='ash'
            obs.append(o)
    return obs
def single(slot):
    grooves=slot==2
    rings=[(.37,.0),(.381,.004)]
    if grooves:
        for i in range(1,5):
            z=.37+i*.344
            rings.extend([(z-.029,.003),(z-.012,-.001),(z,-.017),(z+.012,0),(z+.029,.004)])
    rings.extend([(2.079,.004),(2.09,0)])
    pos=[];tri=[];tex=[]
    for j,(z,t) in enumerate(rings):
        x=.361+t;y=.388+t;b=.031
        for u,w in [(-x+b,-y),(x-b,-y),(x,-y+b),(x,y-b),(x-b,y),(-x+b,y),(-x,y-b),(-x,-y+b)]:
            pos.append([u,w,z])
        if j==0:continue
        for l in range(8):
            a=8*j+l-8;b0=8*(j-1)+(l+1)%8
            tri.extend([(a,b0,b0+8),(a,b0+8,a+8)])
            horizontal=(l//2)*.24
            U=horizontal;V=U+(.229 if l%2==0 else .015)
            lo=(rings[j-1][0]-.37)/1.72;hi=(z-.37)/1.72
            tex.extend([[(U,lo),(V,lo),(V,hi)],[(U,lo),(V,hi),(U,hi)]])
    last=(len(rings)-1)*8
    for j in range(1,7):
        tri.extend([(0,j+1,j),(last,last+j,last+j+1)])
        tex.extend([[(0,0),(.1,0),(0,.1)]]*2)
    a=np.array(pos)
    if grooves:a+=tooling(a,4.173)*.85
    color=np.full_like(a,[.349,.339,.321])
    result=put('Carved' if grooves else 'Mapped','course',a,np.array(tri),np.array(tex),color,slot)
    result['shaft']=True
    return result
for i in range(3):
    obs=select(i)
    if i:obs.append(single(i))
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    name=['Masonry','Mapped','Relief'][i]
    test[name]={'total':sum(len(o.data.polygons) for o in obs),'shaft':sum(len(o.data.polygons) for o in obs if o['shaft']),'shaft_objects':sum(int(o['shaft']) for o in obs)}
    if i:
        bpy.ops.object.join()
    obs=[o for o in sc.objects if o.select_get()]
    test[name]['objects']=len(obs)
    for o in obs:o.name=name+' '+o.name
print('SHAFT',test)
(out/'compare.json').write_text(json.dumps(test,indent=2))
bpy.ops.mesh.primitive_plane_add(size=90,location=(0,0,-.013))
floor=bpy.context.object
m=bpy.data.materials.new('Slate');m.diffuse_color=(.044,.049,.057,1);floor.data.materials.append(m)
def light(x,y,z,at,power,size,col):
    bpy.ops.object.light_add(type='AREA',location=(x,y,z))
    ob=bpy.context.object;ob.rotation_euler=(Vector(at)-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.data.energy=power;ob.data.size=size;ob.data.color=col
light(-2,-4,5,(0,0,1.2),424,5,(1,.86,.72))
light(2.4,1.8,4.4,(0,0,1.22),589,4,(.68,.78,1))
bpy.ops.object.camera_add(location=(2.51,-11.33,4.31))
c=bpy.context.object;sc.camera=c;c.rotation_euler=(Vector((0,0,1.19))-c.location).to_track_quat('-Z','Y').to_euler()
c.data.type='ORTHO';c.data.ortho_scale=5.64
for name,w,h in [('Piers',2100,1200),('Tactical',240,138)]:
    sc.render.resolution_percentage=100;sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
from pier_profile import game_column
for ob in list(sc.objects):
    if ob.type=='MESH' and ob!=floor:ob.hide_render=not ob.name.startswith('Masonry')
game=game_column(put)
game.location.x=1.69
sc.camera.data.ortho_scale=3.63
for ob in sc.objects:
    if ob.name.startswith('Masonry'):ob.location.x=-.897
game.location.x=.897
for name,w,h in [('Economy',1800,1540),('EconomyFar',166,142)]:
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=game;game.select_set(True);game.location.x=0.
bpy.ops.export_scene.gltf(filepath=str(out/'Pier.glb'),use_selection=True,export_format='GLB',export_vertex_color='ACTIVE')
test['Game']={'total':len(game.data.polygons),'objects':1,'materials':len(game.data.materials)}
(out/'compare.json').write_text(json.dumps(test,indent=2))
for ob in sc.objects:
    ob.hide_render=False
    if ob.name.startswith('Masonry'):ob.location.x=-1.69
game.location.x=3.38
c.location.x+=.845;sc.camera.data.ortho_scale=7.21
sc.render.resolution_x=2300;sc.render.resolution_y=1100
sc.render.filepath=str(out/'All.png');bpy.ops.render.render(write_still=True)
sc.render.filepath='//All.png'
bpy.context.preferences.filepaths.save_version=0
for window in bpy.data.screens:
    for area in window.areas:
        if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.shading.type='MATERIAL';area.spaces.active.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Pier.blend'),compress=True)
