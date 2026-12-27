"""Audit large disconnected sculpt layers in isolation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from interference import *

def inspect(root):
    meta=read(root/'master.json')
    with np.load(root/'master.npz') as data:m={k:data[k] for k in ('v','f')}
    hits=[]
    detached=[]
    for p in meta['parts']:
        k=p['point']
        i=p['start']
        faces=m['f'][i:i+p['faces']]-k
        points=m['v'][k:k+p['count']]
        assert np.isfinite(points).all() and points[:,2].min()>-.01,p['name']
        e=np.vstack((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]])).astype(np.int64)
        ids=np.sort(e)
        assert np.all(np.unique(ids[:,0]*len(points)+ids[:,1],return_counts=True)[1]==2)
        q=tree(points,faces.tolist())
        bad=[(a,b) for a,b in q.overlap(q) if a<b and not set(faces[a]).intersection(faces[b])]
        if bad:hits.append((p['name'],len(bad),bad[:4]))
        del q
    print(root.name,len(meta['parts']),len(m['f']),hits[:12],flush=True)
    write(root/'dense.json',dict(faces=len(m['f']),solids=len(meta['parts']),hits=hits))

for d in sys.argv[sys.argv.index('--')+1:]:inspect(Path(d))
