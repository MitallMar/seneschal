"""Post-reveal diagnostic. Pick an orientation for each terminal leg by re-rendering.
No leg is forced to share a phase. Never touch either set of claw bones here.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from solve import read_case
from outline import *
from concurrent.futures import ThreadPoolExecutor

S=np.diag([-1.,1.,1.])

def propose(r,D,P,geo):
    out=[]
    for j in r.feet:
        k=r.mirror[j]
        assert norm(r.P[j]-S@r.P[k])<1.e-6 and norm(r.ends[j]-S@r.ends[k])<1.e-6
        sym=D[1]@S@tr(D[1])
        choices=[D[j],geo[j],sym@D[k]@S,sym@geo[k]@S]
        if max(angle(np.stack(choices),D[j]))<9. and P[j,2]>.119:
            continue
        out.append((j,choices))
    return out

def evaluate_tip(r,v,P,k,rotations,cam,imgs):
    # A local exact render including occlusion. Same samples for all candidates.
    size=len(imgs[0])
    radius=int(np.ceil((r.length[k]+.055)*size/FOV))
    mask=r.owner==k
    vv=v.copy()
    uv=project(P[k:k+1],cam)[:,0]
    crops=[]
    for xy,c,img in zip(uv,cam,imgs):
        x,y=np.clip(np.floor(xy).astype(int)-radius,0,size-2*radius)
        m=c.copy()
        m[:2,3]-=[x,y]
        crops.append((m,img[y:y+2*radius,x:x+2*radius].astype(np.float32)))
    def score(Q):
        vv[mask]=r.local[mask]@Q.T+P[k]
        error=0.
        for m,t in crops:
            raw,_=r.draw(vv,m*2,4*radius)
            proxy=cv2.resize(raw,(2*radius,2*radius),interpolation=cv2.INTER_AREA)
            error+=float(((proxy-t)**2).sum())
        return error
    return np.array([score(Q) for Q in rotations])

def decide(r,cam,img,D,P,geo):
    v=r.skin(D,P)
    corrected=D.copy()
    report=[]
    for j,candidates in propose(r,D,P,geo):
        score=evaluate_tip(r,v,P,j,candidates,cam,img)
        pick=int(score.argmin())
        if pick and score[0]-score[pick]>350:
            corrected[j]=candidates[pick]
            report.append((NAMES[j],pick,float(score[0]-score[pick])))
    return corrected,report

def test(base,tag):
    r,cam,images,_,sha=read_case(base,tag,"trio",True)
    packet=base/"solve/trio"/tag
    a=load(packet/"rgb.npz")
    z=load(packet/"shape.npz")
    assert a["film"]==z["film"]==sha
    t=perf_counter()
    def one(i):
        return decide(r,cam,images[i],a["D"][i],a["P"][i],z["D"][i])
    with ThreadPoolExecutor(4) as pool:
        Ds,changes=zip(*pool.map(one,range(len(images))))
    D=np.array(Ds)
    affected=np.array([len(row)>0 for row in changes])
    if affected.any():
        # One more contour pass on affected takes. Freeze the other 26 links and
        # only take terminal rotations from that proposal if they improve the image.
        candidate,log=refine(r,cam,images,(D,a["P"]),None,[(.72,2,4,.5),(.32,2,6,1.3)])
        def choose(i):
            v=r.skin(D[i],a["P"][i])
            result=D[i].copy()
            for bone,_,_ in changes[i]:
                j=NAMES.index(bone)
                proposals=[D[i,j],candidate[0][i,j]]
                score=evaluate_tip(r,v,a["P"][i],j,proposals,cam,images[i])
                result[j]=proposals[score.argmin()]
            return result
        with ThreadPoolExecutor(4) as pool:
            D=np.array(list(pool.map(choose,range(len(images)))))
        # A lifted foot can have a different phase from its mate. At a local hop,
        # also test the geodesic midpoint of its OWN adjacent estimates.
        def middle(i):
            v=r.skin(D[i],a["P"][i])
            result=D[i].copy()
            if 0<i<len(images)-1:
                delta=logrot(D[i+1]@tr(D[i-1]))
                half=rotvec(.5*delta)@D[i-1]
                for j in r.feet:
                    if angle(half[j],D[i,j])>1.5:
                        cand=[D[i,j],half[j]]
                        err=evaluate_tip(r,v,a["P"][i],j,cand,cam,images[i])
                        if err[1]+350<err[0]:
                            result[j]=half[j]
            return result
        with ThreadPoolExecutor(4) as pool:
            D=np.array(list(pool.map(middle,range(len(images)))))
        candidate,log=refine(r,cam,images,(D,a["P"]),None,[(.77,2,6,.45),(.38,2,7,1.3),(.28,2,8,2.)])
        # No propagation to either asymmetric tool or to the body.
        legs=np.r_[2:14,18:30]
        D[:,legs]=candidate[0][:,legs]
    P=r.fk(D,a["P"][:,1])
    assert np.array_equal(D[:,r.tools],a["D"][:,r.tools])
    assert norm(P[:,r.tools]-a["P"][:,r.tools]).max()<1.e-6
    folder=base/"rescue"
    save(folder/(tag+".npz"),D=D,P=P,film=sha)
    write(folder/(tag+".json"),dict(seconds=perf_counter()-t,frames=affected.sum(),changes=changes))
    print("RESCUE",tag,int(affected.sum()),sum(map(len,changes)),round(perf_counter()-t,2),flush=True)

if __name__=="__main__":
    base=Path(sys.argv[1])
    for tag in sys.argv[2:] or read(base/"films/index.json")["cases"]:
        test(base,tag)
