"""Only F01 bind, seams and amplitude priors defined in this file. No action access."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from crab import *
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

SEEDS={"smoke":(170421,48),"valid":(210417,240),"check":(470123,240),"train":(490125,7200)}
def random_poses(r,seed,n):
    assert r.key=="F01"
    rng=np.random.default_rng(seed)
    def rand(*shape):
        return rng.uniform(-1,1,(n,)+shape)
    D=np.tile(np.eye(3),(n,N,1,1))
    body=r.P[1]+rand(3)*[.048,.035,.083]
    D[:,1]=rotvec(np.deg2rad(rand(3)*[4,5,8]))
    yaw=rand(1)*np.deg2rad(9)
    for j in r.feet:
        sign=np.sign(r.P[j,0])
        ph=rand(1)
        bend=rand(1)*10
        lift=(rand(1)+1)*.5
        R=rotvec(np.hstack([rand(1)*.08,rand(1)*.10,yaw+rand(1)*.12]))
        for i,s in enumerate([8,-11,-13]):
            v=rand(3)*[7,6,6]
            v[:,1:2]+=sign*(bend+s*ph+lift*6)
            D[:,j-2+i]=R@rotvec(np.deg2rad(v))
    for j in r.tools[::2]:
        reach=rand(3)*[32,20,45]
        D[:,j-2]=rotvec(np.deg2rad(rand(3)*[20,23,26]))
        D[:,j-1]=rotvec(np.deg2rad(reach+rand(3)*[26,25,24]))
        D[:,j]=rotvec(np.deg2rad(.48*reach+rand(3)*[32,32,55]))
        D[:,j+1]=D[:,j]@rotvec(np.deg2rad(rand(3)*[25,18,28]))
    P=r.fk(D,body)
    return D,P

def poses(base,part):
    r=Rig(base,"F01")
    seed,n=SEEDS[part]
    D,P=random_poses(r,seed,n)
    folder=base/"corpus"/part
    save(folder/"poses.npz",D=D,P=P)
    write(folder/"input.json",dict(seed=seed,n=n,bind=digest(base/"neutral/F01.npz"),
          poses=digest(folder/"poses.npz"),code=digest(Path(__file__))))
    print("CANDIDATES",part,len(P),flush=True)

def expose(base,part):
    t=perf_counter()
    r=Stage(base,"F01")
    folder=base/"corpus"/part
    spec=read(folder/"input.json")
    assert digest(folder/"poses.npz")==spec["poses"] and spec["bind"]==digest(base/"neutral/F01.npz")
    rec=read(folder/"selection.json")
    assert rec["poses"]==spec["poses"]
    ix=np.array(rec["selected"])
    rng=np.random.default_rng(spec["seed"]+13)
    sizes=rng.choice([320,365,448],len(ix),p=[.12,.28,.60]) if part=="train" else np.full(len(ix),448)
    pose=load(folder/"poses.npz")
    def draw(pair):
        i,size=pair
        arrays=[]
        for img,uv,visible in r.frames(pose["D"][i],pose["P"][i],size):
            ok,png=cv2.imencode(".png",img,[cv2.IMWRITE_PNG_COMPRESSION,1])
            assert ok
            arrays.append((png.tobytes(),uv*(448/size),visible))
        return arrays
    offsets=[0]
    points=[]
    masks=[]
    with (folder/"rgb.pack").open("xb") as stream, ThreadPoolExecutor(5) as pool:
        for i,arr in enumerate(pool.map(draw,zip(ix,sizes.tolist()))):
            for png,uv,v in arr:
                stream.write(png)
                offsets.append(stream.tell())
                points.append(uv)
                masks.append(v)
            if (i+1)%1000==0:
                print(part,i+1,round(perf_counter()-t,2),flush=True)
    save(folder/"labels.npz",uv=np.array(points),visible=np.array(masks),offset=offsets,size=np.repeat(sizes,3))
    info=dict(n=len(points),mb=round(offsets[-1]/1e6,2),visible=float(np.mean(masks)),seconds=perf_counter()-t,
              sha={f:digest(folder/f) for f in ["labels.npz","rgb.pack","input.json","selection.json"]})
    write(folder/"info.json",info)
    print("IMAGES",part,info["n"],info["mb"],info["visible"],info["seconds"],flush=True)

if __name__=="__main__":
    for part in sys.argv[3:]:
        {"poses":poses,"expose":expose}[sys.argv[2]](Path(sys.argv[1]),part)
