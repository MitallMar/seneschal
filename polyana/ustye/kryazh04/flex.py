"""Local engineering witnesses for a continuous soft hide."""
from body import *
from study import geom
from scipy.spatial.transform import Rotation


def deformation(p,f,w,matrices,step=5):
    q=np.c_[p,np.ones(len(p))]
    a,b,c=f.T
    original=np.cross(p[b]-p[a],p[c]-p[a])
    norm=np.linalg.norm(original,axis=1)
    original=original/norm[:,None]
    e=np.r_[a,b,c]
    end=np.r_[b,c,a]
    rest=np.linalg.norm(p[e]-p[end],axis=1)
    worst={}
    for i,mat in enumerate(matrices[::step]):
        m=(w@mat[:,:3].reshape(-1,12)).reshape(-1,3,4)
        v=np.einsum("vij,vj->vi",m,q)
        d=np.cross(v[b]-v[a],v[c]-v[a])
        estimated=np.einsum("vij,vj->vi",m[a,:,:3],original)
        proj=(d*estimated).sum(1)/norm
        scale=np.linalg.norm(v[e]-v[end],axis=1)/rest
        z=np.argmin(v[:,2])
        for label,values,ids in [("sink",-v[:,2],None),("area_loss",1-proj,a),("stretch",scale-1,e),("squash",1-scale,e)]:
            k=values.argmax()
            if label not in worst or worst[label][0]<values[k]:
                worst[label]=(float(values[k]),i*step,p[k if ids is None else ids[k]].tolist())
    return worst


def check(src):
    p,f,w,tag=geom(src)
    a=Animal(contract())
    for name in a.spec["clips"]:
        mats=a.sample(name,1)[0]
        r=deformation(p,f,w,mats,4)
        print(name,*[(k,round(v[0],3),v[1],np.round(v[2],2).tolist()) for k,v in r.items() if v[0]>.0001],flush=True)

if __name__=="__main__":
    check(Path(sys.argv[1]))
