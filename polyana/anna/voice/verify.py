"""Queue UI-equivalent API prompts. No audio leaves localhost."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import time
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from workflows import root,vox,man,speech

endpoint = "http://127.0.0.1:8197/"
def api(route,data=None):
    req=Request(endpoint+route, data=json.dumps(data).encode() if data else None,
                headers={"Content-Type":"application/json"})
    try:
        with urlopen(req, timeout=30) as f:
            return json.load(f)
    except HTTPError as e:
        print(e.read().decode()[:2000])
        raise

def test(case):
    key={"source":"01","reference":"01","style":"04"}.get(case,case.removesuffix("_16k"))
    prompt=json.loads(next((root/"tools/api").glob(key+"_*.json")).read_text(encoding="utf-8"))
    if case=="source":
        prompt["1"]["inputs"]=vox(speech,man,3321)
        prompt["3"]["inputs"]["group"]="Test"
    if case=="style":
        prompt["3"]["inputs"]["style"]=True
    if case in ("03_16k","04_16k"):
        sample=root/"input/Demo_16k.wav"
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(root/"samples/source.wav"),
                        "-ar","16000","-ac","1","-c:a","pcm_s16le",str(sample)],check=True)
        prompt["1"]["inputs"]["audio"]=sample.name
    start=time.monotonic()
    task=api("prompt",dict(prompt=prompt))["prompt_id"]
    print(case, task, flush=True)
    for _ in range(960):
        time.sleep(1)
        entry=api("history/"+task).get(task)
        if entry:
            break
    else:
        raise TimeoutError(task)
    (root/"tests"/(case+".json")).write_text(json.dumps(entry,indent=2,ensure_ascii=False),encoding="utf-8")
    if entry["status"]["status_str"]!="success":
        raise RuntimeError(str(entry["status"]["messages"])[-1800:])
    result=entry["outputs"][str(len(prompt))]["audio"][0]
    path=root/"output"/result["subfolder"]/result["filename"]
    shutil.copyfile(path, root/"samples"/(case+".wav"))
    if case in ("source","reference"):
        shutil.copyfile(path, root/"input"/("Demo_"+case.title()+".wav"))
    print(path, round(time.monotonic()-start,1),flush=True)

if __name__=="__main__":
    for case in sys.argv[1:] or ["reference","source","02","03","04"]:
        test(case)
