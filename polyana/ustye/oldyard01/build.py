"""Import the authored Sculta geometry, lay out per-member UVs and group by visible construction phase."""
import sys, bpy, json, struct, random, math, mathutils, numpy as np, os
from mathutils import Vector,Euler
from pathlib import Path
from math import sin,cos,pi
args=sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]); base=root/'source'; out=root/'models'; views=root/'views'
models=['forge','inn','scales']
for f in [out,views,root/'work']:f.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
bpy.context.preferences.filepaths.save_version=0
rng=random.Random(2227)
r=rng.uniform
bed=Path('C:/Seneshal/Castle/Bedzin textures')
lib=Path('C:/Seneshal/Assets/textures')
# target albedo, UV size, reflectivity
wood='wood_planks_grey';stone='rock_face_03'
spec={
'oak':(wood,(80,59,44),3.7),'brown':(wood,(99,71,49),3.35),
'boards':(wood,(93,78,62),3.1),'planks':(wood,(87,64,43),3),
'faded':(wood,(59,77,73),3.2),'shingle':(wood,(76,73,69),3),
'iron':(stone,(53,53,51),1.3),'rust':(stone,(93,64,49),1.08),
'rough':('broken_wall',(114,104,89),3.5),'mason':('castle_wall_varriation',(131,123,107),4.6),
'cut':(stone,(123,115,99),1.8),'brick':('castle_brick_02_red',(133,81,56),2.72),
'smoke':('castle_brick_02_red',(67,54,46),2.36),'lime':(stone,(159,151,134),3.95),
'slate':(stone,(69,77,77),1.1),'tile':(stone,(90,66,55),1.3),
'coal':(stone,(41,36,32),1),'bale':(stone,(156,138,103),1),
'cord':(None,(87,66,45),1),'brass':(stone,(128,97,57),1.17),
'banner':(wood,(37,65,68),2.9),'glass':(None,(75,55,34),1),
'shadow':(None,(21,19,17),1),'ember':(None,(255,120,27),1),'fire':(None,(255,201,87),1),
'rock':(stone,(95,95,88),3.41),'mud':('dry_mud_field_001',(102,88,73),4.3),
'traces':('muddy_tracks',(95,77,61),7.2),'grass':(None,(91,85,49),1),
'needles':(None,(40,54,46),1),'birch':(None,(85,79,41),1),'yard':('cobblestone_floor_13',(117,108,94),4.41)
}
cache={};materials={}
def bitmap(name,norm=False):
    key=name+('_n' if norm else '')
    if key in cache:return cache[key]
    folder=(lib if name in [wood,stone] else bed)/name
    matches=list(folder.glob('*nor_gl*.jpg' if norm else '*diff*.jpg'))
    if not matches:return None
    raw=bpy.data.images.load(str(matches[0]),check_existing=True)
    raw.colorspace_settings.name='Non-Color'
    raw.scale(1024,1024)
    if not norm:
        # Keep the photographed grain, colour variation comes from the material and per-member tint.
        a=np.empty(1024*1024*4,np.float32);raw.pixels.foreach_get(a);a=a.reshape((-1,4))
        rgb=a[:,:3];L=rgb.mean(axis=1,keepdims=True)
        a[:,:3]=np.clip(.727+(L-L.mean())*(1.78 if name==wood else 1.16)+.34*(rgb-L),.155,1.)
        raw.pixels.foreach_set(a.ravel())
    raw.filepath_raw=str(root/'work'/(key+'.jpg'))
    raw.file_format='JPEG';raw.save()
    bpy.data.images.remove(raw)
    im=bpy.data.images.load(str(root/'work'/(key+'.jpg')))
    if norm:im.colorspace_settings.name='Non-Color'
    im.pack();im.filepath='//maps/'+key+'.jpg'
    cache[key]=im
    return im
def tint(k):
    return tuple(min(1,(v/(190 if spec[k][0] else 255))**2.16) for v in spec[k][1])
def mat(k):
    if k in materials:return materials[k]
    name,col,scale=spec[k]
    m=bpy.data.materials.new('SY | '+k);materials[k]=m;m.use_nodes=True
    nd=m.node_tree.nodes;wire=m.node_tree.links.new
    bs=nd.get('Principled BSDF');bs.location=(100,100)
    bs.inputs['Roughness'].default_value={'iron':.42,'brass':.4,'glass':.28,'rust':.59,'slate':.68}.get(k,.84)
    bs.inputs['Metallic'].default_value={'iron':.72,'brass':.69,'rust':.43}.get(k,0)
    vc=nd.new('ShaderNodeVertexColor');vc.layer_name='Wear';vc.location=(-690,360)
    if name:
        im=nd.new('ShaderNodeTexImage');im.image=bitmap(name);im.location=(-690,65)
        mix=nd.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.location=(-279,266)
        wire(vc.outputs[0],mix.inputs[2]);wire(im.outputs[0],mix.inputs[1]);wire(mix.outputs[0],bs.inputs['Base Color'])
        norm=bitmap(name,True)
        if norm:
            nm=nd.new('ShaderNodeTexImage');nm.image=norm;nm.location=(-690,-230)
            n=nd.new('ShaderNodeNormalMap');n.location=(-280,-160)
            n.inputs[0].default_value=.18 if k in ('lime','tile','bale') else (.68 if name==wood else .49)
            wire(nm.outputs[0],n.inputs[1]);wire(n.outputs[0],bs.inputs['Normal'])
        else:
            bump=nd.new('ShaderNodeBump');bump.location=(-230,-81);bump.inputs['Distance'].default_value=.06;bump.inputs['Strength'].default_value=.62
            wire(im.outputs[0],bump.inputs['Height']);wire(bump.outputs[0],bs.inputs['Normal'])
    else:wire(vc.outputs[0],bs.inputs['Base Color'])
    if k in ['ember','fire','glass']:
        bs.inputs['Emission Color'].default_value={'ember':(1,.173,.013,1),'fire':(1,.51,.092,1),'glass':(1,.426,.11,1)}[k]
        bs.inputs['Emission Strength'].default_value={'ember':2.8,'fire':5.4,'glass':.053}[k]
    m.diffuse_color=(*tint(k),1)
    return m
def glb(path):
    data=path.read_bytes()
    length=struct.unpack_from('<I',data,12)[0];g=json.loads(data[20:20+length]);start=28+length
    def read(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
        n={'SCALAR':1,'VEC3':3}[a['type']]
        assert v.get('byteStride') in (None,12)
        dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        return np.frombuffer(data,dtype=dtype,offset=start+v.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*n).reshape(-1,3)
    for node in g['nodes']:
        if 'mesh' not in node:continue
        assert 'matrix' not in node
        a,b,c,w=node.get('rotation',(0,0,0,1))
        transform=np.array(mathutils.Quaternion((w,a,b,c)).normalized().to_matrix()) @ np.diag(node.get('scale',(1,1,1)))
        for prim in g['meshes'][node['mesh']]['primitives']:
            vv=read(prim['attributes']['POSITION'])@transform.T+np.array(node.get('translation',[0,0,0]))
            if 'extras' in node and 'sculta' in node['extras']:
                delta=np.max(np.abs(np.ptp(vv,axis=0)[[0,2,1]]-node['extras']['sculta']['size']))
                assert delta<.001,(node['name'],delta)
            yield node.get('name',''),[(float(x),float(-z),float(y)) for x,y,z in vv],read(prim['indices']).tolist()
def make(name,seq,coll):
    V=[];F=[];U=[];C=[];K=[];ids={}
    for verts,faces,k,axis,val in seq:
        index=ids.setdefault(k,len(ids));s=spec[k][2];rgb=tint(k)
        woody=spec[k][0]==wood
        if woody and axis:
            direction=Euler(tuple(math.radians(t) for t in axis[1:])).to_matrix().col[axis[0]]
        else:direction=None
        v0=len(V);V.extend(verts)
        offset1,offset2=(r(0,1),r(0,1)) if k not in ('rough','mason','brick','smoke') else (0,0)
        vv=[Vector(q) for q in verts]
        for x,y,z in verts:
            tone=val*(.6+.4*min(1,max(0,z*.95))) if k not in ('rock','mud','yard','grass') else val
            if k in ('tile','slate','shingle','boards','brown','lime','cut','mason'):
                tone*=.852+.119*sin(1.48*x-1.782*y+z*.8)+.123*sin(3.21*y+2.43*x-z*.62)
            if name.startswith('forge_') and k in ('brick','rough','cut','smoke','oak','boards'):
                tone*=1-.62*max(0,1-math.hypot(x+2.27,y+.23)/2.93)*min(1,max(0,z*.69))
                if z>7.23:tone*=.44
            C.extend([min(1,c*tone) for c in rgb]+[1.])
        for a,b,c in faces:
            N=(vv[b]-vv[a]).cross(vv[c]-vv[a])
            if N.length_squared<1e-18:raise RuntimeError(('degenerate',name,k))
            N.normalize()
            if direction is not None and abs(N.dot(direction))<.96:
                u=N.cross(direction).normalized();v=u.cross(N).normalized()
            elif abs(N.z)>.94:u=Vector((1,0,0));v=Vector((0,1,0))
            else:u=Vector((-N.y,N.x,0)).normalized();v=N.cross(u).normalized()
            for j in [a,b,c]:U.extend([u.dot(vv[j])/s+offset1,v.dot(vv[j])/s+offset2])
            K.append(index);F.append((a+v0,b+v0,c+v0))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(V,[],F);mesh.update()
    assert not mesh.validate(),name
    for k in ids:mesh.materials.append(mat(k))
    mesh.polygons.foreach_set('material_index',np.asarray(K,np.int32))
    mesh.uv_layers.new(name='Weather').data.foreach_set('uv',np.asarray(U,np.float32))
    attr=mesh.color_attributes.new(name='Wear',type='BYTE_COLOR',domain='POINT');attr.data.foreach_set('color',np.asarray(C,np.float32));mesh.color_attributes.active_color=attr
    ob=bpy.data.objects.new(name,mesh);coll.objects.link(ob)
    return ob
allparts={}
def build(name):
    data=json.loads((base/(name+'.json')).read_text('utf8'));blocks={}
    for f in data['files']:
        for p,v,faces in glb(base/f):
            block,k,axis,t=data['meta'][int(p[1:])]
            blocks.setdefault(block,[]).append((v,faces,k,axis,t))
    coll=bpy.data.collections.new(name);sc.collection.children.link(coll)
    allparts[name]={b:make(name+'_'+b,seq,coll) for b,seq in blocks.items()}
    assert sum(len(o.data.polygons) for o in coll.objects)==data['tris']
    print('ASSEMBLED',name,data['tris'],len(blocks),flush=True)
def active(name,mode='full'):
    pieces=set(allparts[name])
    if name=='forge':
        built=['Foot','Frame','Truss','Hearth','Stack','Roof','Slats','Closed','Patch','Fire','Tools','Repair','Fuel','Mill','Temper','Stoke']
        variants={'foot':built[:1],'posts':built[:2],'rafters':built[:4],'building':built[:8],
          'start':built[:6]+built[7:11],'repair':built[:6]+built[7:14],'full':built[:6]+built[7:],'ruin':built[:6]+['Closed','Repair','Temper','Ruin']}
        pieces=set(variants[mode])
    if name=='inn':
        pieces-=({'Upper','Gallery','Top'} if mode=='start' else {'Early'})
    if name=='scales' and mode=='start':pieces-={'Bell'}
    return pieces
def configure(solo=None,mode='full'):
    bpy.ops.object.select_all(action='DESELECT')
    for name,blocks in allparts.items():
        for key,o in blocks.items():
            visible=(solo in (name,None)) and key in active(name,mode if solo==name else 'full')
            o.hide_viewport=False;o.hide_set(not visible);o.hide_render=not visible;o.select_set(visible)
    bpy.context.view_layer.update()
def export(name):
    configure(name)
    bpy.context.view_layer.objects.active=next(o for o in allparts[name].values() if o.select_get())
    bpy.ops.export_scene.gltf(filepath=str(out/(name+'.glb')),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_all_vertex_colors=True,export_vertex_color='ACTIVE',export_image_format='AUTO')
    # Each GLB opens in a single consistent state, variants are never superimposed.
    modes={'forge':['foot','posts','rafters','building','start','repair','ruin'],'inn':['start'],'scales':[]}
    for mode in modes[name]:
        configure(name,mode)
        bpy.context.view_layer.objects.active=next(o for o in allparts[name].values() if o.select_get())
        (out/'states').mkdir(exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=str(out/'states'/(name+'_'+mode+'.glb')),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_all_vertex_colors=True,export_vertex_color='ACTIVE')
    configure(name,'full')
    if name!='scales':
        for ob in allparts[name].values():ob.hide_set(False);ob.hide_render=False;ob.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(root/'work'/(name+'_all.glb')),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_all_vertex_colors=True,export_vertex_color='ACTIVE')
def save(dest):
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
for name in models:build(name)
for name in models:export(name)
configure()
for name,blocks in allparts.items():
    for ob in blocks.values():ob.location.x={'forge':-16,'inn':.46,'scales':15.48}[name]
bpy.ops.object.select_all(action='DESELECT')
save(out/'OldYard.blend')
