"""One optional, separately scored recheck on undecided panels only."""
import os,sys,json,time,urllib.request
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gate import check,read,require,digest,skill
sys.path.insert(0,str(skill.parent))
import vision_bench

work,run=map(Path,sys.argv[1:3])
specs=check(work)
raw=read(run/"grade.json")
locked=read(run/"locked.json")
jobs=[]
for key,entry in raw.items():
    decision=entry["decision"]
    for query in decision['next_queries']:
        v=query["view"]
        require(decision["action"]=="RECHECK" and decision["verdicts"][v]=="U","not an authorized recheck")
        i="FLBR".index(v)
        q=specs[key]['checks'][i]["question_en"]
        require(query["question_en"]==q,"question changed")
        p=Path(os.environ["LOCALAPPDATA"])/'Comfy-Desktop/ComfyUI-Shared/output/Seneschal'/(run.name+'_'+key)/'turn'/f'View_{i+1:05}_.png'
        require(digest(p)==locked["images"][key][v],"changed PNG")
        jobs.append((key+"_"+v,p,q))
require(0<len(jobs)<=20,"no recheck or too many tasks")
a=SimpleNamespace(model=Path(os.environ["LOCALAPPDATA"])/"Seneschal/Views/Molmo3/model",
                      dest=run/"retry",max_crops=8,split=False,only=None)
vision_bench.main(a, jobs)
