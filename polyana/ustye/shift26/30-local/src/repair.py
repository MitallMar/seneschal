"""Remove isolated opposite-winding duplicates only. Reject any new boundary."""
from pathlib import Path
import numpy as np
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
import sys
sys.path.insert(0,str(Path(__file__).parent))
from clay import GLB,mesh_check,sha,load,save,components,supports
def repair(src,dst):
    g=GLB(src)
    j=g.j
    sorted_faces,inv,counts=np.unique(np.sort(g.f,axis=1),axis=0,return_inverse=True,return_counts=True)
    mask=counts[inv.ravel()]==1
    bad=np.flatnonzero(~mask)
    assert len(bad)==2 and len(sorted_faces)==len(g.f)-1
    a,b=g.f[bad]
    assert any(np.array_equal(a,np.roll(b[::-1],i)) for i in range(3))
    keep,indices=np.unique(g.f[mask],return_inverse=True)
    idx=indices.astype(g.f.dtype).ravel()
    assert len(keep)+3==len(g.v)
    assert len(j['accessors'])==5 and g.p['indices']==1
    newbuf=bytearray()
    for i,view in enumerate(j['bufferViews']):
        if i<5:
            acc=j['accessors'][i]
            assert acc['bufferView']==i and acc.get('byteOffset',0)==0
            values=idx if i==1 else g.read(i,int(acc['type'][-1]))[keep]
            acc['count']=len(values)
            data=values.tobytes()
        else:
            start=view.get('byteOffset',0)
            data=g.buf[start:start+view['byteLength']]
        view['byteOffset']=len(newbuf)
        view['byteLength']=len(data)
        newbuf+=data
        newbuf+=b'\0'*(-len(data)%4)
    j['buffers'][0]['byteLength']=len(newbuf)
    g.buf=newbuf
    g.write(dst)
    result=mesh_check.check(dst)
    assert result['boundary_edges']==result['edges_over_two']==result['collapsed_edges']==0
    q=GLB(dst)
    assert np.array_equal(q.v[q.f],g.v[g.f[mask]]) and np.array_equal(q.n[q.f],g.n[g.f[mask]])
    result.update(removed_indices=bad.tolist(),duplicate_xyz_gltf=g.v[a].tolist(),source_sha256=sha(src),processed_sha256=sha(dst),dimensions_blender=np.ptp(q.v,axis=0)[[0,2,1]].tolist(),components=components(q.v,q.f))
    x,inv=np.unique(q.v,axis=0,return_inverse=True)
    f=inv.ravel()[q.f]
    edge=coo_matrix((np.ones(f.size,dtype=np.uint8),(f.ravel(),np.roll(f,1,1).ravel())),shape=(len(x),len(x)))
    count,labels=connected_components(edge,directed=False)
    assert count==2
    body,claw=map(lambda i:x[labels==i],np.argsort(np.bincount(labels))[::-1])
    gap,ix=cKDTree(body).query(claw)
    result['claw_nearest_vertices_m']=float(gap.min())
    result['closest_pair_gltf']=[body[ix[gap.argmin()]].tolist(),claw[gap.argmin()].tolist()]
    result['claw_min_gltf']=claw.min(0).tolist()
    result['claw_max_gltf']=claw.max(0).tolist()
    result['tips']=supports(q.v,q.f,.071)
    save(dst.parent/'mesh.json',result)
    print(result)
if __name__=='__main__':repair(Path(sys.argv[1]),Path(sys.argv[2]))
