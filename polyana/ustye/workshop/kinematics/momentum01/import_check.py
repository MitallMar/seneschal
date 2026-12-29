"""Import isolated GLB copies in a portable Godot 4.8 via the existing workshop."""
from pathlib import Path
import sys
import argparse
import shutil
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import HERE, USTYE, LABEL, RATE, sha, read
from deliver import METHODS
sys.path.insert(0,str(USTYE/"creatures01"))
from forge import engine


def import_models(work, folder, runtime, batch, species, parts=4):
    exe=engine.runtime(work,runtime)
    destination=work/batch/species
    destination.mkdir(parents=True,exist_ok=False)
    models={k:folder/k/species/(LABEL[species]+".glb") for k in METHODS}
    manifest=read(folder/"manifest.json")
    for k,path in models.items():
        assert sha(path)==manifest[k+"/"+species]["glb"]
    version=engine.prepare(exe,destination,models,RATE[species])
    shutil.copyfile(HERE/"readback.gd",destination/"stage"/"readback.gd")
    engine.invoke(exe,destination,"sample",["--headless","--quit-after","20",
        "--script","res://readback.gd","--",destination.as_posix(),str(RATE[species]),str(parts)],
        "MOMENTUM_READBACK_OK")
    for key,v in read(destination/"godot.json").items():
        print(version,key,species,len(v["clips"]),v["samples"],v["vertices"],flush=True)


def matrices(work,kind,method,species):
    path=work/kind/species
    info=read(path/"godot.json")[method]
    n=len(info["joints"])
    data=np.fromfile(path/(method+"-poses.bin"),np.float32).reshape(-1,n,4,3)
    assert len(data)==info["samples"]+1
    mat=np.broadcast_to(np.eye(4),(len(data),n,4,4)).copy()
    mat[:,:,:3,:]=data.transpose(0,1,3,2)
    return info,mat[0],mat[1:]


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("research",type=Path)
    cli.add_argument("runtime",type=Path)
    cli.add_argument("--case",choices=("hound","crab","both"),default="both")
    cli.add_argument("--batch",default="import01")
    cli.add_argument("--parts",type=int,default=4)
    args=cli.parse_args()
    for sp in (["hound","crab"] if args.case=="both" else [args.case]):
        import_models(args.work,args.research,args.runtime,args.batch,sp,args.parts)
