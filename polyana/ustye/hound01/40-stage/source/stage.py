"""Stage only explicit files in a new project or a named work project."""
from pathlib import Path
import shutil,json,sys,hashlib,argparse

def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def stage(args):
    folder=args.lab / "Hound"
    if not (args.lab/"project.godot").is_file() or "Сухая развилка" not in (args.lab/"project.godot").read_text(encoding="utf-8-sig"):
        raise ValueError("Select the study")
    model={}
    for pair in args.asset:
        stem,name=pair.split("=",1)
        if stem not in ("H","M","L","E","motion","mature","raw","donor"):
            raise ValueError("Unknown ID "+stem)
        src=Path(name)
        if src.suffix not in (".glb",".json"): raise ValueError("Expected GLB or motion index")
        model[src]=folder/(stem+src.suffix)
    if args.maps:
        for k in ("1k","2k","4k"):
            for name in ("albedo.png","normal.png","orm.png"):
                model[args.maps/k/name]=folder/k/name
    for src,dst in model.items():
        if not src.is_file(): raise FileNotFoundError(src)
        if dst.is_file() and digest(src)!=digest(dst) and not args.replace:
            raise FileExistsError(dst)
        if src.suffix==".json":
            info=json.loads(src.read_text(encoding="utf-8-sig"))
            assert info["fps"]==60 and info["clips"]
        if src.suffix==".glb": assert src.read_bytes()[:4]==b"glTF"
    for src,dst in model.items():
        dst.parent.mkdir(exist_ok=True,parents=True)
        if not dst.exists() or digest(dst)!=digest(src):
            shutil.copyfile(src,dst)
        assert digest(dst)==digest(src)
        print(dst.relative_to(args.lab),digest(src)[:12])

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("lab",type=Path)
    p.add_argument("asset",nargs="*")
    p.add_argument("--maps",type=Path)
    p.add_argument("--replace",action="store_true",help="Replace an earlier study import only. Keep the sources outside this folder.")
    stage(p.parse_args())
