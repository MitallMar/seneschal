"""Use the four original paintings per item in a local ComfyUI queue."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time
import uuid
from urllib.request import Request, urlopen

from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pixal_orc"))
import workflow

SETS = ["human_m", "coat", "orc_m", "jacket", "pack"]


def build(art, dst, template, key):
    refs = art / ("Tripo01/PNG" if key.endswith("_m") else "Tripo02/References") / key
    folder = "Seneschal/Ustye01/" + key
    target = dst / "input" / folder
    target.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for _, _, name, _ in workflow.VIEWS:
        src = refs / name
        with Image.open(src) as im:
            im.verify()
        if not (target / name).exists():
            shutil.copyfile(src, target / name)
        if src.read_bytes() != (target / name).read_bytes():
            raise RuntimeError(f"Different reference in destination: {name}")
        hashes[name] = hashlib.sha256(src.read_bytes()).hexdigest()
    graph, prompt = workflow.build(template, "pbr", 3.0)
    graph["id"] = str(uuid.uuid5(uuid.NAMESPACE_URL, folder))
    payload = {"prompt": prompt, "extra_data": {"extra_pnginfo": {"workflow": graph}}}
    encoded = json.dumps(payload, ensure_ascii=False, indent=2)
    encoded = encoded.replace(workflow.FOLDER, folder).replace("3d/PixalOrc01/", f"Ustye01/{key}/")
    encoded = encoded.replace("Orc_PBR", key + "_PBR").replace("Orc_Shape", key + "_Shape")
    data = json.loads(encoded)
    out = dst / "graphs" / key
    out.mkdir(parents=True, exist_ok=True)
    for file, obj in [("sources", hashes), ("api", data["prompt"]),
                      (key, data["extra_data"]["extra_pnginfo"]["workflow"])]:
        (out / (file + ".json")).write_text(json.dumps(obj, ensure_ascii=False, indent=2), "utf-8")
    return data, out


def submit(args, key):
    payload, out = build(args.art, args.dest, args.template, key)
    if not args.port:
        return
    host = f"http://127.0.0.1:{args.port}"
    ticket = out / "ticket.txt"
    if ticket.exists():
        job = ticket.read_text().strip()
    else:
        req = Request(host + "/prompt", json.dumps(payload).encode(), {"Content-Type": "application/json"})
        with urlopen(req, timeout=40) as response:
            job = json.load(response)["prompt_id"]
        ticket.write_text(job)
    print(key, job, flush=True)
    for _ in range(400):
        state = json.load(urlopen(host + "/history/" + job, timeout=30)).get(job)
        if state:
            status = state["status"]
            times = [info["timestamp"] for event, info in status["messages"] if "timestamp" in info]
            result = {"status": status["status_str"], "seconds": (times[-1] - times[0]) / 1000}
            if not status["completed"]:
                print(str(status)[-1500:], flush=True)
                raise RuntimeError(key)
            for node in ("372", "380"):
                item = state["outputs"][node]["3d"][0]
                file = args.dest / "result" / item["subfolder"] / item["filename"]
                assert file.is_file() and file.stat().st_size > 10000
                result[node] = file.name
            print(key, result, flush=True)
            (out / "result.json").write_text(json.dumps(result, indent=2))
            return
        time.sleep(2)
    raise TimeoutError(key)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("art", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("template", type=Path)
    p.add_argument("--port", type=int)
    p.add_argument("--sets", nargs="+", choices=SETS, default=SETS)
    args = p.parse_args()
    for key in args.sets:
        submit(args, key)
