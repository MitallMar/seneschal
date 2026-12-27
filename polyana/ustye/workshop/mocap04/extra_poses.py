"""Only after frozen evaluation. A fresh sampling of 512+96 independent F03 poses."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from crab import *
from synth import random_poses
from guard import signature,nearest
from score import keys
from time import perf_counter
from concurrent.futures import ThreadPoolExecutor

def guard_extra(base,poses):
    ref=[]
    for tag,rec in keys(base).items():
        r=Rig(base,rec["asset"])
        a=load(base/"vault"/r.key/(rec["clip"]+".npz"))
        D=Rotation.from_matrix(a["G"].reshape(-1,3,3)).as_matrix().reshape(a["G"].shape)@tr(r.G)
        ref.append(signature(r,D,a["P"]).reshape(-1,135))
    ref=np.vstack(ref)
    prior=[]
    donor=Rig(base,"F01")
    for label in ("valid","check","train"):
        p=load(base/"corpus"/label/"poses.npz")
        prior.append(signature(donor,p["D"],p["P"]).reshape(-1,135))
    out={}
    for part in ("check","train"):
        x=poses[part]
        dist=nearest(x[0],ref)
        cross=nearest(x[0],np.vstack(prior))
        keep=(dist>.035)&(cross>.025)
        prior.append(x[:,keep].reshape(-1,135))
        out[part]=dict(n=int(keep.sum()),min_m=dist[keep].min(),prior_m=cross[keep].min(),selected=np.flatnonzero(keep))
    return out

def make(base):
    start=perf_counter()
    folder=base/"adapt"
    assert (base/"metrics/poses.csv").exists()
    donor=Rig(base,"F01")
    r=Stage(base,"F03")
    split={"check":(496231,96),"train":(496257,512)}
    pack={}
    poses={}
    for part,(seed,n) in split.items():
        D,P=random_poses(donor,seed,n)
        P=r.fk(D,P[:,1])
        pack[part]=D,P
        poses[part]=signature(r,D,P)
    accepted=guard_extra(base,poses)
    out={}
    for part,(seed,n) in split.items():
        where=folder/"corpus"/part
        where.mkdir(exist_ok=False,parents=True)
        D,P=pack[part]
        snap=accepted[part]
        write(where/"selection.json",snap)
        uv=[];vis=[];offset=[0]
        def frame(i):
            return list(r.frames(D[i],P[i],448))
        with ThreadPoolExecutor(4) as pool, (where/"rgb.pack").open("xb") as file:
            for rows in pool.map(frame,snap["selected"]):
                for img,u,v in rows:
                    ok,png=cv2.imencode(".png",img,[cv2.IMWRITE_PNG_COMPRESSION,1])
                    assert ok
                    file.write(png.tobytes())
                    offset.append(file.tell())
                    uv.append(u);vis.append(v)
        save(where/"labels.npz",uv=uv,visible=vis,size=np.full(len(uv),448),offset=offset)
        write(where/"info.json",dict(n=len(uv),seed=seed,
              sha={f:digest(where/f) for f in ("rgb.pack","labels.npz","selection.json")}))
        out[part]=dict(n=snap["n"],selection=digest(where/"selection.json"),min_m=snap["min_m"],other_m=snap["prior_m"])
    write(folder/"logs/guard.json",dict(splits=out,seconds=perf_counter()-start))
    print("EXTRA",out,flush=True)

if __name__=="__main__":
    make(Path(sys.argv[1]))
