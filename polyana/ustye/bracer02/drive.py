"""Embed eight optional strap corrections in a duplicate GLB. The input stays byte-identical.
GLB positions use metres, Y up. Fit masks are transferred by matched corners within 0.1 micron.
"""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import struct,json,sys
from straps import modes,pieces,ORDER
from arm import Glb
from glb import YUP,vec
SCALE=8.
def slopes(p,labels):
    return np.stack([(modes(p+a,labels)-modes(p-a,labels))/.04 for a in np.eye(3)*.02],axis=-1)
def write(src,raw,dst):
    v,f,labels,groups=pieces(raw)
    g=Glb(src);j=g.j
    p,t=g.mesh()
    err,match=cKDTree(v).query(p)
    assert err.max()<.0001 and len(np.unique(match))==len(v)
    # Triangle correspondences prevent an accidental swap between nearby surfaces.
    keys=lambda x:sorted(tuple(sorted(u)) for u in x.tolist())
    assert keys(match[t])==keys(f)
    controls=modes(v,labels)[match]
    deriv=slopes(v,labels)[match]
    mesh=j['meshes'][0];prim=mesh['primitives'][0];a=prim['attributes']
    normal=g.arr(a['NORMAL'])@YUP.T;tangent=g.arr(a['TANGENT'])[:,:3]@YUP.T
    assert 'targets' not in prim and 'weights' not in mesh
    mesh['extras']={'targetNames':ORDER,'millimetresPerUnit':SCALE}
    mesh['weights']=[0.]*len(ORDER);targets=prim['targets']=[]
    data=bytearray(g.b)
    def accessor(arr):
        arr=np.ascontiguousarray(arr@YUP,dtype='<f4')
        assert np.isfinite(arr).all()
        bi=len(j['bufferViews']);idx=len(j['accessors'])
        j['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=arr.nbytes,target=34962))
        j['accessors'].append(dict(bufferView=bi,componentType=5126,count=len(arr),type='VEC3',
            min=arr.min(0).tolist(),max=arr.max(0).tolist()))
        data.extend(arr.tobytes());return idx
    for i,k in enumerate(ORDER):
        J=np.eye(3)+SCALE*deriv[:,i]
        assert np.linalg.det(J).min()>.3
        n=vec(np.einsum('ijk,ij->ik',np.linalg.inv(J),normal))
        tan=vec(np.einsum('ijk,ik->ij',J,tangent))
        targets.append(dict(POSITION=accessor(SCALE*.001*controls[:,i]),NORMAL=accessor(n-normal),TANGENT=accessor(tan-tangent)))
    j['buffers'][0]['byteLength']=len(data)
    j['asset']['generator']='E18 | Blender 5.2.1 + Bracer02 strap controls'
    head=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode()
    head+=b' '*(-len(head)%4)
    dst.write_bytes(struct.pack('<4sIII4s',b'glTF',2,len(head)+len(data)+28,len(head),b'JSON')+head+
                      struct.pack('<I4s',len(data),b'BIN\x00')+data)
    g2=Glb(dst)
    assert np.array_equal(g2.mesh()[0],p)
    assert all(g2.block(im['bufferView'])==g.block(im['bufferView']) for im in j['images'])
    print(dst.name,len(p),len(targets),round(err.max(),6),dst.stat().st_size)
if __name__=='__main__':
    a=Path(sys.argv[1])
    d=a/'drive';d.mkdir()
    for suf in ('','_lod'):
        for name in ('steel','special'):
            k=name+suf+'.glb'
            write(a/'coat'/k,a/('raw'+suf+'.glb'),d/k)
