"""Single local shape job. Reuse an existing ticket, never submit it twice."""
from pathlib import Path
import sys,time,json,uuid,hashlib,shutil
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"pixal_orc"))
import workflow

src,root,template=map(Path,sys.argv[1:4])
host="http://127.0.0.1:"+str(int(sys.argv[4]))
job="Kryazh04_Shape"
dest=root/"input"/job
dest.mkdir(exist_ok=True)
def write(name,obj):
    (root/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8")
def get(url):
    with urlopen(host+url,timeout=25) as fp:
        return json.load(fp)
def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
files={}
for (_,_,name,_),p in zip(workflow.VIEWS,[src/"face.png",src/"side.png",src/"rear.png",root/"right.png"],strict=True):
    target=dest/name
    with Image.open(p) as im:
        assert im.size==(1640,1255),im.size
        im.verify()
    if not target.exists():
        shutil.copyfile(p,target)
    assert digest(p)==digest(target)
    files[name]=digest(p)
graph,api=workflow.build(template,'shape',3.)
graph["id"]=str(uuid.uuid5(uuid.NAMESPACE_URL,job))
data=json.dumps({"prompt":api,"extra_data":{"extra_pnginfo":{"workflow":graph}}},ensure_ascii=False)
data=data.replace(workflow.FOLDER,job).replace("3d/PixalOrc01/Orc_Shape","3d/Kryazh04/Pixal3D")
payload=json.loads(data)
assert len([x for x in api.values() if x["class_type"]=="LoadImage"])==4
assert not any("Texture" in x["class_type"] for x in api.values())
write("graph.json",payload["extra_data"]["extra_pnginfo"]["workflow"])
write("api.json",payload["prompt"])
write("inputs.json",files)
ticket=root/"ticket.txt"
if ticket.exists():
    job_id=ticket.read_text().strip()
else:
    queue=get("/queue")
    assert not queue["queue_running"] and not queue["queue_pending"]
    with (root/"submit.txt").open("x") as f:
        start=time.time()
        f.write(str(start))
    try:
        with urlopen(Request(host+"/prompt",data.encode("utf8"),headers={"Content-Type":"application/json"}),timeout=30) as fp:
            reply=json.load(fp)
    except HTTPError as e:
        (root/"request_error.json").write_bytes(e.read())
        raise
    job_id=reply["prompt_id"]
    ticket.write_text(job_id)
    print("QUEUED",len(api),"nodes",flush=True)
start=float((root/"submit.txt").read_text())
for _ in range(720):
    entry=get("/history/"+job_id).get(job_id)
    if entry:
        status=entry["status"]
        write("status.json",status)
        if not status["completed"]:
            raise RuntimeError(status["status_str"])
        events={k:v["timestamp"] for k,v in status["messages"] if "timestamp" in v}
        seconds=(events["execution_success"]-events["execution_start"])/1000.
        item=entry["outputs"]["380"]["3d"][0]
        result=root/"result"/item["subfolder"]/item["filename"]
        assert result.is_file() and result.stat().st_size>10000
        out=dict(seconds=seconds,until_history_s=round(time.time()-start,3),file=result.relative_to(root).as_posix(),
                 size=result.stat().st_size,sha256=digest(result),fov=3,resolution=1024)
        write("measurement.json",out)
        print(out)
        break
    time.sleep(.5)
else:
    raise TimeoutError("check existing ticket")
