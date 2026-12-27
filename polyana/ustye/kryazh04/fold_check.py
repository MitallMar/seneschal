"""Focused BVH check on imported skin at selected keys and measured extrema."""
import numpy as np
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intersections import hits,BVHTree

root=Path(sys.argv[-1])
report=json.loads((root/"checks/report.json").read_text("utf8"))
plan=json.loads((root/"plan.json").read_text("utf8"))
data=np.load(root/"surface.npz")
p=data["p"]
faces=data["f"]
observed=np.load(root/"checks/observed.npz")
idx=np.unique(observed["orig"],return_index=True)[1]
w=observed["w"][idx]
tags=data["tags"]
pts=np.c_[p,np.ones(len(p))]
main=faces[tags[faces[:,0]]==0]
plate=faces[tags[faces[:,0]]==1]
out={}
for name,clip in plan["clips"].items():
    motion=np.load(root/"checks"/(name+".npz"))
    matrices=motion["mat"]
    samples={0,len(matrices)-1,len(matrices)//2}
    samples.update(4*x for x in clip["events"].values())
    for test in ("mesh_sink_mm","strain","pad_mm","area_loss"):
        item=report["worst"][test]
        if item["clip"]==name:samples.add(item["sample"])
    for k in sorted(samples):
        m=matrices[k]
        pos=np.einsum("ijk,ik->ij",(w@m[:,:3].reshape(-1,12)).reshape(-1,3,4),pts)
        pairs=hits(pos,main)
        v=pos.tolist()
        t=BVHTree.FromPolygons(v,main.tolist(),all_triangles=True)
        a=BVHTree.FromPolygons(v,plate.tolist(),all_triangles=True)
        links=t.overlap(a)
        out[f"{name}.{k}"]=dict(folds=len(pairs),plate=len(links))
        if len(pairs):out[f"{name}.{k}"]["first"]=pos[main[pairs[0,0]]].mean(0).round(3).tolist()
(root/"checks/folds.json").write_text(json.dumps(out,indent=2),encoding="utf8")
print("FOLDS",len(out),sum(x["folds"]>0 for x in out.values()),min(x["plate"] for x in out.values()))
