"""Only reviewed local edits, never execute a worker response."""
import sys,json,time,subprocess,shutil
from pathlib import Path
from PIL import Image,ImageChops
sys.path.insert(0,str(Path(__file__).resolve().parent))
from batch import items,src,out,shared
sys.path.insert(0,str(src))
import hybrid
from check import verify

def fix(run,folder):
    plans=json.loads((run/(folder+".json")).read_text(encoding="utf-8-sig"))
    for obj,d in items(run):
        if obj["id"] not in plans:continue
        plan=plans[obj["id"]]
        slot=plan["slot"]
        assert slot in tuple("FLBR") and len(plan["prompt"])<1200
        target=d/folder
        if (target/"checked.json").exists():continue
        target.mkdir(exist_ok=False)
        start=time.time()
        base=out/d.name
        ref=Path("Seneschal/MV")/d.name/"original.png"
        initial=base/"turn/Sheet_00001_.png"
        if not (shared/"input"/ref).exists():shutil.copyfile(initial,shared/"input"/ref)
        assert initial.read_bytes()==(shared/"input"/ref).read_bytes()
        assert not (base/folder).exists()
        ui,api=hybrid.make(8193,ref.as_posix(),f"Seneschal/{d.name}/{folder}",plan["prompt"],42,slot,False)
        verify(ui,api)
        name="02_MV_Klein_Back"
        for suf,data in [("",ui),("_api",api)]:
            (target/(name+suf+".json")).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
        with (target/"job.log").open("x") as log:
            subprocess.run([sys.executable,"-I","-B","-X","utf8",str(src/"check.py"),str(target),"--run",name],
                           stdout=log,stderr=subprocess.STDOUT,check=True)
        a=Image.open(initial).convert("RGB")
        b=Image.open(base/folder/"Sheet_00001_.png").convert("RGB")
        assert a.size==b.size==(2048,2048)
        changes={}
        for i,k in enumerate("FLBR"):
            x,y=i%2*1024,i//2*1024
            box=(x,y,x+1024,y+1024)
            before,after=a.crop(box),b.crop(box)
            delta=ImageChops.difference(before,after)
            assert bool(delta.getbbox())==(k==slot)
            if k==slot:
                def m(im):return im.convert("L").point(lambda n:255 if n>15 else 0)
                changes["mask_changed_pixels"]=ImageChops.difference(m(before),m(after)).histogram()[255]
                changes["outside_mask"]=bool(ImageChops.multiply(delta.convert("L"),ImageChops.invert(m(before))).getbbox())
        changes["seconds"]=round(time.time()-start,2)
        (target/"checked.json").write_text(json.dumps(changes))
        print(d.name,slot,changes,flush=True)
if __name__=="__main__":
    assert sys.argv[2] in ("fix","alt")
    fix(Path(sys.argv[1]),sys.argv[2])
