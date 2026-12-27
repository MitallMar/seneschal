"""Only after a frozen solve: join the anonymous records to the Blender reference."""
from pathlib import Path
import sys
import csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from crab import *
from gltf import slot

def csvwrite(f,rows):
    with f.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(float(v),5) if isinstance(v,(float,np.floating)) else v for k,v in row.items()})

def keys(base,verify=True):
    frozen=read(base/"solve/frozen.json")
    assert len(frozen)==80
    if verify:
        for path,h in frozen.items():
            assert digest(base/path)==h
    mapping=read(base/"vault/key.json")
    public=read(base/"films/index.json")["cases"]
    assert set(mapping)==set(public) and len(public)==10
    for tag,rec in mapping.items():
        assert rec["asset"]==public[tag]["profile"]
        assert digest(base/"vault"/rec["asset"]/(rec["clip"]+".npz"))==rec["src"]
    return mapping

def original(base,r,clip):
    a=load(base/"vault"/r.key/(clip+".npz"))
    G=a["G"][::4]
    D=Rotation.from_matrix(G.reshape(-1,3,3)).as_matrix().reshape(G.shape)@tr(r.G)
    return D,a["P"][::4]

def subset(r):
    return {"all":np.arange(M),"centres":np.arange(33),"feet":np.arange(33,41),
            "right":np.r_[13:17,41:43],"left":np.r_[29:33,43:45],"working":np.array([41]),
            "finger":np.array([42]),"legs":np.r_[1:13,17:29,33:41]}

def pixel_metrics(r,gt,pred,n,cut):
    vis=gt["visible"][:,:n]
    seen=pred["conf"][:,:n,:M]>=cut
    err=norm(pred["uv"][:,:n,:M]-gt["uv"][:,:n])
    front=gt["front"][:,:n]
    recall=[]
    for group,ix in subset(r).items():
        v=vis[:,:,ix]
        s=seen[:,:,ix]
        e=err[:,:,ix]
        # An unrelated limb at the projected centre versus self or background.
        occ=(~v)&(front[:,:,ix]!=N)&(~r.allowed[ix,front[:,:,ix]])
        q=quant(e[v&s])
        recall.append(dict(group=group,visible=int(v.sum()),read=int((v&s).sum()),
            near8=int((v&s&(e<=8)).sum()),hidden=int((~v).sum()),false=int((~v&s).sum()),
            overlap=int(occ.sum()),overlap_read=int((occ&s).sum()),p50=q[0] if q else None,
            p95=q[1] if q else None,peak=q[2] if q else None))
    return recall

def direct(r,ref,joint):
    E=1000*norm(r.markers(*ref)-joint["rays"])
    mask=joint["valid"]
    assert np.array_equal(np.isfinite(E),mask)
    rows=[]
    for group,ix in subset(r).items():
        v=mask[:,ix]
        q=quant(E[:,ix][v])
        rows.append(dict(group=group,n=v.size,tri=int(v.sum()),p50=q[0] if q else None,
                         p95=q[1] if q else None,peak=q[2] if q else None))
    return rows

def metrics(r,ref,fit):
    true=r.markers(*ref)
    pred=r.markers(*fit)
    e=1000*norm(pred-true)
    a=angle(fit[0],ref[0])
    peak,bone=np.unravel_index(e[:,:33].argmax(),e[:,:33].shape)
    ka,kb=np.unravel_index(a[:,1:].argmax(),a[:,1:].shape)
    p=quant(e[:,:33])
    g=quant(a[:,1:])
    ends=np.percentile(e[:,41:45],95,axis=0)
    feet=quant(e[:,33:41])
    return dict(n=len(true),p50=p[0],p95=p[1],peak=p[2],frame=int(peak),bone=NAMES[bone+1],
         deg50=g[0],deg95=g[1],deg_max=g[2],turn_at=int(ka),turn_bone=NAMES[kb+1],
         feet95=feet[1],palmR=ends[0],fingerR=ends[1],palmL=ends[2],fingerL=ends[3],
         right_deg95=quant(a[:,14:18])[1],leg_deg95=quant(a[:,np.r_[2:14,18:30]])[1],
         right_max=e[:,41:43].max(),gap_max=(abs(norm(true[:,41]-true[:,42])-norm(pred[:,41]-pred[:,42]))*1000).max(),
         draft=int(p[1]<=50 and g[0]<=10 and feet[1]<=20 and max(ends)<=30))

def score(base):
    mapping=keys(base)
    book=read(base/"network/lock.json")
    out=base/"metrics"
    out.mkdir(exist_ok=True)
    pixels=[]
    accuracy=[]
    geometric=[]
    times=[]
    for tag,rec in mapping.items():
        key=rec["asset"]
        r=Rig(base,key)
        ref=original(base,r,rec["clip"])
        for mode,(size,n) in MODES.items():
            desc=dict(key=key,clip=rec["clip"],mode=mode)
            file=f"{tag}-{size}.npz"
            gt=load(base/"vault"/file)
            pred=load(base/"observed"/file)
            assert gt["film"]==pred["film"] and pred["reader"]==book["sha"]
            item=base/"solve"/mode/tag
            joint=load(item/"joint.npz")
            assert joint["film"]==pred["film"]
            pixels.extend(dict(**desc,**x) for x in pixel_metrics(r,gt,pred,n,book["cut"]))
            geometric.extend(dict(**desc,**x) for x in direct(r,ref,joint))
            methods=["joint","rgb","shape","direct"] if mode=="trio" else ["joint","rgb"]
            for method in methods:
                m=load(item/(method+".npz"))
                assert m["film"]==pred["film"]
                accuracy.append(dict(**desc,method=method,**metrics(r,ref,(m["D"],m["P"]))))
                if method!="joint":
                    inf=read(item/(method+".json"))
                    times.append(dict(**desc,method=method,frames=inf["frames"],joint_s=inf["joint_s"],
                                      rough_s=inf["rough_s"],total_s=inf["seconds"],final_px=inf["stages"][-1]["px"]))
    for label,rows in [("points",pixels),("rays",geometric),("poses",accuracy),("time",times)]:
        csvwrite(out/(label+".csv"),rows)
    assert len(accuracy)==80 and len(times)==50
    for row in accuracy:
        if row["mode"]=="trio" and row["method"]=="rgb":
            print(row["key"],row["clip"],*(round(float(row[k]),3) for k in ("p95","deg95","feet95","palmR","fingerR","draft")))

if __name__=="__main__":
    score(Path(sys.argv[1]))
