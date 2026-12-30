"""Audit the local weight change over all clips, including positions outside the sting shot."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'trident10'))
from motion import A, GLB, sha, dump

def run(model,folder,lib):
    ref=GLB(model/'Trident14.glb')
    shape=(folder/'Trident15.glb').is_file()
    filename=folder/('Trident15.glb' if shape else 'Sting.glb')
    g=GLB(filename)
    book=json.loads((model/'model.json').read_text('utf8'))
    xyz,j,w,f=g.geometry()
    x0,j0,w0,f0=ref.geometry()
    assert np.array_equal(f,f0)
    changed=(j!=j0).any(1)|(w!=w0).any(1)
    if shape:
        assert not changed.any()
        changed=(xyz!=x0).any(1)
        updated=json.loads((folder/'model.json').read_text('utf8'))
        assert updated['target']==book['target'] and updated['source']==sha(model/'Trident14.glb')
    else:assert np.array_equal(xyz,x0)
    assert np.all((j0[changed]==7).any(1))
    # Nothing but the allocation between Sting and its sheath may move to another joint.
    for joint in np.unique(np.r_[j[changed].ravel(),j0[changed].ravel()]):
        if joint in [6,7]:continue
        assert np.array_equal((w[changed]*(j[changed]==joint)).sum(1),(w0[changed]*(j0[changed]==joint)).sum(1))
    assert np.abs(w.sum(1)-1.).max()<2.e-6
    n=sum(book['parts'][k][0] for k in ('Body','BodyInside'))
    nf=sum(book['parts'][k][1] for k in ('Body','BodyInside'))
    p,ids,inv=np.unique(xyz[:n]*1000,axis=0,return_index=True,return_inverse=True)
    assert np.array_equal(j[:n],j[ids[inv]]) and np.array_equal(w[:n],w[ids[inv]])
    tri=inv[f[:nf]]
    tree=A.Tree(lib,p,tri)
    report=dict(sha=sha(filename),vertices=int(changed.sum()),clips={})
    probes=inv[np.flatnonzero(changed)]
    for name,length in book['clips'].items():
        frames=np.arange(length*4+1)/240.
        m=A.frames(g,name,frames)
        low=10000.
        faults=[]
        for i,a in enumerate(m):
            q=A.skin_subset(p,j[ids],w[ids],a)
            hit=tree.hits(q)
            if len(hit):faults.append([i/4,len(hit)])
            low=min(low,float(q[probes,1].min()))
            if shape and name=='Dive' and i in [180,218,224,228,244]:
                assert not len(A.case.intersections(q,tri))
                if i==224:
                    tip=q[inv[updated['rawTip']]]
                    assert np.linalg.norm(tip-book['target'])<.001 and abs(q[:,1].min()-tip[1])<.001
        report['clips'][name]=dict(count=len(m),faults=faults,lowMM=low)
        print(name,len(m),len(faults),faults[:1],low,flush=True)
    tree.close()
    dump(folder/'sweep.json',report)
    assert all(not c['faults'] and c['lowMM']>0 for c in report['clips'].values())
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
