"""Independent readback: map Godot's reordered vertices and verify all bindings.

Check all ordinary seams and supports plus actual meshes of the affected actions.
Motion deltas are measured against source, not a rescaled reference animation.
"""
from pathlib import Path
import sys
import argparse
import time
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import TARGET, LABEL, read, dump, verify, sha, k2
from deliver import METHODS
from rigdata import Body, skin_points, basis, windows
from contacts import BodyCheck,PairCheck,contacts
from import_check import matrices


def maximum(x):
    return float(np.max(x,initial=0.))


def sorted_tris(t):
    x=np.sort(t,axis=1)
    return x[np.lexsort(x.T)]


def engine_body(root,folder,batch,sp,method):
    body = Body(folder/method/sp,sp)
    a=body.a
    info, inv, allpose = matrices(root,batch,method,sp)
    assert info["sub"] == 4 and info["fps"] == body.rate
    assert info["joints"] == body.names and set(info["clips"]) == set(a.clips)
    assert abs(inv-a.inv).max() < 1.e-6
    v=info["vertices"]
    assert v==len(a.x) and info["weights"]==v*4
    with (root/batch/sp/(method+"-skin.bin")).open("rb") as f:
        x = np.fromfile(f,"<f4",v*3).reshape(-1,3)
        ids = np.fromfile(f,"<i4",v*4).reshape(-1,4)
        wt = np.fromfile(f,"<f4",v*4).reshape(-1,4)
        tri = np.fromfile(f,"<i4").reshape(-1,3)
    assert tri.shape==a.f.shape and abs(wt.sum(1)-1).max()<.0001
    # Weld only identical coordinates with compatible bone maps. Flag any ambiguity.
    if body.dog:
        dist, remap = cKDTree(body.x).query(x)
    else:
        # Distinct rigid pieces can meet at the same coordinate.
        rigid=ids[np.arange(v),wt.argmax(axis=1)]
        dist, remap = cKDTree(np.column_stack((body.x,body.part))).query(np.column_stack((x,rigid)))
    assert max(dist)<1.e-6 and len(np.unique(remap))==len(body.x)
    weights=np.zeros((v,a.J))
    np.add.at(weights,(np.arange(v)[:,None],ids),wt)
    error = float(abs(body.weight[remap]-weights).max())
    assert error<.00004
    assert np.array_equal(sorted_tris(remap[tri]),sorted_tris(body.f))
    first = np.unique(remap,return_index=True)[1]
    assert abs(weights-weights[first][remap]).max() < 1.e-6
    body.inv = inv
    body.x = x[first].astype(float)
    body.weight=weights[first]
    body.skin=basis(body.x,body.weight)
    body.local={tag:body.skin[idx] for tag,idx in body.vid.items()}
    for side,(a1,a2) in body.pairs.items():
        body.leg_skin[side]=body.skin[np.r_[body.vid[a1],body.vid[a2]]]
    poses={}
    for name,(offset,n,length,nt,terr) in info["clips"].items():
        assert nt==3*body.a.J and terr<1.e-5
        assert abs(length-body.book["clips"][name]["duration"])<2e-6
        poses[name]=allpose[offset:offset+n]
    info["weight_error"]=error
    return body,info,poses


def seam_test(b,poses):
    keys = list(poses)
    def state(name):
        row=b.book["clips"][name]
        return row["states"] if b.dog else [row["begin"],row["end"]]

    rows=[]
    for a in keys:
        for c in keys:
            if state(a)[1]!=state(c)[0]:
                continue
            u,v=poses[a][-1],poses[c][0]
            gap=maximum(k2.norm(u[:,:3,3]-v[:,:3,3]))*1000*b.scale
            deg=maximum(k2.norm(k2.rv(u[:,:3,:3] @ k2.tr(v[:,:3,:3]))))
            rows.append((a,c,gap,deg))
    return dict(count=len(rows),gap=max(rows,key=lambda r:r[2]),angle=max(rows,key=lambda r:r[3]),
                fails=[r for r in rows if r[2]>1. or r[3]>.5])


def compare_character(clip,source,post):
    b=clip.body
    scale=1000*b.scale
    delta = scale*k2.norm(source[:,:,:3,3]-post[:,:,:3,3])
    rot_error=k2.norm(k2.rv(post[:,:,:3,:3] @ k2.tr(source[:,:,:3,:3])))
    allowed=set()
    for leg in b.legs:
        if b.dog:
            allowed.update(b.chains[leg])
            allowed.add(b.index("Paw"+leg))
            if leg.startswith("F"):
                allowed.add(b.index("Scap"+leg[-1]))
        elif leg[1] in "12":
            allowed.update(b.chains[leg])
    fixed=[j for j in range(len(b.names)) if j not in allowed]
    parent=b.a.parent[1:]
    def lengths(p):
        return k2.norm(p[:,1:,:3,3]-p[:,:,:3,3][:,parent])
    peak,observer=[],[]
    for start in range(0,len(post),32):
        def surface(q):
            return skin_points(q[start:start+32] @ b.inv,b.skin)
        diff=(surface(source)-surface(post))*scale
        peak.append(k2.norm(diff).max())
        # Pixels of lateral displacement in an orthographic plan at 16 m.
        observer.append(k2.norm(diff[:,:,[0,2]]).max()*1080/16000)
    tips={}
    for tag in b.legs:
        old,new=[clip.world(clip.anchor(tag,x))*1000 for x in (source,post)]
        gap=k2.norm(old-new)
        tips[tag]=dict(maximum=maximum(gap),support=maximum(gap[clip.hold[tag]]),
                       vertical=maximum(abs(old[:,1]-new[:,1])),forward=maximum(abs(old[:,2]-new[:,2])),
                       tick=int(gap.argmax()))
    def rate(m,order):
        a=np.diff(m[::4,:,:3,3],n=order,axis=0)*clip.body.rate**order
        return float(np.sqrt(np.mean(np.sum(a*a,axis=-1))))
    motion={name:[rate(q,order) for q in (source,post)]
            for order,name in enumerate(("velocity","acceleration","jerk"),1)}
    return dict(tips=tips,peak_joint_mm=maximum(delta),peak_skin_mm=maximum(peak),
                projection16_px=maximum(observer),peak_rotation_deg=maximum(rot_error),
                fixed_mm=maximum(delta[:,fixed]),fixed_deg=maximum(rot_error[:,fixed]),
                length_delta_mm=maximum(abs(lengths(source)-lengths(post)))*scale,
                movement_rms=motion)


def one(root,folder,batch,report,sp):
    t0=time.perf_counter()
    report.mkdir(parents=True,exist_ok=False)
    reference={}
    history={}
    for method in METHODS:
        b,info,poses=engine_body(root,folder,batch,sp,method)
        if method=="original":
            original=poses
        edges=seam_test(b,poses)
        summary=dict(sampling=info["samples"],weight_error=info["weight_error"],
                     seams=edges,clips={},targets={})
        print(sp,method,"seams",edges["count"],"failed",len(edges["fails"]),flush=True)
        bc=BodyCheck(root,b)
        target_count={}
        for name,pose in poses.items():
            c=b.clip(name)
            assert pose.shape==c.original.shape
            import_error=maximum(abs(pose-c.original))
            assert import_error<.00005,(name,import_error)
            s=contacts(c,pose)
            if b.dog:
                # The identity of the lowest vertex is not fixed on a broad curved paw.
                s.pop("surface")
            s["matrix_error"]=import_error
            s["unchanged"]=bool(np.array_equal(original[name],pose))
            if name not in TARGET[sp]:
                assert s["unchanged"],(method,name,"unexpected motion")
            if b.dog:
                s["table_mm"]=max(maximum(k2.norm(c.world(c.anchor(tag,pose))[::4] -
                      np.asarray(c.meta["paws"][tag])[:,1:]))*1000 for tag in b.legs)
            summary["clips"][name]=s
            if name not in TARGET[sp]:
                continue
            arr=bc.arrays(c,pose)
            if method=="original":
                reference[name]=arr
            old=reference[name]
            screen=np.ones(arr.shape[1],bool) if b.dog else ~bc.direct
            new=(arr>0)&(old==0)&screen[None,:]
            gone=(arr==0)&(old>0)&screen[None,:]
            count=arr[:,13:] if b.dog else arr[:,screen]
            extra={}
            for side in "LR":
                pc=PairCheck(root,b,side)
                pts=c.points(side,pose)
                pair=pc.counts(pts)
                cg=pc.cgal(pts)
                pc.close()
                assert np.array_equal(pair>0,cg>0),(name,side)
                extra[side]=dict(episodes=windows(cg>0),ticks=int((cg>0).sum()),peak=int(cg.max()))
            entry=dict(parts=bc.summarize(arr),sides=extra,positive=int((count>0).sum()),
                       new=int(new.sum()),gone=int(gone.sum()),
                       increased={k:int((arr[:,i]>old[:,i]).sum()) for i,k in enumerate(bc.labels)
                                 if screen[i] and np.any(arr[:,i]>old[:,i])},
                       disconnected=0 if b.dog else int((arr[:,bc.direct]==0).sum()))
            if method!="original":
                entry["character"]=compare_character(c,original[name],pose)
            print(method,name,"remaining/new/detached",entry["positive"],entry["new"],entry["disconnected"],
                  "supports",round(s["marker"],4),round(s["sole"],4),flush=True)
            summary["targets"][name]=entry
            target_count[name]=arr
        bc.close()
        np.savez(report/(method+".npz"),**target_count)
        summary["maxima"] = {key:max(v[key] for v in summary["clips"].values())
                    for key in ("marker","sole","matrix_error",("table_mm" if b.dog else "surface"))}
        summary["low"] = min(v["low"] for v in summary["clips"].values())
        summary["support_windows"] = sum(v["windows"] for v in summary["clips"].values())
        history[method]=summary
        dump(report/(method+".json"),summary)
        print("all",method,summary["maxima"],"low",summary["low"],"elapsed",round(time.perf_counter()-t0,1),flush=True)
    return history


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("folder",type=Path)
    cli.add_argument("--case",choices=("hound","crab","both"),default="both")
    cli.add_argument("--batch",default="import01")
    cli.add_argument("--report",default="audit01")
    args=cli.parse_args()
    verify(args.work)
    for sp in (["hound","crab"] if args.case=="both" else [args.case]):
        one(args.work,args.folder,args.batch,args.work/args.report/sp,sp)
    verify(args.work)
