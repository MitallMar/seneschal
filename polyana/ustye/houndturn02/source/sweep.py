"""One-factor elbow plane test in memory. Uses matrices from Godot; changes no assets."""
from pathlib import Path
import sys,json
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Quaternion,Vector
home=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(sys.argv[sys.argv.index('--')+1]).resolve()))
from ground import read_skin
groups=json.loads((home/'review/regions.json').read_text())
ref=json.loads((home/'review/chest.json').read_text())
meta,mat,_,_,weights=read_skin(home/'50-trials/Hound')
origins=np.array([[.168,.704,-.46,1],[.17,.468,-.24,1],[.158,.166,-.406,1],[.158,.061,-.438,1]])
def smooth(t):
    x=min(1,max(0,t))
    return x*x*(3-2*x)
results={}
def positions(s,k,deg):
    # A gentle ramp between successive unsupported frames. Independent per forelimb.
    first,last=(14,46) if s=='L' else (15,47)
    g=smooth((k/4-first)/6)*smooth((last-k/4)/6)
    if not g or not deg:return mat[k]
    data=mat[k].copy().reshape(-1,4,3)
    idx=11 if s=='L' else 16
    bind=origins.copy()
    if s=='L':bind[:,0]*=-1
    pos=[Vector(b@data[idx+i]) for i,b in enumerate(bind)]
    q=Quaternion((pos[3]-pos[0]).normalized(),np.radians(deg*g*(1 if s=='L' else -1)))
    nxt=[pos[0]+q@(v-pos[0]) for v in pos]
    for i in range(3):
        delta=(pos[i+1]-pos[i]).rotation_difference(nxt[i+1]-nxt[i])
        rot=data[idx+i,:3]@np.array(delta.to_matrix()).T
        data[idx+i,:3]=rot
        data[idx+i,3]=np.array(nxt[i])-bind[i,:3]@rot
    return data.reshape(-1,3)
main="leapLeft360"
ref=ref[main]
off,length=meta['clips'][main]
mat=mat[off:off+length]
for s in 'LR':
    rows=results[s]={}
    parts=['elbow'+s,'fore'+s]
    for deg in [0,1,2,3,4,5,6,8,10]:
        counts={part:[] for part in parts}
        for k in range(120,162) if s=="L" else range(71,90):
            p=weights@positions(s,k,deg)
            body=BVHTree.FromPolygons(p.tolist(),groups['body'],all_triangles=True)
            for part in parts:
                obj=BVHTree.FromPolygons(p.tolist(),groups[part],all_triangles=True)
                counts[part].append(len(body.overlap(obj)))
        rows[deg]=counts
        stats=[]
        for part in parts:
            span=slice(120,162) if s=='L' else slice(71,90)
            a=np.array(ref['Original'][part][span]);v=np.array(counts[part])
            if not deg:assert np.array_equal(v,ref['Hound'][part][span])
            stats.append([int(np.sum((a==0)&(v>0))),int(np.sum(v>0)),int(v.max()),int(v.sum())])
        print(s,deg,stats,flush=True)
(home/'review/sweep.json').write_text(json.dumps(results))
print("PASS sweep")
