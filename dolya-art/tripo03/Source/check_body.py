"""Inspect a Tripo Studio FBX, preserving the original. Make an ordinary embedded GLB for the art viewer."""
from pathlib import Path
import bpy,bmesh,json,sys,struct,math
from mathutils import Vector
import numpy as np
from collections import Counter
src,out,work=[Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:][:3]]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
if src.suffix.lower()=='.fbx':
    assert 'FINISHED' in bpy.ops.import_scene.fbx(filepath=str(src),use_anim=False,use_image_search=False)
else:
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(src))
bpy.context.view_layer.update()
objects=[o for o in sc.objects if o.type=='MESH']
assert objects
for obj in objects:
    me=obj.data
    print('BODY',obj.name,len(me.vertices),len(me.polygons),len(me.uv_layers))
info=dict(name=src.stem,parts=[],images=[],materials=[])
bounds=[]
for im in bpy.data.images:
    if im.type in ['RENDER_RESULT','COMPOSITING']:continue
    print('IMAGE',im.name,tuple(im.size),im.colorspace_settings.name, bool(im.packed_file))
    info['images'].append([im.name,list(im.size),im.colorspace_settings.name])
for m in bpy.data.materials:
    if m.node_tree:
        names=[(n.type,[(s.name,s.links[0].from_node.type) for s in n.inputs if s.is_linked]) for n in m.node_tree.nodes]
        print('MATERIAL',m.name,str(names)[:400])
        info['materials'].append([m.name,names])
for obj in objects:
    m=obj.data
    m.calc_loop_triangles()
    vs=np.empty(len(m.vertices)*3,np.float32)
    m.vertices.foreach_get("co",vs)
    assert np.isfinite(vs).all()
    counts=Counter(len(p.vertices) for p in m.polygons)
    bm=bmesh.new();bm.from_mesh(m)
    adjacent=Counter(len(edge.link_faces) for edge in bm.edges)
    cut=sum(1 for edge in bm.edges if not edge.is_manifold)
    zero=sum(1 for f in bm.faces if f.calc_area()<1e-12)
    bm.free()
    uv=m.uv_layers.active
    uvinfo=None
    if uv:
        xy=np.empty(len(uv.data)*2,np.float32)
        uv.data.foreach_get('uv',xy)
        assert np.isfinite(xy).all()
        coords=xy.reshape(-1,2)
        uvinfo=[coords.min(0).tolist(),coords.max(0).tolist()]
    bounds.extend([obj.matrix_world@Vector(b) for b in obj.bound_box])
    info['parts'].append(dict(name=obj.name,vertices=len(m.vertices),faces=len(m.polygons),quads=counts[4],triangles=len(m.loop_triangles),other=len(m.polygons)-counts[4]-counts[3],open_edges=adjacent[1],multi_edges=sum(v for k,v in adjacent.items() if k>2),nonmanifold=cut,degenerate=zero,uv=uvinfo))
lo=Vector([min(v[k] for v in bounds) for k in range(3)])
hi=Vector([max(v[k] for v in bounds) for k in range(3)])
info.update(lo=list(lo),hi=list(hi),extent=list(hi-lo))
print('GEO',info['parts'][:1], 'EXTENT',list(hi-lo))
work.mkdir(exist_ok=True,parents=True)
report=work/(src.stem+'.json')
report.write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf-8')
dst=out/(src.stem+'.glb')
assert src!=dst
assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(dst),export_format='GLB',export_animations=False,export_cameras=False,export_materials='EXPORT',export_yup=True,export_image_format='AUTO')
with dst.open('rb') as f:
    magic,version,sz,jsz,jtype=struct.unpack('<4sIIII',f.read(20))
    assert magic==b'glTF' and version==2 and sz==dst.stat().st_size
    data=json.loads(f.read(jsz))
prims=[p for m in data['meshes'] for p in m['primitives']]
tris=sum(data['accessors'][p['indices']]['count']//3 for p in prims)
assert tris==sum(p['triangles'] for p in info['parts'])
assert not any('uri' in im for im in data.get('images',[]))
channels=[]
for mat in data.get('materials',[]):
    p=mat.get('pbrMetallicRoughness',{})
    channels.append([k for k in ('baseColorTexture','metallicRoughnessTexture','normalTexture','occlusionTexture') if k in mat or k in p])
info['glb']=dict(faces=tris,images=len(data.get('images',[])),channels=channels,uv=all('TEXCOORD_0' in p['attributes'] for p in prims))
report.write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf-8')
print('GLB_OK',src.stem,info['glb'])
