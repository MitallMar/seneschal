"""Embed a 2K PBR material in a standalone copy of the M motion GLB."""
from pathlib import Path
import struct,json,sys

def read(path):
    b=path.read_bytes()
    sig,v,size,js,typ=struct.unpack_from('<4sIII4s',b)
    assert (sig,v,size,typ)==(b'glTF',2,len(b),b'JSON')
    info=json.loads(b[20:20+js])
    n,tag=struct.unpack_from('<I4s',b,20+js)
    assert n+28+js==len(b) and tag==b'BIN\x00' and len(info['buffers'])==1
    assert 'uri' not in info['buffers'][0]
    return info,b[28+js:]

def padding(b,fill=b'\x00'):
    return b+fill*((-len(b))%4)

def pack(src,path):
    out=path/'Hound-M-2k-v08.glb'
    if out.exists():raise FileExistsError(out)
    info,original=read(src)
    assert len(info['materials'])==1 and info['materials'][0]['name']=='Hound'
    assert len(info['animations'])==25 and len(info['skins'])==1 and len(info['meshes'])==1
    prim,=info['meshes'][0]['primitives']
    assert prim['material']==0 and info['accessors'][prim['indices']]['count']==26792*3
    assert not any(k in info for k in ('textures','samplers','images'))
    info['images']=[]
    info['samplers']=[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}]
    info['textures']=[]
    binary=bytearray(original)
    sources=[]
    for j,key in enumerate(('albedo','normal','orm')):
        png=(path/'maps'/'2k'/(key+'.png')).read_bytes()
        assert png[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack_from('>2I2B',png,16)==(2048,2048,8,2)
        sources.append(png)
        view=len(info['bufferViews'])
        info['bufferViews'].append({'buffer':0,'byteOffset':len(binary),'byteLength':len(png)})
        info['images'].append({'name':'Hound_'+key,'bufferView':view,'mimeType':'image/png'})
        info['textures'].append({'source':j,'sampler':0})
        binary.extend(padding(png))
    info['buffers'][0]['byteLength']=len(binary)
    info['materials'][0]={
        'name':'Hound',
        'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicRoughnessTexture':{'index':2}},
        'normalTexture':{'index':1,'scale':1.0},'occlusionTexture':{'index':2,'strength':.65}}
    jb=padding(json.dumps(info,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode(),b' ')
    with out.open('xb') as f:
        f.write(struct.pack('<4sIII4s',b'glTF',2,28+len(jb)+len(binary),len(jb),b'JSON'))
        f.write(jb)
        f.write(struct.pack('<I4s',len(binary),b'BIN\x00'))
        f.write(binary)
    test,raw=read(out)
    initial,_=read(src)
    for k in initial:
        if k not in ('buffers','materials','bufferViews'):assert initial[k]==test[k],k
    assert test['bufferViews'][:-3]==initial['bufferViews'] and raw[:len(original)]==original
    for image,png in zip(test['images'],sources,strict=True):
        assert 'uri' not in image
        data=test['bufferViews'][image['bufferView']]
        off=data['byteOffset']
        assert off%4==0 and raw[off:off+data['byteLength']]==png
    print('PACK_GLTF_OK',out,out.stat().st_size,'bytes',len(test['animations']),'clips')

def check(path):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.gltf(filepath=str(path.resolve()))=={'FINISHED'}
    # Blender may also generate a small Icosphere as a bone display shape.
    obj,=[o for o in bpy.context.scene.objects if o.type=='MESH' and any(x.type=='ARMATURE' for x in o.modifiers)]
    m=obj.data
    assert len(m.loop_triangles)==26792 and len(m.materials)==1
    assert len(bpy.data.armatures)==1 and len(bpy.data.actions)==25
    assert len(m.uv_layers)==1 and any(x.type=='ARMATURE' for x in obj.modifiers)
    mats=[n.image for n in m.materials[0].node_tree.nodes if n.type=='TEX_IMAGE']
    assert len(set(mats))==3 and all(list(i.size)==[2048,2048] for i in mats)
    assert not bpy.utils.blend_paths(absolute=True,packed=False)
    print('IMPORT_GLTF_OK',path.name,len(bpy.data.actions),'clips',len(m.loop_triangles),'tris',
          [(i.name,i.colorspace_settings.name) for i in set(mats)])

if __name__=='__main__':
    if '--' in sys.argv:check(Path(sys.argv[sys.argv.index('--')+1]))
    else:pack(Path(sys.argv[1]),Path(sys.argv[2]))
