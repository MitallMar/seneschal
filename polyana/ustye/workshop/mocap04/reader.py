"""One 55+55 heatmap reader for all cameras. Only random F01 bind poses for training."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from crab import *
sys.path.insert(0,str(HERE.parent/"mocap02"))
from learn import augment, infer, DINO
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
import torch
import math

SEED=981754
class Corpus:
    def __init__(self,base,part):
        folder=base/"corpus"/part
        split=read(base/"logs"/("guard-smoke.json" if part=="smoke" else "guard.json"))["splits"][part]
        info=read(folder/"info.json")
        assert split["n"]*3==info["n"] and digest(folder/"selection.json")==split["selection"]
        for f,h in info["sha"].items():
            assert digest(folder/f)==h
        self.a=load(folder/"labels.npz")
        self.pack=(folder/"rgb.pack").read_bytes()
        self.pool=ThreadPoolExecutor(4)
        self.n=info["n"]
        assert self.a["uv"].shape==(self.n,M,2)

    def decode(self,i):
        start,end=self.a["offset"][i:i+2]
        img=cv2.imdecode(np.frombuffer(self.pack,np.uint8,end-start,start),cv2.IMREAD_COLOR)
        assert img.shape==(self.a["size"][i],)*2+(3,)
        return img if len(img)==448 else cv2.resize(img,(448,448))

    def batch(self,ix):
        images=np.stack(list(self.pool.map(self.decode,ix)))
        return (torch.as_tensor(images,device="cuda"),
                torch.as_tensor(self.a["uv"][ix],device="cuda",dtype=torch.float32),
                torch.as_tensor(self.a["visible"][ix],device="cuda"))

def boot():
    import stock
    stock.modules(OLD)
    import video2rig.reader.net as net
    assert digest(OLD/"dinov2-small/model.safetensors")==DINO
    assert digest(OLD/"dinov2-small/config.json")=="1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d"
    torch.manual_seed(SEED)
    torch.backends.cudnn.benchmark=False
    model=net.Reader(2*M,backbone=str(OLD/"dinov2-small")).to(device="cuda",memory_format=torch.channels_last)
    model.vit.set_use_kernels(False)
    assert not model.vit.use_kernels
    return net,model

def frozen(base):
    rec=read(base/"network/lock.json")
    path=base/"network/reader.pt"
    assert digest(path)==rec["sha"] and rec["marks"]==MARKS
    net,model=boot()
    model.load_state_dict(torch.load(path,weights_only=True,map_location="cuda"))
    model.eval()
    return net,model,rec

def predictions(net,model,ds,bs):
    model.eval()
    results=[]
    for j in range(0,ds.n,bs):
        images,u,v=ds.batch(np.arange(j,min(j+bs,ds.n)))
        results.append((*infer(net,model,images),u.cpu().numpy(),v.cpu().numpy()))
    return tuple(np.concatenate(x) for x in zip(*results))

def assess(arr,cut):
    uv,conf,target,vis=arr
    e=norm(uv[...,:M,:]-target)
    seen=conf[...,:M]>=cut
    ok=seen&vis
    return dict(n=int(vis.sum()),hidden=int((~vis).sum()),coverage=float(ok.sum()/max(1,vis.sum())),
                p=quant(e[ok]),hit8=float((ok&(e<=8)).sum()/max(1,vis.sum())),
                hidden_accept=float((seen&~vis).sum()/max(1,(~vis).sum())),
                amodal_hidden=quant(norm(uv[...,M:,:]-target)[~vis]))

def grade(arr):
    tests=[]
    for threshold in np.arange(.30,.91,.025):
        a=assess(arr,float(threshold))
        if a["p"]:
            score=a["hit8"]-.16*a["hidden_accept"]-.005*a["p"][0]
            tests.append((score,float(threshold),a))
    return max(tests) if tests else (-100,.3,assess(arr,.3))

def run(base,smoke,steps,bs):
    start=perf_counter()
    folder=base/("probe" if smoke else "network")
    folder.mkdir(exist_ok=False)
    assert torch.cuda.is_available() and torch.cuda.mem_get_info()[0]>7*2**30
    net,model=boot()
    ds=Corpus(base,"smoke" if smoke else "train")
    val=ds if smoke else Corpus(base,"valid")
    rgb,u,v=ds.batch(np.arange(bs))
    # Check BGR conversion, target centres and both banks, before any optimization.
    pixel=net.normalise(rgb)[0,:,0,0].cpu().numpy()
    assert np.allclose(pixel,(BG[::-1]/255.-np.array([.485,.456,.406]))/[.229,.224,.225],atol=2e-6)
    labels=net.gaussians(u.repeat(1,2,1),torch.cat([v,torch.ones_like(v)],1).float(),sigma=1.6)
    uv,conf=net.decode(labels)
    assert (conf[:,:M][~v]==0).all() and (conf[:,:M][v]>.8).all()
    assert norm((uv[:,M:]-u).cpu().numpy()).max()<.25
    rng=np.random.default_rng(SEED)
    vit=[p for n,p in model.named_parameters() if n.startswith("vit.") and p.requires_grad]
    head=[p for n,p in model.named_parameters() if not n.startswith("vit.") and p.requires_grad]
    opt=torch.optim.AdamW([{"params":vit},{"params":head}],weight_decay=.01,fused=True)
    stats=dict(seed=SEED,batch=bs,steps=steps,torch=str(torch.__version__),device=torch.cuda.get_device_name(),
               images=ds.n,validation=val.n,records=[],marks=MARKS)
    print("READY",ds.n,val.n,"seconds",round(perf_counter()-start,1),flush=True)
    ix=np.empty(0,int)
    best=-np.inf
    losses=[]
    model.train()
    t=perf_counter()
    for step in range(steps):
        if len(ix)<bs:
            ix=np.r_[ix,rng.permutation(ds.n)]
        rgb,u,v=ds.batch(ix[:bs])
        ix=ix[bs:]
        x,u=augment(net,rgb,u,step,steps)
        inside=((u>=0)&(u<448)).all(-1)
        good=torch.cat([v&inside,inside],1)
        label=net.gaussians(u.repeat(1,2,1),good.float(),sigma=1.6 if smoke else 2.-.7*step/steps)
        with torch.autocast("cuda",dtype=torch.bfloat16):
            heat=model(x)
        err=((1+9*(label>.05).float())*(heat.float()-label).square()).mean((2,3))
        loss=(err[:,:M]+.72*err[:,M:]).sum(1).mean()*100
        opt.zero_grad(set_to_none=True)
        loss.backward()
        grad=torch.nn.utils.clip_grad_norm_(model.parameters(),2.,error_if_nonfinite=True)
        if step==0:
            assert float(grad)>0 and torch.count_nonzero(model.head.weight.grad)>0
        lr=.0006*min((step+1)/(8 if smoke else 180),1)*(.05+.95*.5*(1+math.cos(math.pi*step/steps)))
        opt.param_groups[0]["lr"]=.1*lr
        opt.param_groups[1]["lr"]=lr
        opt.step()
        losses.append(loss.detach())
        j=step+1
        if j==1 or j%(20 if smoke else 200)==0 or j==steps:
            rec=dict(step=j,loss=float(torch.stack(losses).mean()),elapsed=perf_counter()-t,
                     reserved_MiB=torch.cuda.max_memory_reserved()//2**20,free_MiB=torch.cuda.mem_get_info()[0]//2**20)
            losses.clear()
            if j==steps or (not smoke and (j==400 or j%2000==0)):
                score,cut,a=grade(predictions(net,model,val,bs))
                rec.update(score=score,cut=cut,val=a)
                if score>best:
                    best=score
                    stats.update(best=j,cut=cut,quality=a)
                    if not smoke:
                        torch.save(model.state_dict(),folder/"reader.pt")
                model.train()
            stats["records"].append(rec)
            write(folder/"history.json",stats)
            print(json.dumps(rec),flush=True)
    stats["duration"]=perf_counter()-start
    write(folder/"history.json",stats)
    if smoke:
        assert stats["records"][-1]["loss"]<stats["records"][0]["loss"]*.35
    else:
        lock=dict(sha=digest(folder/"reader.pt"),cut=stats["cut"],step=stats["best"],marks=MARKS,
                  code=digest(Path(__file__)),profile=digest(HERE/"crab.py"),
                  accepted=digest(base/"logs/guard.json"))
        write(folder/"lock.json",lock)
        net,model,lock=frozen(base)
        check=assess(predictions(net,model,Corpus(base,"check"),bs),lock["cut"])
        write(folder/"check.json",check)
        print("CHECK",check,flush=True)
    print("TRAIN_OK",round(stats["duration"],2),stats["best"],flush=True)

if __name__=="__main__":
    smoke="--smoke" in sys.argv
    run(Path(sys.argv[1]),smoke,160 if smoke else 12000,16)
