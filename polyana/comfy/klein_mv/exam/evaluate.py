"""Use the frozen decision engine as-is. The reviewer never receives the key."""
import sys,os,re,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gate import read,save,digest,require,check,get_response,uc,skill

views="FLBR"
def evidence(work,run,stage):
    specs=check(work)
    require(digest(run/'control.json')==read(run/'locked.json')['key'],"key changed")
    batch={}
    for j,(key,spec) in enumerate(specs.items(),1):
        rec={v:c["label_ru"] for v,c in zip(views,spec["checks"],strict=True)}
        observations={}
        for i,v in enumerate(views):
            p=Path(os.environ["LOCALAPPDATA"])/'Comfy-Desktop/ComfyUI-Shared/output/Seneschal'/(run.name+'_'+key)/'turn'/f'View_{i+1:05}_.png'
            require(digest(p)==read(run/'locked.json')["images"][key][v],"image changed")
            row=read(run/'molmo'/f'{j}_{i}.json')
            if stage=="recheck" and (run/"retry"/f"{key}_{v}.json").exists():
                row=read(run/"retry"/f"{key}_{v}.json")
            require(row["png_sha256"]==digest(p) and row['answer'].strip(),'input mismatch')
            observations[v]=row["answer"]
        batch[key]=dict(checks=rec,observations=observations)
    dest=work/(stage+'-evidence.json')
    if dest.exists():require(read(dest)==batch,"observations changed since preparation")
    else:save(dest,batch)

def evaluate(work,run,stage):
    specs=check(work)
    require(digest(skill/"ustye_controller.py")==read(run/"locked.json")["controller"],"controller changed")
    data=get_response(work/(stage+"-answer.txt"))
    require(data["command"]=="EVALUATE" and set(data)=={"command","claims"},"command")
    require(set(data['claims'])==set(specs),"incomplete batch")
    records=read(work/(stage+"-evidence.json"))
    results={}
    for key,spec in specs.items():
        fields=data["claims"][key]
        require(set(fields)==set(views),key)
        ev=dict(schema="ustye.evidence.v1",case_id=key,mode="text_only",sources=["Molmo3"],views={})
        invalid=[]
        for v in views:
            text=records[key]["observations"][v]
            claim=fields[v]
            raw=dict(text=text,claims=[])
            if claim is not None:
                require(type(claim)==list and len(claim)==2 and type(claim[0])==bool and isinstance(claim[1],str),key+v)
                if uc.quote_is_grounded(claim[1],text):
                    raw["claims"].append(dict(check_id=v+".criterion",observed=claim[0],quote=claim[1],strength="direct",visibility="visible"))
                else:invalid.append(v)
            ev["views"][v]=raw
        if stage=="recheck":
            old=read(run/"grade.json")[key]
            for v in views:
                if not (run/"retry"/f"{key}_{v}.json").exists():
                    ev["views"][v]=old["input"]["views"][v]
            invalid=[v for v in invalid if (run/"retry"/f"{key}_{v}.json").exists()]
        verdict=uc.evaluate(spec,ev,{} if stage=="grade" else {"attempt":1,"recheck_rounds":1})
        require(not verdict["limits"]["write_authorization"],"unexpected authorization")
        results[key]=dict(input=ev,invalid=invalid,decision=verdict)
    save(run/(stage+".json"),results)

def score(run,stage):
    require(digest(run/'control.json')==read(run/'locked.json')['key'],"changed control")
    truth=read(run/'control.json')
    results=read(run/(stage+".json"))
    counts={c+d:0 for c in "PX" for d in "PXU"}
    for key,r in results.items():
        expected=truth[key]["grade"]
        result="".join(r["decision"]["verdicts"][v] for v in views)
        for a,b in zip(expected,result,strict=True):counts[a+b]+=1
        print(key,expected,result,r["decision"]["action"],r["invalid"])
    print(counts)
    return counts

def lock(run,work):
    truth=read(run/'control.json')
    specs=check(work)
    require(set(truth)==set(specs),"key set")
    images={}
    for key in specs:
        require(re.fullmatch("[PX]{4}",truth[key]["grade"]),"invalid scores")
        folder=Path(os.environ["LOCALAPPDATA"])/'Comfy-Desktop/ComfyUI-Shared/output/Seneschal'/(run.name+'_'+key)/'turn'
        images[key]={v:digest(folder/f'View_{i+1:05}_.png') for i,v in enumerate(views)}
    save(run/"locked.json",dict(images=images,key=digest(run/"control.json"),controller=digest(skill/"ustye_controller.py"),spec=digest(work/"spec.json")))
    print(digest(run/"locked.json"))

if __name__=="__main__":
    work,run=map(Path,sys.argv[1:3])
    stage=sys.argv[3]
    if stage=="lock":lock(run,work)
    elif stage in ("grade","recheck"):
        if sys.argv[4]=="packet": evidence(work,run,stage)
        else:
            if not (run/(stage+".json")).exists():evaluate(work,run,stage)
            score(run,stage)
