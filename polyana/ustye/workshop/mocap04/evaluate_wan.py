"""One unchanged reader on direct, codec and Wan pixels. Score missing detections explicitly."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gesture import *
from readfilm import detect, frozen
from motion import observations,rays,joints
from score import csvwrite
from scipy.spatial import cKDTree

def compare(bgr,a,b,selection):
    out=[]
    edge=edges(bgr)
    st=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7))
    def grow(images):
        return np.stack([cv2.dilate(x,st) for x in images])>0
    for i in range(3):
        sl=np.s_[selection,:,WIDTH*i:WIDTH*(i+1)]
        x=grow(edge[sl])
        def hits(c,d):
            use=(c[sl]>0)&~grow(d[sl])
            return float(x[use].mean()) if use.any() else None
        out.append([hits(a,b),hits(b,a)])
    return out

def color(bgr,original,selection):
    # Compare colour composition independently of exact pixel position.
    # Reject background with a 40-unit BGR radius. Retain the unknown fraction.
    palette=unit(BGR[1:].astype(float))
    def counts(arr):
        fg=arr[selection].astype(np.float32)
        fg=fg[norm(fg-BG)>40]
        dist,idx=cKDTree(palette).query(unit(fg))
        return np.bincount(np.where(dist<.115,idx+1,0),minlength=N)
    target=counts(original)
    c=counts(bgr)
    prop=c/max(c.sum(),1)
    return dict(palette_fraction=1-prop[0],area_ratio=c.sum()/target.sum(),
                distribution=.5*abs(prop-target/target.sum()).sum())

def evaluate(base,tag,mode,name,net,model,rec):
    root=base/"wan"
    a=load(root/"guide"/(name+".npz"))
    b=load(root/"guide"/(("in" if name=="out" else "out")+".npz"))
    path=root/"runs"/tag/(mode+"-"+name+".npz")
    if mode=="input":
        bgr=a["bgr"]
    else:
        meta=read(path.parent/"metrics.json")
        assert meta["events"][-1]["tag"]=="finished" and meta["stride"]==1
        assert digest(path)==meta["files"][mode+"-"+name] and meta["inputs"][name]==digest(root/"guide"/(name+".npz"))
        bgr=load(path)["bgr"]
    assert bgr.shape==a["bgr"].shape==(33,288,864,3)
    pred=detect(net,model,square(bgr))
    cam=cameras(SIZE)
    obs=observations(pred,cam,rec["cut"])
    xyz,ok=rays(obs)
    k=MARKS.index("palm.R/end")
    assert k==41
    use=ok[:,k]
    t=np.arange(33)
    gap=(t%8)!=0
    subset=use&gap
    error=norm(xyz[:,k]-a["xyz"][:,k])*1000
    goal=a["uv"][16,0,k,0]-a["uv"][0,0,k,0]
    dx=(obs["uv"][16,0,k,0]-obs["uv"][0,0,k,0]) if obs["seen"][[0,16],0,k].all() else None
    d=quant(error[use])
    # Triangulate each pair and predict the withheld projection. No use of third-ray confidence for fitting.
    withheld=[]
    for j in range(3):
        ix=np.arange(3)!=j
        sub={key:val[ix] if key=="cam" else val[:,ix] for key,val in obs.items()}
        pos,valid=rays(sub)
        keep=valid[:,k]&obs["seen"][:,j,k]&gap
        e=norm(project(pos,cam)[:,j,k]-obs["uv"][:,j,k])
        withheld.append(dict(n=int(keep.sum()),px=quant(e[keep])))
    r=Rig(base,"F01")
    D,P=joints(r,obs)
    work=r.markers(D,P)
    drift=norm(work[:,33:41]-work[:1,33:41])*1000
    fit=norm(work[:,k]-a["xyz"][:,k])*1000
    q=angle(D[:,14:18],a["D"][:,14:18])
    row=dict(run=tag,mode=mode,command=name,goal=goal,dx=dx,accepted=int(use.sum()),
             gaps=int(subset.sum()),p95=d[1] if d else None,between95=quant(error[subset])[1] if subset.any() else None,
             triple=withheld[0]["n"],cross95=withheld[2]["px"][1] if withheld[2]["n"] else None,
             joint95=quant(fit)[1],turn95=quant(q)[1],still95=quant(drift)[1],
             passed=int(dx is not None and dx*goal>0 and abs(dx-goal)<=10 and use.mean()>=.8 and d[1]<=50))
    row.update(color(bgr,a["bgr"],gap))
    boundaries=compare(bgr,a["edge"],b["edge"],gap)
    for i,(command,alt) in enumerate(boundaries):
        row["v"+str(i)]=command
        row["gain"+str(i)]=command-alt if command is not None and alt is not None else None
    prefix=root/"read"/(tag+"-"+mode+"-"+name)
    save(prefix.with_suffix(".npz"),**pred,valid=use,xyz=xyz[:,k],error=error,D=D,P=P,reader=rec["sha"])
    write(prefix.with_suffix(".json"),dict(summary=row,withheld=withheld,counts=obs["seen"][:,:,k].sum(0)))
    return row

def run(base,tags):
    net,model,rec=frozen(base)
    rows=[]
    for tag in tags:
        modes=["input"] if tag=="clean" else read(base/"wan/runs"/tag/"metrics.json")["modes"]
        for mode in modes:
            for name in CASES:
                row=evaluate(base,tag,mode,name,net,model,rec)
                print(tag,mode,name,*(round(float(row[k]),2) if row[k] is not None else "-" for k in
                      ("dx","accepted","p95","cross95","joint95","passed")),flush=True)
                rows.append(row)
    csvwrite(base/"wan/results.csv",rows)
if __name__=="__main__":
    run(Path(sys.argv[1]),sys.argv[2:])
