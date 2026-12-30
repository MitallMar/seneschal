"""Cross-reader correspondence after a fresh load of the Blender study."""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import sys
import json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit

def run(folder,trace):
    g=audit.GLB(folder/'Trident04.glb')
    data=np.load(trace/'samples.npz')
    frame=data['frames']
    motions=[]
    for f in frame:
        name='Stow' if f<90 else 'Deploy'
        t=min(f if f<90 else f-90,audit.w.LENGTHS[name])/60
        motions.append((g.forward(name,[t])@g.bind)[0])
    rows={}
    for node in g.nodes:
        if 'mesh' not in node:continue
        tag=node['name']
        a=g.doc['meshes'][node['mesh']]['primitives'][0]['attributes']
        x=g.array(a['POSITION']).astype(float)
        j=g.array(a['JOINTS_0'])[:,0]
        v=data[tag]
        def points(m):
            return audit.w.k.act(m[j,:3,:3],x)+m[j,:3,3]
        p0=points(motions[0])
        b0=v[0]
        correspondence=cKDTree(p0).query(b0)[1]
        inverse=cKDTree(b0).query(p0)[1]
        err=[]
        for m,b in zip(motions,v):
            p=points(m)
            d=max(audit.w.k.norm(p[correspondence]-b).max(),audit.w.k.norm(b[inverse]-p).max())
            err.append(float(d)*1000)
        rows[tag]=[max(err),float(frame[np.argmax(err)]),len(inverse),len(correspondence)]
    print('mm',sorted(rows.items(),key=lambda i:-i[1][0])[:5])
    assert len(rows)==16
    (trace/'errors.json').write_text(json.dumps(rows,indent=2))
    assert max(a[0] for a in rows.values())<.1

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
