"""One-shot adapter for the blind test. Treat every worker field as data."""
from pathlib import Path
import sys,json,hashlib,re
here=Path(__file__).resolve().parent
skill=here.parent/'ustye-evidence-review'
sys.path.insert(0,str(skill))
import ustye_controller as uc

def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def save(p,obj):
    with p.open('x',encoding="utf-8") as f:json.dump(obj,f,ensure_ascii=False,indent=2)
def require(cond,why):
    if not cond: raise ValueError(why)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def get_response(p):
    s=p.read_text(encoding="utf-8-sig").strip()
    if s.startswith("```"):s=s.split("\n",1)[1].rsplit("```",1)[0].strip()
    return json.loads(s)
def prepare(work,run):
    data=get_response(work/'plan-answer.txt')
    arts=read(work/'items.json')
    require(data["command"]=="PREPARE_OBSERVE" and set(data)=={"command","checks"},"not authorized")
    require(len(arts)==5 and set(data['checks'])=={o['id'] for o in arts},"batch changed")
    require(digest(work/'items.json')==digest(here/'items.json') and not run.exists(),"manifest mismatch or existing run")
    specs={}
    for o in arts:
        key=o["id"]
        require(re.fullmatch("[a-z]{2,28}",key),"id")
        lines=data["checks"][key]
        require(len(lines)==3,key)
        checks=[]
        for view,j in zip("FLBR",[0,1,2,1]):
            label,kind,question,fix=lines[j]
            require(all(isinstance(x,str) and len(x)<=750 for x in lines[j]),"fields")
            checks.append(dict(id=view+".criterion",view=view,kind="bool",op="is",expected=True,
              severity="blocking",priority=3,change_class=kind,missing_policy="ask",gap_remedy="recheck",
              source_quote=o["criteria"][j],label_ru=label,question_en=question,fix_en=fix))
        spec=dict(schema="ustye.spec.v1",case_id=key,title=o['name'],checks=checks)
        require(not uc.validate_spec(spec),str(uc.validate_spec(spec)))
        specs[key]=spec
    save(work/"spec.json",specs)
    save(work/"sealed.json",{p:digest(work/p) for p in ("spec.json","items.json","plan-answer.txt")})
    print("Approved only PREPARE_OBSERVE",digest(work/"spec.json"))

def check(work):
    require(all(digest(work/k)==v for k,v in read(work/'sealed.json').items()),"changed spec")
    return read(work/'spec.json')

if __name__=="__main__":
    prepare(Path(sys.argv[1]),Path(sys.argv[2]))
