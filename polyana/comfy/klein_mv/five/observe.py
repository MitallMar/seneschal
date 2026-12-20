"""One fresh visual dialogue per MV view. Artist requirements are never passed to Molmo."""
from pathlib import Path
import sys,os,time,json,urllib.request
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
from batch import items,src,out,Image,ImageChops
sys.path.insert(0,str(src))
import vision_bench

question="""Describe only what you see in this isolated object, in English. What part of it faces the camera? Describe silhouette and visible construction, materials, openings, fasteners, colored markings, counts and their visible positions. If uncertain say so. Do not invent hidden parts. At most 75 words."""

def views(run):
    for j,(obj,d) in enumerate(items(run),1):
        folder=out/d.name/"turn"
        sheet=Image.open(folder/"Sheet_00001_.png").convert("RGB")
        for i in range(4):
            path=folder/f"View_{i+1:05}_.png"
            x,y=i%2*1024,i//2*1024
            panel=Image.open(path).convert("RGB")
            assert panel.size==(1024,1024) and not ImageChops.difference(sheet.crop((x,y,x+1024,y+1024)),panel).getbbox()
            yield f"{j}_{i}",path,question

if __name__=="__main__":
    run=Path(sys.argv[1])
    q=json.load(urllib.request.urlopen("http://127.0.0.1:8193/queue",timeout=10))
    if q["queue_running"] or q["queue_pending"]:raise RuntimeError("Busy queue")
    req=urllib.request.Request("http://127.0.0.1:8193/free",b'{"unload_models":true,"free_memory":true}',{"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=10):pass
    time.sleep(2)
    a=SimpleNamespace(model=Path(os.environ["LOCALAPPDATA"])/"Seneschal/Views/Molmo3/model",
                      dest=run/"molmo",max_crops=8,split=False,only=None)
    vision_bench.main(a, list(views(run)))
