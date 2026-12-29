"""Verify every vertex of the changed clips on the actual Blender import."""
import sys
import shutil
import subprocess
import argparse
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import TARGET, USTYE, HERE, LABEL, read, sha
from rigdata import Body
from deliver import METHODS


def make_ref(b,path):
    a=b.a
    table = cKDTree(b.x).query(a.x)[1] if b.dog else None
    mask=np.zeros(len(a.x),np.uint8)
    for k,tag in enumerate(b.pairs["L"]):
        if b.dog:
            selected=np.isin(table,b.vid[tag])
        else:
            selected=np.isin(a.ids[:,0],b.chains[tag])
        mask[selected]=k+1
    data=dict(x=a.x,w=a.w,ids=a.ids,names=list(a.clips),mark=mask,target=TARGET[b.species])
    for name in TARGET[b.species]:
        data["clip_"+name]=b.clip(name).original @ a.inv
    np.savez(path,**data)


def run(w,folder,bl,batch,sp,method):
    d=w/batch/sp/method
    d.mkdir(exist_ok=False,parents=True)
    b=Body(folder/method/sp,sp)
    assert sha(b.a.path)==read(folder/"manifest.json")[method+"/"+sp]["glb"]
    ref=d/"expected.npz"
    make_ref(b,ref)
    cmd=[bl,"--background","--factory-startup","--disable-autoexec","--threads","4",
         "--python-exit-code","1","--python",HERE/"blender_read.py","--",b.a.path,ref,d,
         USTYE.parent/"tools/capture01"]
    q=subprocess.run(list(map(str,cmd)),cwd=d,capture_output=True,timeout=420,
        creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    (d/"read.log").write_bytes(q.stdout)
    (d/"read.err").write_bytes(q.stderr)
    if q.returncode or b"MOMENTUM_BLENDER_OK" not in q.stdout or q.stderr.strip():
        raise ValueError(f"{sp}/{method} readback: {q.stdout[-500:]}, {q.stderr[-260:]}")
    a=read(d/"checked.json")
    print(sp,method,a["version"],"peak mm keys",max(i["error_key"] for i in a["proof"].values()),
          "with subframes",max(i["error_all"] for i in a["proof"].values()),flush=True)
    return d


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("folder",type=Path)
    cli.add_argument("blender",type=Path)
    cli.add_argument("--case",default="both",choices=("hound","crab","both"))
    cli.add_argument("--methods",nargs="+",default=METHODS)
    cli.add_argument("--batch",default="blender01")
    a=cli.parse_args()
    for sp in (["hound","crab"] if a.case=="both" else [a.case]):
        for key in a.methods:
            run(a.work,a.folder,a.blender,a.batch,sp,key)
