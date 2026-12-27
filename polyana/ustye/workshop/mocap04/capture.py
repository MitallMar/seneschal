"""One-way production of test films. Public packets contain pixels and calibration only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from crab import *
from time import perf_counter

def snap(r,D,P,geo,size):
    cam=cameras(size)
    uv=project(r.markers(D,P),cam)
    films=[]
    masks=[]
    occ=[]
    for i,(d,p,v) in enumerate(zip(D,P,geo)):
        row=[]
        vis=[]
        blocked=[]
        for j,(m,(_,u,good)) in enumerate(zip(cam,r.frames(d,p,size))):
            assert np.allclose(uv[i,j],u)
            # Blender evaluated vertices, independent of the inverse skin model.
            img,ids=r.draw(v,m*2,size*2)
            assert np.max(ids[[0,-1]])<0 and np.max(ids[:,[0,-1]])<0
            xy=np.floor(u*2).astype(int).clip(0,2*size-1)
            blocked.append(r.lookup[ids[xy[:,1],xy[:,0]]])
            vis.append(good)
            row.append(cv2.resize(img,(size,size),interpolation=cv2.INTER_AREA))
        films.append(row)
        masks.append(vis)
        occ.append(blocked)
    return np.stack(films),uv,np.array(masks),np.array(occ)

def main(base):
    start=perf_counter()
    lock=read(base/"network/lock.json")
    assert lock["sha"]==digest(base/"network/reader.pt") and lock["profile"]==digest(HERE/"crab.py")
    assert (base/"network/check.json").exists()
    pool=[(k,f) for k in FORMS for f in sorted((base/"vault"/k).glob("*.npz"))]
    assert len(pool)==10 and not (base/"films/index.json").exists()
    rng=np.random.default_rng(413279)
    tags=rng.permutation(len(pool))
    hidden={}
    public={}
    for (key,f),i in zip(pool,tags):
        r=Stage(base,key)
        label=f"m{i:02}"
        a=load(f)
        G=Rotation.from_matrix(a["G"][::4].reshape(-1,3,3)).as_matrix().reshape(a["G"][::4].shape)
        D=G@tr(r.G)
        P=a["P"][::4]
        assert norm(r.skin(D,P)-a["vertices"]).max()<.00005
        hidden[label]=dict(asset=key,clip=f.stem,src=digest(f))
        public[label]=dict(bind=digest(base/"neutral"/f"{key}.npz"),profile=key,panels={})
        for size in (448,365):
            film,uv,visible,front=snap(r,D,P,a["vertices"],size)
            path=base/"films"/f"{label}-{size}.npz"
            save(path,bgr=film,cam=cameras(size),seconds=np.arange(len(D))/30)
            sha=digest(path)
            save(base/"vault"/f"{label}-{size}.npz",uv=uv,visible=visible,front=front,film=sha)
            public[label]["panels"][str(size)]=sha
        print("SEALED",label,len(P),round(perf_counter()-start,1),flush=True)
    write(base/"vault/key.json",hidden)
    write(base/"films/index.json",dict(reader=lock["sha"],cases=dict(sorted(public.items()))))

if __name__=="__main__":
    main(Path(sys.argv[1]))
