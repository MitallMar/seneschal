"""Additional test on the connected sleeve of each forelimb. Exclude anatomical joins and UV seams."""
from pathlib import Path
import sys,json,numpy as np
from mathutils.bvhtree import BVHTree
home=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(sys.argv[sys.argv.index('--')+1]).resolve()))
from ground import read_skin
def collision(v,f):
    tree=BVHTree.FromPolygons(v.tolist(),f,all_triangles=True,epsilon=0.)
    return [(i,j) for i,j in tree.overlap(tree) if i<j and not set(f[i]).intersection(f[j])]
toy=np.array([[0,0,0],[1,0,0],[0,1,0],[.1,.1,-1],[.1,.1,1],[.3,.3,1]])
assert collision(toy,[[0,1,2],[3,4,5]])==[(0,1)]
toy[3,2]=.5
assert not collision(toy,[[0,1,2],[3,4,5]])
result={}
faces=np.fromfile(home/'50-trials/tracks02/Hound.bin','<i4').reshape(-1,3)
for tag in ['Hound02','Original']:
    data,mat,_,rest,weights=read_skin(home/'50-trials'/tag)
    for s,idx in [('L',13),('R',18)]:
        w=weights[:,3::4]
        use=(w[:,idx]>.0001)
        ring=faces[use[faces].any(axis=1)]
        # Enlarge the patch with adjacent rings on the same connected tube.
        for _ in range(2):
            ring=faces[np.isin(faces,np.unique(ring)).any(1)]
        ids,inv=np.unique(ring.ravel(),return_inverse=True)
        _,select,mapping=np.unique(np.round(rest[ids],5),axis=0,return_index=True,return_inverse=True)
        ids=ids[select]
        local=mapping[inv].reshape(-1,3).tolist()
        assert not collision(rest[ids],local)
        pos=weights[ids]
        print(tag,s,len(ids),len(local),'y range',rest[ids,1].min(),rest[ids,1].max())
        for name,(offset,n) in data['clips'].items():
            if tag=='Original' and not name.startswith('leap'):continue
            bad=[]
            for j,points in enumerate(pos@mat[offset:offset+n]):
                crosses=collision(points,local)
                if crosses:
                    i,k=crosses[0]
                    bad.append([j/4,len(crosses),ring[i].tolist(),ring[k].tolist()])
            if bad:print(tag,name,s,len(bad),'worst',max(bad,key=lambda r:r[1]))
            result.setdefault(tag,{}).setdefault(name,{})[s]=bad
(home/'review/cross.json').write_text(json.dumps(result))
print('PASS patch test')
