"""One serial GPU queue. Never rerun an ambiguous ComfyUI submission."""
import json,sys,time,subprocess,re,os
from pathlib import Path
from PIL import Image, ImageChops

kit=Path(__file__).resolve().parent
src=kit.parent
shared=Path(os.environ["LOCALAPPDATA"])/"Comfy-Desktop/ComfyUI-Shared"
out=shared/"output/Seneschal"
def items(run):
    records=json.loads((run/"items.json").read_text(encoding="utf-8-sig"))
    assert len({obj["id"] for obj in records})==len(records)
    for obj in records:
        assert re.fullmatch("[a-z0-9_]{1,36}",obj["id"])
        assert len(obj["criteria"])==3
        yield obj,run/(run.name+"_"+obj["id"])

def run_stage(run,graphs,stage):
    assert re.fullmatch("[a-z0-9_-]+",run.name)
    for obj,d in items(run):
        d.mkdir(exist_ok=True)
        for k,f in [("mv","subject.txt"),("prompt","prompt.txt")]:
            p=d/f
            if not p.exists(): p.write_text(obj[k],encoding="utf-8")
            assert p.read_text(encoding="utf-8")==obj[k]
        files=out/d.name
        folder=files/stage
        expected={"text":"text_00001_.png","turn":"Sheet_00001_.png","mesh":"PBR_00001.glb"}[stage]
        record=d/(stage+".json")
        if record.exists():
            assert (folder/expected).is_file()
            continue
        if folder.exists() or (d/stage).exists():raise RuntimeError("Inspect queue and existing output: "+str(d))
        cmd=[sys.executable,"-I","-B","-X","utf8",str(src/"trial.py"),str(graphs),str(d),str(shared),stage]
        if stage=="turn": cmd+=["--approved",str(files/"text/text_00001_.png")]
        if stage=="mesh":
            selected=json.loads((run/"selection.json").read_text(encoding="utf8"))
            source=files/selected[obj["id"]]/"Sheet_00001_.png"
            assert source.resolve().is_relative_to(files.resolve())
            cmd+=["--approved",str(source)]
        start=time.time()
        print(time.strftime("%H:%M:%S"),stage,d.name,flush=True)
        with (d/(stage+".log")).open('x') as log:
            subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
        result=folder/expected
        assert result.is_file()
        if stage=="mesh":
            sheet=Image.open(source).convert('RGB')
            for i in range(4):
                x,y=i%2*1024,i//2*1024
                crop=Image.open(folder/f"{i+1}_00001.png").convert("RGB")
                assert not ImageChops.difference(sheet.crop((x,y,x+1024,y+1024)),crop).getbbox()
        else:
            assert Image.open(result).size==((1024,1024) if stage=="text" else (2048,2048))
        record.write_text(json.dumps(dict(start=start,seconds=round(time.time()-start,2),output=expected)))
        print(record.read_text(),flush=True)
if __name__=="__main__":
    for stage in sys.argv[3:]:
        run_stage(Path(sys.argv[1]),Path(sys.argv[2]),stage)
