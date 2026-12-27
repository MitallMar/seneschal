"""Paired diagnostic after the generator. Recover only five colour panels per view."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gesture import square,CASES,SIZE
from outline import *
from gltf import export,validate
from import04 import stage,measure,decode_engine
from audit import surface,supports,skin_lookup
from scipy.spatial.transform import Slerp

def interp(r,D,t):
    # Local rotations on a rigid chain, intentional hold on all non-moving links.
    k=[14,15,16,17]
    frame=np.tile(np.eye(3),(len(t),N,1,1))
    for j in k:
        p=r.parent[j]
        q=tr(D[:,p])@D[:,j]
        frame[:,j]=frame[:,p]@Slerp(np.arange(5)*.5,Rotation.from_matrix(q))(t).as_matrix()
    return frame,r.fk(frame,np.tile(r.P[1],(len(t),1)))

def read_five(r,shots):
    # Output must be independent of all intervening pixels.
    assert shots.shape==(5,3,SIZE,SIZE,3)
    cam=cameras(SIZE)
    seed=rough(r,cam,shots)
    # Poses are separated by half a second. Solve without linking neighbours.
    states=[]
    for i in range(len(shots)):
        init=tuple(x[i:i+1] for x in seed)
        fit,_=refine(r,cam,shots[i:i+1],init,threads=1)
        states.append(fit[0][0])
    D=np.array(states)
    D[:,1:14]=np.eye(3)
    D[:,18:]=np.eye(3)
    assert np.array_equal(shots[0],shots[-1])
    D[-1]=D[0]
    return D

def run(base):
    r=Stage(base,"F01")
    out=base/"wan/five"
    clips={}
    scores={}
    for name in CASES:
        ref=load(base/"wan/guide"/(name+".npz"))
        start=perf_counter()
        D=read_five(r,square(ref["bgr"][::8]))
        read_s=perf_counter()-start
        label="Five_"+name
        t=perf_counter()
        clips[label]=interp(r,D,np.arange(61)/30.)
        interp_s=perf_counter()-t
        row=dict(fit_s=read_s,interp_s=interp_s)
        for method,d in [("known",ref["D"][::8]),("five",D)]:
            v,p=interp(r,d,np.arange(33)/16.)
            work=r.markers(v,p)
            mm=norm(work[:,41]-ref["xyz"][:,41])*1000
            gap=np.arange(33)%8!=0
            row[method]=dict(seeds=quant(mm[~gap]),between=quant(mm[gap]),all=quant(mm),
                     turn=quant(angle(v[:,14:18],ref["D"][:,14:18])),
                     endpoint=norm(work[0,41]-work[-1,41])*1000)
            if method=="five":
                save(out/(name+".npz"),D=v,P=p,key=D,error=mm)
        scores[label]=row
        print(label,row,flush=True)
    file=base/"Gesture/F01.glb"
    if not file.exists():
        export(base,"F01",clips,file)
    validate(file,r,clips)
    work=out/"engine"
    if not (work/"stage").exists():
        stage(base,work,{"Five":("F01",file)})
    measure(base,work)
    rig,skin,curves=decode_engine(base,work,"Five")
    skin_lookup(rig,skin)
    for label,c in curves.items():
        D,P=clips[label]
        p=norm(c["P"][::4]-P).max()*1000
        a=angle(c["D"][::4],D).max()
        assert p<.05 and a<.01 and c["tracks"][2]==61
        foot,_,_=supports(base,r,label,c)
        surf,_,_=surface(rig,skin,c,c)
        truth=load(base/"wan/guide"/(label.split("_")[1]+".npz"))
        ix=np.arange(33)*120//16
        even=np.arange(33)%2==0
        # The 16 Hz test frames alternate integer and half ticks at 120 Hz.
        xyz=rig.markers(c["D"],c["P"])[:,41]
        q=xyz[ix].copy()
        q[~even]=(q[~even]+xyz[ix[~even]+1])*.5
        err=norm(q-truth["xyz"][:,41])*1000
        scores[label]["godot"]=dict(max_mm=p,max_deg=a,slip=foot["slip"],floor=surf["floor"],
                  error=quant(err),gaps=quant(err[np.arange(33)%8!=0]),n=len(c["D"]))
        save(out/(label+"_120.npz"),D=c["D"],P=c["P"])
    write(out/"score.json",scores)
    print("FIVE_OK",digest(file),flush=True)

if __name__=="__main__":
    run(Path(sys.argv[1]))
