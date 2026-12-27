"""Paired, newly authored gesture. Only the neutral rig and three calibrated cameras."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from crab import *
from time import perf_counter

SIZE=352
WIDTH=288
PAD=(SIZE-WIDTH)//2
CASES={"out":-1,"in":1}
def poses(r,sign,frames=33):
    t=np.linspace(0,1,frames)
    def ease(x):
        return .5-.5*np.cos(np.clip(x,0,1)*np.pi)
    lift=ease(np.minimum(t,1-t)/.27)
    sweep=ease((np.minimum(t,1-t)-.16)/.32)
    D=np.tile(np.eye(3),(frames,N,1,1))
    # Advance the shoulder clear of the front leg. Rotate the last two links.
    for j in (14,15,16,17):
        yaw={14:23.+0*t,15:sign*sweep*17,16:-40.+sign*sweep*32,17:-40.+sign*sweep*32}[j]
        pitch=lift*{14:0.,15:-32.,16:-25.,17:-25.}[j]
        euler=np.stack([pitch,np.zeros_like(t),yaw],-1)
        D[:,j]=Rotation.from_euler("xyz",euler,degrees=True).as_matrix()
    D[:,17]=D[:,17]@Rotation.from_euler("x",sweep[:,None]*8,degrees=True).as_matrix()
    P=r.fk(D,np.tile(r.P[1],(frames,1)))
    assert np.array_equal(P[0],P[-1]) and norm(P[:,r.feet]-r.P[r.feet]).max()<1.e-7
    return D,P

def edges(bgr):
    return np.stack([cv2.Canny(cv2.GaussianBlur(x,(3,3),.65),48,112) for x in bgr])

def square(strip):
    flat=strip.reshape(len(strip),WIDTH,3,WIDTH,3).transpose(0,2,1,3,4)
    full=np.empty((len(strip),3,SIZE,SIZE,3),np.uint8)
    full[:]=BG
    full[:,:,PAD:PAD+WIDTH,PAD:PAD+WIDTH]=flat
    return full

def make(base):
    start=perf_counter()
    r=Stage(base,"F01")
    report={"fps":16,"size":SIZE,"crop":PAD,"shape":[33,WIDTH,WIDTH*3],"cases":{}}
    target=base/"wan/guide"
    target.mkdir(parents=True,exist_ok=True)
    still=None
    for name,sign in CASES.items():
        t=perf_counter()
        D,P=poses(r,sign)
        X=r.markers(D,P)
        geo=r.skin(D,P)
        assert geo[:,:,2].min()>-.0005
        uv=project(X,cameras(SIZE))
        frames=[]
        visible=[]
        for d,p in zip(D,P):
            photos=list(r.frames(d,p,SIZE))
            panels=[img[PAD:PAD+WIDTH,PAD:PAD+WIDTH] for img,_,_ in photos]
            for img in panels:
                assert np.all(img[[0,-1]]==BG) and np.all(img[:,[0,-1]]==BG)
            frames.append(np.hstack(panels))
            visible.append([v for _,_,v in photos])
        bgr=np.stack(frames)
        if still is None:
            still=bgr[0]
            assert cv2.imwrite(str(target/"reference.png"),still)
        assert np.array_equal(still,bgr[0]) and np.array_equal(still,bgr[-1])
        edge=edges(bgr)
        seconds=perf_counter()-t
        file=target/f"{name}.npz"
        save(file,bgr=bgr,edge=edge,uv=uv,xyz=X,visible=visible,D=D,P=P)
        assert cv2.imwrite(str(target/f"{name}.png"),np.vstack([bgr[0],bgr[16],cv2.cvtColor(edge[16],cv2.COLOR_GRAY2BGR)]))
        report["cases"][name]=dict(displacement=uv[16,:,41]-uv[0,:,41],low=geo[:,:,2].min(),
          peak_tip=X[16,41],visible=np.array(visible)[:,:,41].sum(0),render_s=seconds,sha=digest(file))
        print(name,report["cases"][name])
    report["total_s"]=perf_counter()-start
    write(target/"guide.json",report)

if __name__=="__main__":
    make(Path(sys.argv[1]))
