"""Diagnostic only after baseline scoring. Never modify the base weights or threshold."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from readfilm import detect
from reader import *
from motion import observations,rays,joints
from score import metrics,pixel_metrics,direct,original,csvwrite,keys
from outline import rough,refine

def tune(base):
    start=perf_counter()
    net,model,rec=frozen(base)
    folder=base/"adapt"
    assert not (folder/"decoder.pt").exists()
    rng=np.random.default_rng(413772)
    torch.manual_seed(413772)
    model.train()
    model.vit.eval()
    model.fine.eval()
    for name,p in model.named_parameters():
        p.requires_grad=not name.startswith(("vit.","fine."))
    params=[p for p in model.parameters() if p.requires_grad]
    opt=torch.optim.AdamW(params,lr=.00022,weight_decay=.01,fused=True)
    data=Corpus(folder,"train")
    memory=Corpus(base,"train")
    info=dict(parent=rec["sha"],cut=rec["cut"],steps=600,seed=413772,
              total=sum(p.numel() for p in model.parameters()),trained=sum(p.numel() for p in params),
              source_replay=4,target=12,progress=[])
    t=perf_counter()
    for step in range(600):
        new=data.batch(rng.choice(data.n,12,replace=False))
        old=memory.batch(rng.choice(memory.n,4,replace=False))
        rgb,u,v=[torch.cat([a,b]) for a,b in zip(new,old)]
        x,u=augment(net,rgb,u,step,600)
        inframe=((u>=0)&(u<448)).all(-1)
        labels=net.gaussians(u.repeat(1,2,1),torch.cat([v&inframe,inframe],1).float(),sigma=1.35)
        with torch.autocast("cuda",dtype=torch.bfloat16):
            heat=model(x)
        err=((1+9*(labels>.05).float())*(heat.float()-labels).square()).mean((2,3))
        w=torch.ones(M,device="cuda")
        w[[13,14,15,16,41,42,49,50,53]]=2.5
        loss=((err[:,:M]+.72*err[:,M:])*w).sum(1).mean()*100
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params,2.,error_if_nonfinite=True)
        opt.param_groups[0]["lr"]=.00022*min(1.,(step+1)/25)*(.55+.45*math.cos(math.pi*step/600))
        opt.step()
        if (step+1)%100==0:
            s=dict(step=step+1,loss=float(loss.detach()),sec=perf_counter()-t)
            print("TUNE",s,flush=True)
            info["progress"].append(s)
    torch.cuda.synchronize()
    info["train_s"]=perf_counter()-t
    torch.save({n:w for n,w in model.state_dict().items() if not n.startswith(("vit.","fine."))},folder/"decoder.pt")
    info["sha"]=digest(folder/"decoder.pt")
    info["seconds"]=perf_counter()-start
    assert digest(base/"network/reader.pt")==rec["sha"]
    info["new_check"]=assess(predictions(net,model,Corpus(folder,"check"),16),rec["cut"])
    info["old_check"]=assess(predictions(net,model,Corpus(base,"check"),16),rec["cut"])
    write(folder/"tune.json",info)
    print("TUNED",info["seconds"],info["trained"],info["total"],flush=True)

def predict(base):
    folder=base/"adapt"
    info=read(folder/"tune.json")
    net,model,rec=frozen(base)
    assert rec["sha"]==info["parent"] and digest(folder/"decoder.pt")==info["sha"]
    state=model.state_dict()
    state.update(torch.load(folder/"decoder.pt",weights_only=True,map_location="cuda"))
    model.load_state_dict(state,strict=True)
    model.eval()
    for tag in read(base/"films/index.json")["cases"]:
        file=base/"films"/(tag+"-448.npz")
        result=detect(net,model,load(file)["bgr"])
        save(folder/"pred"/file.name,**result,film=digest(file),decoder=info["sha"])

def compare(base,edges=False):
    folder=base/"adapt"
    book=read(folder/"tune.json")
    summary=[]
    rays_out=[]
    px=[]
    for tag,rec in keys(base).items():
        key=rec["asset"]
        r=Stage(base,key)
        meta=dict(key=key,clip=rec["clip"],mode="trio")
        ref=original(base,r,rec["clip"])
        file=tag+"-448.npz"
        pred=load(folder/"pred"/file)
        gt=load(base/"vault"/file)
        assert pred["decoder"]==book["sha"] and pred["film"]==gt["film"]
        obs=observations(pred,cameras(448),book["cut"])
        xyz,ok=rays(obs)
        px.extend(dict(**meta,**x) for x in pixel_metrics(r,gt,pred,3,book["cut"]))
        rays_out.extend(dict(**meta,**x) for x in direct(r,ref,dict(rays=xyz,valid=ok)))
        state=joints(r,obs)
        summary.append(dict(**meta,method="joint",**metrics(r,ref,state)))
        if edges and key=="F03":
            frames=load(base/"films"/file)["bgr"]
            init=rough(r,cameras(448),frames,obs,state)
            fit,log=refine(r,cameras(448),frames,init,obs)
            save(folder/"solve"/file,D=fit[0],P=fit[1])
            summary.append(dict(**meta,method="rgb",**metrics(r,ref,fit)))
    for label,rows in [("points",px),("rays",rays_out),("poses",summary)]:
        csvwrite(folder/(label+".csv"),rows)
    print("ADAPT_OK",len(summary),flush=True)

if __name__=="__main__":
    base=Path(sys.argv[1])
    if "--train" in sys.argv:
        tune(base)
        predict(base)
    compare(base,"--edges" in sys.argv)
