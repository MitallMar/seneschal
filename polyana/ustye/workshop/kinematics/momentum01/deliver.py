"""Package playable comparisons in new lab directories. Never change a DI revision."""
import argparse
from pathlib import Path
import sys
import shutil
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import Asset, read, dump, sha, verify, copy_once, LABEL, TARGET, RATE
from rigdata import Body

METHODS = ("original","scipy","momentum")
META = {"hound":"motion.json","crab":"route.json"}


def calculate(b, method, trial):
    edits = {}
    for name in TARGET[b.species]:
        study = trial/name
        record = read(study/"trial.json")
        assert record["mode"] == "axial"
        assert not any(z["new"] for z in record[method]["zones"].values())
        assert not record[method].get("detached")
        c = b.clip(name)
        c.transport = True
        c.compensate = .22
        with np.load(study/"trial.npz",allow_pickle=False) as data:
            u = {j:data[method+j] for j in "LR"}
            if b.dog:
                c.scapula = {j:data[method+j+"scap"] for j in "LR"}
        q = c.apply(u)[0]
        src = c.keys[0]
        assert np.array_equal(q[[0,1,-2,-1]],src[[0,1,-2,-1]])
        assert abs(np.linalg.norm(q,axis=2)-1).max() < 3e-6
        changed = np.flatnonzero((q!=src).any(axis=(0,2)))
        assert len(changed)
        edits[name] = {(j,"rotation"): q[:,j] for j in changed}
    return edits


def check_output(b,dest,edits):
    dst = Asset(dest/(LABEL[b.species]+".glb"))
    a = b.a
    assert a.clips.keys() == dst.clips.keys()
    assert dst.raw.startswith(a.raw)
    for k in ("nodes","skins","meshes","materials","images","textures"):
        assert a.doc.get(k)==dst.doc.get(k)
    checks={}
    for name in a.clips:
        count = 0
        edit = edits.get(name,{})
        if not edit:
            assert a.clips[name]==dst.clips[name]
        for (k,v),(kk,w) in zip(a.channels(name),dst.channels(name),strict=True):
            assert k==kk and v.get("interpolation")==w.get("interpolation")
            assert np.array_equal(a.array(v["input"]),dst.array(w["input"]))
            original = a.array(v["output"])
            expect = np.asarray(edit.get(k,original),dtype=original.dtype)
            written = dst.array(w["output"])
            assert np.array_equal(written,expect)
            count += int(np.any(written!=original,axis=1).sum())
        if count:
            checks[name]=dict(changed_keys=count,rotations=[a.names[k] for k,t in edit])
    assert checks.keys()==edits.keys()
    return checks


def export(w,folder,series):
    verify(w)
    result = {}
    for sp,label in LABEL.items():
        b = Body(w/"input"/sp,sp)
        for method in METHODS:
            dest = folder/method/sp
            dest.mkdir(parents=True,exist_ok=False)
            path = dest/(label+".glb")
            meta = dest/META[sp]
            source = b.base/META[sp]
            if method == "original":
                copy_once(b.a.path,path,sha(b.a.path))
                copy_once(source,meta,sha(source))
                edits={}
            else:
                edits = calculate(b,method,w/"diags"/series)
                b.a.export(path,edits)
                if b.dog:
                    out = Asset(path)
                    book = read(source)
                    for name in edits:
                        c = b.clip(name)
                        poses = out.global_poses(out.keys(name,b.rate))
                        for leg in b.legs:
                            row = book["clips"][name]["paws"][leg]
                            points = c.world(c.anchor(leg,poses))[::4]
                            prev = c.world(c.anchor(leg,c.original))[::4]
                            assert abs(prev-np.array(row)[:,1:]).max() < 3e-6
                            change = np.linalg.norm(points-prev,axis=1) > 2e-6
                            assert not np.any(change & c.hold[leg][::4])
                            for i in np.flatnonzero(change):
                                row[i][1:] = points[i].round(8).tolist()
                    dump(meta,book)
                else:
                    copy_once(source,meta,sha(source))
            if not b.dog:
                copy_once(b.base/"feet.json",dest/"feet.json",sha(b.base/"feet.json"))
            checks = check_output(b,dest,edits)
            result[f"{method}/{sp}"] = dict(glb=sha(path),motion=sha(meta),
                                            clips=len(b.a.clips),changes=checks)
            print(method,sp,len(checks),sum(z["changed_keys"] for z in checks.values()),sha(path)[:16])
    dump(folder/"manifest.json",result)
    verify(w)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path)
    p.add_argument("dest",type=Path)
    p.add_argument("--series",default="paired")
    args=p.parse_args()
    export(args.work,args.dest,args.series)
