"""Small independent rig tests. Never read a vault, source action or learned answer."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from outline import *
from synth import random_poses
from gltf import export, validate

def motion(r,n=9):
    d,b=random_poses(r,180933,1)
    u=np.sin(np.linspace(0,np.pi,n))[:,None,None]
    D=rotvec(logrot(d)*u)
    P=r.fk(D,r.P[1]+u[:,0]*(b[:,1]-r.P[1]))
    return D,P

def check(base):
    r=Stage(base,"F01")
    cam=cameras(448)
    D,P=motion(r)
    X=r.markers(D,P)
    u=project(X,cam)
    pred=dict(uv=np.tile(u,(1,1,2,1)),conf=np.ones((*u.shape[:2],2*M)))
    obs=observations(pred,cam,.6)
    y,ok=rays(obs)
    assert ok.all() and norm(y-X).max()<1e-10
    assert u[0,0,41,0]<u[0,0,43,0] and u[0,0,33,1]>u[0,0,1,1]
    obs["seen"][:,1:,41]=False
    z,ok=rays(obs)
    assert np.isnan(z[:,41]).all() and not ok[:,41].any()
    wrong=observations(pred,cam[::-1],.6)
    assert np.percentile(norm(rays(wrong)[0]-X),95)>.1
    m=Pose(r,len(X),(D,P))
    point,J=m.points(r.bone,r.offset)
    rng=np.random.default_rng(180933)
    dx=rng.normal(size=(len(P),DOF))*1e-7
    m.update(dx)
    assert norm(m.points(r.bone,r.offset)[0]-point-mv(J,dx[:,None])).max()<1e-12
    assert norm(cross(np.array([1.,2.,3.]))@np.array([.2,-.8,1.3])-np.cross([.2,-.8,1.3],[1,2,3]))<1e-10
    # Pure roll on one terminal link is invisible to all centres and endpoints.
    roll=D.copy()
    j=r.feet[0]
    roll[:,j]=D[:,j]@rotvec(.65*r.G[j,:,1])
    assert norm(r.markers(roll,P)-X).max()<1e-6 and norm(r.skin(roll,P)-r.skin(D,P)).max()>.01
    img=[]
    vis=[]
    for d,p in zip(D,P):
        rows=list(r.frames(d,p,448))
        img.append([x[0] for x in rows])
        vis.append([x[2] for x in rows])
    img=np.stack(img)
    assert np.all(img[:,:,[0,-1]]==BG) and np.all(img[:,:,:,[0,-1]]==BG)
    vis=np.array(vis)
    assert .3<vis.mean()<.98 and vis[0,0,41]
    pred["uv"]+=rng.normal(size=pred["uv"].shape)*np.where(np.tile(vis,(1,1,2))[...,None],1.3,15.)
    pred["conf"][:,:,:M]=np.where(vis,.96,.04)
    a=observations(pred,cam,.6)
    kin=joints(r,a)
    stats={}
    for method,init,hints in [("network",kin,a),("geometry",None,None)]:
        initial=rough(r,cam,img,hints,init)
        fit,report=refine(r,cam,img,initial,hints)
        stats[method]=dict(seconds=sum(v["sec"] for v in report),p0=quant(norm(initial[1]-P)*1000),
            p=quant(norm(fit[1]-P)*1000),deg=quant(angle(D,fit[0])),work=quant(norm(X[:,41:45]-r.markers(*fit)[:,41:45])*1000),
            pixel=[report[0]["px"],report[-1]["px"]])
        print(method,stats[method],flush=True)
    assert stats["network"]["p"][1]<5 and stats["network"]["work"][1]<8
    write(base/"logs/checks.json",stats)

if __name__=="__main__":
    check(Path(sys.argv[1]))
