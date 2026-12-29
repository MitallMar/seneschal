"""Paired Kinematics 2.0 trials. Keep the inputs and raw diagnostics separate."""
from pathlib import Path
import argparse
import time
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import dump,TARGET,verify,RATE
from contacts import Body,BodyCheck,contacts,test,windows
from repair import Correction
from shoulder import finish
import numpy as np


def stats(bc,clip,base,out):
    today = bc.summarize(out)
    ref = bc.summarize(base)
    zones = {}
    for i,k in enumerate(bc.labels):
        if not bc.body.dog and bc.direct[i]:
            continue
        x,y = base[:,i],out[:,i]
        if not (x.any() or y.any()):
            continue
        zones[k] = dict(before=ref.get(k,(0,0,0)),after=today.get(k,(0,0,0)),
                        new=np.where((y>0)&(x==0))[0].tolist(),
                        gone=np.where((x>0)&(y==0))[0].tolist(),
                        increase=np.where(y>x)[0].tolist(),delta=int(y.sum()-x.sum()))
    return zones


def run(root, dest, mode, sp, clips, methods, compare=True, verbose=False):
    from solvers import check
    verify(root)
    test(root)
    b = Body(root/"input"/sp,sp)
    checker = BodyCheck(root,b)
    for name in clips:
        path = dest/name
        path.mkdir(parents=True,exist_ok=False)
        print("Checking", name,flush=True)
        c = b.clip(name)
        base = checker.arrays(c,c.original)
        initial = contacts(c,c.original)
        arrays = dict(base=base)
        results = dict(original=initial,mode=mode)
        for method in methods:
            start = time.perf_counter()
            summary = dict(pairs={})
            edits = {}
            secondary = {}
            c.scapula = {}
            for side in "LR":
                t = Correction(root,c,side,mode=mode)
                v, log = t.run(method,verbose=verbose)
                edits[side] = v
                arrays[method+side] = v
                summary["pairs"][side] = dict(before=int(np.count_nonzero(t.ref)),
                                            episodes=windows(t.ref>0),solve=log)
                t.close()
                if mode=="axial" and b.dog:
                    secondary[side],audit = finish(root,c,side,v)
                    summary["pairs"][side]["fold"] = audit
                    arrays[method+side+"scap"] = secondary[side]
            c.scapula=secondary
            result = b.a.global_poses(c.apply(edits))
            summary["wall"] = time.perf_counter()-start
            change = result-c.original
            d = checker.arrays(c,result,np.any(change!=0,axis=(1,2,3)),base)
            arrays[method] = d
            summary["zones"] = stats(checker,c,base,d)
            summary["floor"] = contacts(c,result)
            summary["joints_mm"] = float(np.linalg.norm(change[:,:,:3,3],axis=2).max()*1000*b.scale)
            summary["leg_mm"] = {leg:float(np.linalg.norm(c.anchor(leg,result)-c.anchor(leg,c.original),axis=1).max()*1000*b.scale) for leg in b.legs}
            if not b.dog:
                summary["detached"] = {checker.labels[i]:np.where(d[:,i]==0)[0] for i in np.flatnonzero(checker.direct) if not d[:,i].all()}
            results[method] = summary
            print(method, "remaining", {key:z["after"][0] for key,z in summary["zones"].items() if z["after"][0] and (not b.dog or key in ("FR/HR","FL/HL"))},
                  "new", {k:len(z["new"]) for k,z in summary["zones"].items() if z["new"]},
                  "feet", round(max(summary["leg_mm"].values()),2),
                  "floor",tuple(round(summary["floor"][k],3) for k in ("marker","sole","low")),
                  "seconds",round(summary["wall"],2),flush=True)
        if len(methods)==2:
            results["peak_cmd_delta_deg"] = float(max(np.max(abs(arrays[methods[0]+s]-arrays[methods[1]+s])) for s in "LR"))
            results["mask_disagreement"] = int(np.count_nonzero((arrays[methods[0]]>0) != (arrays[methods[1]]>0)))
            print("difference", results["peak_cmd_delta_deg"],results["mask_disagreement"],flush=True)
        np.savez(path/"trial.npz",**arrays)
        dump(path/"trial.json",results)
    checker.close()
    verify(root)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("run")
    cli.add_argument("--case",choices=("hound","crab","both"),default="both")
    cli.add_argument("--mode",choices=("initial","guard","protected","axial"),default="axial")
    cli.add_argument("--clip",nargs="*")
    cli.add_argument("--methods",nargs="+",default=["momentum","scipy"])
    cli.add_argument("--verbose",action="store_true")
    args=cli.parse_args()
    for sp in (["hound","crab"] if args.case=="both" else [args.case]):
        run(args.work,args.work/"diags"/args.run,args.mode,sp,args.clip or TARGET[sp],args.methods,verbose=args.verbose)
