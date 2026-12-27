"""Inference on unlabeled colour panels. No rig, masks or temporal information at inference."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from crab import *
from reader import frozen, infer, torch
from time import perf_counter

def detect(net,model,films,bs=16):
    size=films.shape[2]
    assert films.shape[1:]==(3,size,size,3) and films.dtype==np.uint8
    flat=films.reshape(-1,size,size,3)
    batches=[]
    for i in range(0,len(flat),bs):
        frames=flat[i:i+bs]
        if size!=448:
            frames=np.stack([cv2.resize(f,(448,448)) for f in frames])
        batches.append(infer(net,model,torch.as_tensor(frames,device="cuda")))
    uv,c=[np.concatenate(v) for v in zip(*batches)]
    return dict(uv=uv.reshape(-1,3,2*M,2)*(size/448),conf=c.reshape(-1,3,2*M))

def main(base):
    net,model,rec=frozen(base)
    menu=read(base/"films/index.json")
    assert menu["reader"]==rec["sha"]
    total=0
    report={}
    for key in FORMS:
        start=perf_counter()
        count=0
        for tag,item in menu["cases"].items():
            if item["profile"]!=key:
                continue
            for size,sha in item["panels"].items():
                name=f"{tag}-{size}.npz"
                path=base/"films"/name
                assert digest(path)==sha
                film=load(path)
                assert set(film)=={"bgr","cam","seconds"} and np.allclose(film["cam"],cameras(int(size)))
                assert np.allclose(np.diff(film["seconds"]),1/30)
                pred=detect(net,model,film["bgr"])
                save(base/"observed"/name,**pred,reader=rec["sha"],film=sha)
                count+=len(pred["uv"])*3
        total+=count
        report[key]=dict(shots=count,seconds=perf_counter()-start)
        print("READ",key,report[key],flush=True)
    assert total==6*(93*3+58)
    write(base/"observed/run.json",dict(stats=report,reader=rec["sha"],cut=rec["cut"],total=total))
if __name__=="__main__":
    main(Path(sys.argv[1]))
