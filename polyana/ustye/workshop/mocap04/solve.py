"""Blind, sequential processing. Geometry-only run does not open predictions or weights."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from outline import *

def read_case(base,label,mode,only_shape=False):
    spec=read(base/"films/index.json")
    key=spec["cases"][label]["profile"]
    assert spec["cases"][label]["bind"]==digest(base/"neutral"/f"{key}.npz")
    r=Stage(base,key)
    size,n=MODES[mode]
    f=base/"films"/f"{label}-{size}.npz"
    sha=digest(f)
    assert sha==spec["cases"][label]["panels"][str(size)]
    packet=load(f)
    cam=packet["cam"][:n]
    images=packet["bgr"][:,:n]
    assert set(packet)=={"cam","bgr","seconds"} and np.allclose(cam,cameras(size)[:n])
    assert np.allclose(packet["seconds"],np.arange(len(images))/30)
    assert images.shape==(len(images),n,size,size,3)
    obs=None
    if not only_shape:
        rec=read(base/"network/lock.json")
        pred=load(base/"observed"/f.name)
        assert set(pred)=={"uv","conf","reader","film"}
        assert pred["film"]==sha and pred["reader"]==spec["reader"]==rec["sha"]
        assert pred["uv"].shape==(len(images),3,2*M,2)
        obs=observations(pred,cam,rec["cut"])
    return r,cam,images,obs,sha

def solve(base,tag,mode,method):
    assert method in ("rgb","shape","direct")
    folder=base/"solve"/mode/tag
    folder.mkdir(exist_ok=True,parents=True)
    file=folder/(method+".npz")
    if file.exists():
        rec=read(folder/(method+".json"))
        assert digest(file)==rec["sha"]
        return
    r,cam,images,obs,sha=read_case(base,tag,mode,method=="shape")
    start=perf_counter()
    init=None
    if method=="rgb":
        points,ok=rays(obs)
        init=joints(r,obs)
        save(folder/"joint.npz",D=init[0],P=init[1],rays=points,valid=ok,film=sha)
    elif method=="direct":
        src=load(folder/"joint.npz")
        assert src["film"]==sha
        init=src["D"],src["P"]
    t=perf_counter()
    if method!="direct":
        init=rough(r,cam,images,obs,init)
    ref=perf_counter()
    state,log=refine(r,cam,images,init,obs)
    seconds=perf_counter()-start
    save(file,D=state[0],P=state[1],D0=init[0],P0=init[1],film=sha)
    write(file.with_suffix(".json"),dict(sha=digest(file),joint_s=t-start,rough_s=ref-t,
          seconds=seconds,stages=log,frames=len(images),method=method,film=sha))
    print("FIT",mode,method,tag,len(images),round(seconds,2),round(log[0]["px"],3),round(log[-1]["px"],3),flush=True)

def series(base):
    public=read(base/"films/index.json")
    assert len(public["cases"])==10
    for key in FORMS:
        for mode,method in [("trio","rgb"),("trio","shape"),("pair","rgb"),("budget","rgb"),("trio","direct")]:
            for tag,item in public["cases"].items():
                if item["profile"]==key:
                    solve(base,tag,mode,method)
    files=sorted((base/"solve").glob("*/*/*.npz"))
    assert len(files)==80
    write(base/"solve/frozen.json",{f.relative_to(base).as_posix():digest(f) for f in files})
    print("FROZEN",len(files),flush=True)

if __name__=="__main__":
    series(Path(sys.argv[1]))
