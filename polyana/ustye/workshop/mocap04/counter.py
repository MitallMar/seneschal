"""Falsification after freezing rescue. One test reverses the order of the left foot
lifts only. Another changes the left toe bearings by 24 degrees in the tucked pose.
These are rig stress inputs derived from the ambush, not independent authored clips.
"""
import sys
import shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from readfilm import detect,frozen
from score import original,metrics
from rescue import test
from solve import solve
from crab import *

def render(base):
    src=base/"counter"
    src.mkdir(exist_ok=False)
    for name in ("neutral/K01.npz","network/lock.json"):
        (src/name).parent.mkdir(exist_ok=True)
        shutil.copyfile(base/name,src/name)
    net,model,lock=frozen(base)
    r=Stage(src,"K01")
    Q,P=original(base,r,"K01_Ambush")
    which=np.arange(4,27)
    cases={}
    for tag in ("order","bearing"):
        d=Q[which].copy()
        if tag=="order":
            # Reverse which pair unfolds first on the left. Body and right unchanged.
            for j,offset in zip(r.feet[4:],(6,-6,6,-6)):
                d[:,j-2:j+1]=Q[np.clip(which+offset,0,len(P)-1),j-2:j+1]
        else:
            amount=np.clip((19-which)/7.,0.,1.)
            for j,sign in zip(r.feet[4:],(1,-1,1,-1)):
                d[:,j]=Rotation.from_euler("z",sign*24*amount[:,None],degrees=True).as_matrix()@d[:,j]
        pos=r.fk(d,P[which,1])
        save(src/"truth"/(tag+".npz"),D=d,P=pos)
        bgr=np.stack([[im for im,uv,good in r.frames(x,p,448)] for x,p in zip(d,pos)])
        film=src/"films"/(tag+"-448.npz")
        save(film,bgr=bgr,cam=cameras(448),seconds=np.arange(len(d))/30)
        save(src/"observed"/film.name,**detect(net,model,bgr),film=digest(film),reader=lock["sha"])
        cases[tag]=dict(profile="K01",bind=digest(src/"neutral/K01.npz"),panels={"448":digest(film)})
    write(src/"films/index.json",dict(cases=cases,reader=lock["sha"]))

def run(base):
    folder=base/"counter"
    r=Rig(base,"K01")
    result={}
    for tag in ("order","bearing"):
        for mode in ("rgb","shape"):
            solve(folder,tag,"trio",mode)
        test(folder,tag)
        true=load(folder/"truth"/(tag+".npz"))
        seq=true["D"],true["P"]
        X=r.markers(*seq)
        row=dict(peak_asymmetry_mm=norm(X[:,33:37]*[-1,1,1]-X[:,37:41]).max()*1000)
        for k in ("rgb","shape","rescue"):
            path=folder/"rescue"/(tag+".npz") if k=="rescue" else folder/"solve/trio"/tag/(k+".npz")
            a=load(path)
            pred=a["D"],a["P"]
            stat=metrics(r,seq,pred)
            e=norm(X-r.markers(*pred))[:,33:41]*1000
            row[k]=dict(foot=quant(e),left=quant(e[:,4:]),p95=stat["p95"],degmax=stat["deg_max"])
        result[tag]=row
        print("COUNTER",tag,row,flush=True)
    write(folder/"summary.json",result)

if __name__=="__main__":
    base=Path(sys.argv[1])
    if "--render" in sys.argv:
        render(base)
    run(base)
