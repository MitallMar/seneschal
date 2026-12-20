"""Validate graph wiring and optionally run a single local test."""
import argparse
import json
from pathlib import Path
import time
from urllib.request import urlopen, Request
from urllib.error import HTTPError


def verify(workflow, api):
    nodes = {n["id"]: n for n in workflow["nodes"]}
    assert set(map(str, nodes)) == api.keys()
    for e, src, slot, dst, inp, typ in workflow["links"]:
        a = nodes[src]["outputs"][slot]
        b = nodes[dst]["inputs"][inp]
        assert e in a["links"] and b["link"] == e
        assert set(a["type"].split(",")) & set(b["type"].split(",")) & set(typ.split(","))
        assert api[str(dst)]["inputs"][b["name"]] == [str(src), slot]
    if "324" in api:
        angles = []
        pair = "left" not in api["324"]["inputs"] and "right" not in api["324"]["inputs"]
        for view in (("front","back") if pair else ("front", "left", "back", "right")):
            save = api["324"]["inputs"][view][0]
            crop = api[save]["inputs"]["images"][0]
            box = api[crop]["inputs"]["crop_region"]
            assert (box["width"], box["height"]) == (1024, 1024)
            angles.append((box["x"], box["y"]))
        assert angles == ([(0, 0), (0, 1024)] if pair else [(0, 0), (1024, 0), (0, 1024), (1024, 1024)])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--run", choices=["01_Klein_Edit", "01_Klein_Text", "01_Ustye_Style", "02_MV_Adapter", "02_Klein_Turn", "02_MV_Klein_Back", "03_MV_Pixal3D"])
    p.add_argument("--port", type=int, default=8193)
    args = p.parse_args()
    base = f"http://127.0.0.1:{args.port}"
    for path in sorted(args.folder.glob("*_api.json")):
        name = path.stem[:-4]
        api = json.loads(path.read_text(encoding="utf-8"))
        graph = json.loads((args.folder / (name+".json")).read_text(encoding="utf-8"))
        verify(graph, api)
        print(name, len(graph["links"]), "links OK", flush=True)
        if name != args.run:
            continue
        data = {"prompt": api, "extra_data": {"extra_pnginfo": {"workflow": graph}}}
        req = Request(base+"/prompt", json.dumps(data).encode(), {"Content-Type": "application/json"})
        try:
            job = json.load(urlopen(req, timeout=30))["prompt_id"]
        except HTTPError as e:
            print(e.read().decode()[:2000])
            raise
        print(job, flush=True)
        until = time.monotonic() + 1800
        while time.monotonic() < until:
            item = json.load(urlopen(base+"/history/"+job, timeout=20)).get(job)
            if item:
                if item["status"]["status_str"] != "success":
                    for kind, event in item["status"]["messages"]:
                        if kind == "execution_error":
                            print(event["node_id"], event["exception_message"][-1600:])
                    raise SystemExit(1)
                print(str(item["outputs"])[:750])
                break
            time.sleep(2)
        else:
            raise TimeoutError(job)
