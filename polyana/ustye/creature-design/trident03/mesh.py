"""Count connected surfaces and terminal features under the thorax in Pixal glTF axes."""
from pathlib import Path
import sys
import json
import hashlib
import struct
import numpy as np
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'comfy/pixal_orc'))
from mesh_check import check


def geometry(path):
    with path.open('rb') as f:
        header=struct.unpack('<4sIII4s',f.read(20))
        assert header[:3]==(b'glTF',2,path.stat().st_size)
        doc=json.loads(f.read(header[3]))
        assert f.read(8)[4:]==b'BIN\x00'
        start=f.tell()
        def array(i):
            a=doc['accessors'][i]
            v=doc['bufferViews'][a['bufferView']]
            w={'SCALAR':1,'VEC3':3,'VEC2':2,'VEC4':4}[a['type']]
            dt=np.dtype({5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
            assert v.get('byteStride',w*dt.itemsize)==w*dt.itemsize
            f.seek(start+v.get('byteOffset',0)+a.get('byteOffset',0))
            return np.fromfile(f,dt,w*a['count']).reshape(-1,w)
        mesh,=doc['meshes']
        prim,=mesh['primitives']
        attrs={k:array(i) for k,i in prim['attributes'].items()}
        tri=array(prim['indices']).reshape(-1,3)
    verts=attrs['POSITION']
    assert np.isfinite(verts).all() and tri.max()<len(verts)
    p,inv=np.unique(verts,axis=0,return_inverse=True)
    return p,inv[tri],attrs,inv,tri


def groups(p,tri):
    n=len(p)
    pairs=(tri.ravel(),np.roll(tri,-1,axis=1).ravel())
    matrix=coo_matrix((np.ones(tri.size,'u1'),pairs),shape=(n,n)).tocsr()
    count,label=connected_components(matrix,directed=False)
    return label


def measure(path):
    info=check(path)
    p,tri,*_=geometry(path)
    conn=groups(p,tri)
    info.update(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                extent=np.ptp(p,axis=0).tolist(),components=np.bincount(conn).tolist(),sections=[])
    for h in [.135,.165,.195]:
        level=p[:,1].min()+h*np.ptp(p[:,1])
        ids,e=np.unique(tri[(p[:,1]<level)[tri].all(1)],return_inverse=True)
        a=p[ids]
        labels=groups(a,e.reshape(-1,3))
        parts=[]
        for i,count in enumerate(np.bincount(labels)):
            q=a[labels==i]
            if count<30 or q[:,1].min()>level-.04:continue
            parts.append(dict(vertices=int(count),lo=q.min(0).tolist(),hi=q.max(0).tolist(),center=q.mean(0).tolist()))
        feet=[c for c in parts if abs(c['center'][0])>.1]
        info['sections'].append(dict(height=float(level),feet=len(feet),masses=parts))
    return info


if __name__=='__main__':
    data=measure(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(data,indent=2))
    print(data['sha256'][:12],data['triangles'],data['components'][:10],'legs',[s['feet'] for s in data['sections']],
          'edges',data['boundary_edges'],data['edges_over_two'])
    print('bottom',np.round([a['center'] for a in data['sections'][1]['masses']],3))
