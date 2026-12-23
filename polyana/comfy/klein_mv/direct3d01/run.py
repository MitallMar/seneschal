"""Run from repo root. Local ComfyUI Views, no partner nodes."""
import hashlib, json, os, shutil, sys, time
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError

root=Path("outputs/gear07d3").resolve()
old=root.with_name("gear07pixal")
shared=Path(os.environ["LOCALAPPDATA"])/"Comfy-Desktop/ComfyUI-Shared"
def read(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def sha(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def save(p,data):
    if p.exists(): assert read(p)==data,p
    else: p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
def copy(a,b):
    b.parent.mkdir(parents=True,exist_ok=True)
    if not b.exists(): shutil.copyfile(a,b)
    assert sha(a)==sha(b)
def api(path,data=None):
    req=Request("http://127.0.0.1:8193/"+path,None if data is None else json.dumps(data).encode(),{"Content-Type":"application/json"})
    try:
        with urlopen(req,timeout=90) as r: return json.load(r)
    except HTTPError as e:
        print(e.read().decode()[:2000])
        raise

def prepare(i,last):
    assert last in (-1024,1024,1536) and 1<=i<=7
    bare=last==-1024
    last=abs(last)
    tag=("clean" if last==1024 and not bare else "v")+str(last)
    case=f"case{i}"
    src=old/case
    meta=read(src/"generation.json")
    prefix="Seneschal/gear07d3/"+case
    for name,key in [("model.glb","model"),("concept.png","source")]:
        assert sha(src/name)==meta[key]
        copy(src/name,shared/"input"/prefix/name)
    template=root/"template.json"
    assert sha(template)=="beb5d279fc3ef0796754731fd9873a5dc42a24747e0198f0bb2d3f850f15b31a"
    t=read(template)
    links={l[0]:[str(l[1]),l[2]] for l in t["links"]}
    nodes={n["id"]:n for n in t["nodes"]}
    graph={}
    def visit(k):
        n=nodes[k]
        data={a:b for a,b in n.get("widgets_values_named",{}).items() if a not in ["upload","control_after_generate","image"]}
        for inp in n["inputs"]:
            if inp["link"] is not None and not inp["name"].startswith("top_"):
                data[inp["name"]]=links[inp["link"]]
        if k==1: data["image"]=prefix+"/concept.png"
        if k==2: data["bg_removal_name"]="birefnet.safetensors"
        if k==4: data["model_file"]=prefix+"/model.glb"
        if k in (7,8,9): data["unet_name"]=f"direct3d_v3_1.1_{(512,1024,1536)[k-7]}_bf16.safetensors"
        if k==19: data["samples"]=[{512:"12",1024:"15",1536:"18"}[last],0]
        if k==20:
            data=read(src/"graph.json")["241"]["inputs"].copy()
            data["mesh"]=["19",0]
        if k==21:
            data["target_face_count"]=read(src/"mesh.json")["triangles"]
            if bare: data["mesh"]=["19",0]
        if k==22: data["filename_prefix"]=prefix+f"/{tag}/model"
        graph[str(k)]={"class_type":n["type"],"inputs":data}
        for v in data.values():
            if isinstance(v,list) and v[0] not in graph: visit(int(v[0]))
    visit(22)
    d=root/case if last==1536 else root/("pilot1024" if bare else f"pilot{tag}")/case
    d.mkdir(exist_ok=True,parents=True)
    save(d/"graph.json",graph)
    return d,graph,shared/"output"/prefix/tag

def run(i,last):
    d,g,out=prepare(i,last)
    if (d/"generation.json").is_file():
        record=read(d/"generation.json")
        assert record["graph"]==sha(d/"graph.json") and record["original"]==sha(old/d.name/"model.glb")
        assert record["model"]==sha(d/"model.glb")
        print(i,last,"verified existing",record["seconds"],flush=True)
        return
    ticket=d/"ticket.txt"
    if not ticket.exists():
        assert not list(out.glob("*.glb"))
        assert not any(api("queue").values())
        pid=api("prompt",{"prompt":g})["prompt_id"]
        ticket.write_text(pid)
    pid=ticket.read_text()
    for _ in range(2400):
        h=api("history/"+pid).get(pid)
        if h:break
        time.sleep(1)
    else: raise TimeoutError(pid)
    status=h["status"]
    save(d/"status.json",status)
    if status["status_str"]!="success":
        raise RuntimeError([(v.get("node_id"),v.get("exception_message","")[:600]) for k,v in status["messages"] if k=="execution_error"])
    a,b=[v["timestamp"] for k,v in status["messages"] if k in ("execution_start","execution_success")]
    model,=out.glob("model*.glb")
    copy(model,d/"model.glb")
    save(d/"generation.json",dict(seconds=(b-a)/1000,model=sha(model),original=sha(old/d.name/"model.glb"),graph=sha(d/"graph.json")))
    print(i,last,(b-a)/1000,flush=True)

if __name__=="__main__":
    for i in map(int,sys.argv[2:]):
        if sys.argv[1]=="prep": prepare(i,1536)
        else: run(i,int(sys.argv[1]))
