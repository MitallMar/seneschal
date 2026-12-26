"""Independent check of packed proofs and the actual skinned GLBs (Blender 5.2)."""
import bpy,json,struct,sys
import numpy as np
from pathlib import Path
C=Path(bpy.data.filepath)
def attr(col,prop,n=1,dtype='f'):
    out=np.empty(len(col)*n,dtype=dtype)
    col.foreach_get(prop,out)
    return out.reshape(-1,n) if n!=1 else out
def proof():
    master=C.stem=='Proof-Master'
    meshes=[o.data for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(meshes)==(16 if master else 1)
    assert all(len(m.materials)==1 and m.materials[0].name=='Hound' for m in meshes)
    assert all(m.uv_layers.active.name==('GameAtlas' if master else 'UVMap') for m in meshes)
    assert sum(len(m.loop_triangles) for m in meshes)==(2298624 if master else 48668)
    assert not bpy.utils.blend_paths(absolute=True,packed=False)
    images=[n.image for n in bpy.data.materials['Hound'].node_tree.nodes if n.type=='TEX_IMAGE']
    assert len(images)==3 and all(i.packed_file and list(i.size)==[4096,4096] for i in images)
    assert sorted(i.colorspace_settings.name for i in images)==['Non-Color','Non-Color','sRGB']
    assert master or len(bpy.data.actions)==25
    print('PACKED_OK',C.stem,[i.name for i in images],len(bpy.data.actions),'actions')
def validate(uv,idx,norm,tan):
    assert np.isfinite(uv).all() and uv.min()>0 and uv.max()<1,'UV range'
    T=uv[idx]
    a,b=T[:,1]-T[:,0],T[:,2]-T[:,0]
    area=a[:,0]*b[:,1]-a[:,1]*b[:,0]
    assert np.min(np.abs(area))>1.e-14,'UV triangle'
    assert np.max(np.abs(np.linalg.norm(norm,axis=1)-1))<.001,'Normals'
    assert np.max(np.abs(np.linalg.norm(tan[:,:3],axis=1)-1))<.001,'Tangents'
    assert set(np.unique(tan[:,3])).issubset({-1.,1.}),'Handedness'
    assert np.abs((norm*tan[:,:3]).sum(axis=1)).max()<.003,'Basis'
    return float(np.abs(area).sum()/2)
def inspect(root,lod):
    blob=(root/lod/'Hound.glb').read_bytes()
    assert blob[:4]==b'glTF'
    sz=struct.unpack_from('<I',blob,12)[0]
    data=json.loads(blob[20:20+sz])
    payload=memoryview(blob)[28+sz:]
    def decode(index):
        a=data['accessors'][index]
        view=data['bufferViews'][a['bufferView']]
        w={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        typ={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        assert 'byteStride' not in view
        offset=view.get('byteOffset',0)+a.get('byteOffset',0)
        return np.frombuffer(payload,dtype=typ,count=a['count']*w,offset=offset).reshape(-1,w)
    mesh,=data['meshes'];prim,=mesh['primitives']
    assert data['materials'][prim['material']]['name']=='Hound'
    assert len(data['skins'])==1 and len(data['animations'])==25
    idx=decode(prim['indices']).reshape(-1,3)
    uv,n,t=map(lambda x:decode(prim['attributes'][x]),['TEXCOORD_0','NORMAL','TANGENT'])
    coverage=validate(uv,idx,n,t)
    if lod=='H':
        test=uv.copy()
        test[idx[0,1]]=test[idx[0,0]]
        try:validate(test,idx,n,t)
        except AssertionError as e:assert str(e)=='UV triangle'
        else:raise AssertionError('Collapsed UV triangle passed')
    # Compare every exported triangle corner to the source before joining.
    with bpy.data.libraries.load(str(C.parent/(lod+'.blend')),link=False) as (a,b):
        b.objects=list(a.objects)
    src=[]
    for o in b.objects:
        if o.type!='MESH':continue
        m=o.data
        src.append(attr(m.uv_layers.active.data,'uv',2).reshape(-1,3,2))
    original=np.concatenate(src)
    original[:,:,1]=1-original[:,:,1]
    result=uv[idx]
    assert original.shape==result.shape
    def keys(xs):
        # Quantization is well below one 4K texel. Keep triangle membership.
        q=np.rint(xs.astype('d')*1.e7).astype(np.int64)
        return sorted(tuple(sorted(tuple(pair) for pair in tri)) for tri in q)
    assert keys(original)==keys(result),'Exported UVs changed'
    print('GLB_OK',lod,len(idx),'triangles',len(uv),'vertices',round(100*coverage,5),'% UV',len(data['animations']),'actions')
if __name__=='__main__':
    proof()
    if '--' in sys.argv:
        root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
        for lod in 'HML':inspect(root,lod)
