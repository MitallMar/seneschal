"""Check the attachment of the shield in the final measured mesh. Blender background."""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import numpy as np
import sys,json,time
src,report=map(Path,sys.argv[-2:])
data=next((src/"cache/data").glob("audit-*"))
plan=json.loads((src/"final/stage/kryazh.json").read_text("utf8"))
geo=dict(np.load(data/"imported.npz"))
p=geo["points"]
ids=geo["patch"]
w=geo["weights"]
faces=geo["faces"]
names=list(plan["bones"])
j=names.index("wedge")
part={r["name"]:np.flatnonzero(ids==i) for i,r in enumerate(plan["patches"])}
use=part["plate"]
assert np.allclose(w[use,j],1)
def tris(ix):
    return np.searchsorted(ix,faces[np.isin(faces[:,0],ix)]).tolist()
panel=BVHTree.FromPolygons(p[use].tolist(),tris(use),all_triangles=True,epsilon=0.)
result={}
for name,clip in plan["clips"].items():
    mat=np.load(data/(name+".npz"))["skin"]
    local=np.linalg.inv(mat[:,j])[:,None]@mat
    checks={}
    for label in ("plate.skull","mouth","mandible","hump.L","hump.R"):
        ix=part[label]
        polygons=tris(ix)
        q=np.c_[p[ix],np.ones(len(ix))]
        contacts=[]
        boxes=[]
        for i,m in enumerate(local):
            moved=np.einsum("vij,vj->vi",(w[ix]@m[:,:3].reshape(len(m),12)).reshape(-1,3,4),q)
            gap=moved[:,1].min()-p[use,1].max()
            boxes.append(gap)
            if gap>.000001:
                contacts.append(0)
            else:
                mobile=BVHTree.FromPolygons(moved.tolist(),polygons,all_triangles=True,epsilon=0.)
                contacts.append(len(panel.overlap(mobile)))
        checks[label]={"pairs":contacts,"min_gap_y_mm":round(float(1000*min(boxes)),3)}
    any_hit=np.any([x["pairs"] for x in checks.values()],axis=0)
    result[name]=checks
    print(name,len(mat),int(any_hit.sum()),{k:int(np.count_nonzero(v["pairs"])) for k,v in checks.items()})
report.write_text(json.dumps(result),encoding="utf-8")
