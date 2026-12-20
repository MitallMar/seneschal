"""Make one self-contained local experiment. Keep the approved intermediates."""
import argparse
from pathlib import Path
import json
from shutil import copyfile
import sys
import subprocess
from PIL import Image

p = argparse.ArgumentParser()
p.add_argument("graphs", type=Path)
p.add_argument("run", type=Path)
p.add_argument("shared", type=Path)
p.add_argument("stage", choices=["text", "turn", "mesh"])
p.add_argument("--approved", type=Path)
p.add_argument("--seed", type=int, default=42)
p.add_argument("--steps", type=int, default=30)
p.add_argument("--views", choices=["4", "6"], default="6")
a = p.parse_args()
key = a.run.name
if not key.isascii() or not key.replace("-", "").replace("_", "").isalnum():
    raise ValueError("Choose a simple unique trial name")
name = {"text":"01_Klein_Text", "turn":"02_MV_Adapter", "mesh":"03_MV_Pixal3D"}[a.stage]
dest = a.run / a.stage
ui = json.loads((a.graphs / (name+".json")).read_text(encoding="utf-8"))
api = json.loads((a.graphs / (name+"_api.json")).read_text(encoding="utf-8"))
if a.stage != "text":
    with Image.open(a.approved) as im:
        if im.format != "PNG" or (a.stage == "mesh" and im.size != (2048, 2048)):
            raise ValueError("Use the original PNG. Pixal requires the 2048×2048 sheet.")
    ref = Path("Seneschal/MV") / key / (a.stage+".png")
    source = a.shared / "input" / ref
    source.parent.mkdir(parents=True, exist_ok=True)
    if source.exists() and source.read_bytes() != a.approved.read_bytes():
        raise FileExistsError(source)
    if not source.exists():
        copyfile(a.approved, source)
for n in ui["nodes"]:
    k = n["type"]
    opts = api[str(n["id"])]["inputs"]
    def set_value(field, value):
        named = n["widgets_values_named"]
        index = list(named).index(field)
        assert n["widgets_values"][index] == named[field] == opts[field]
        n["widgets_values"][index] = named[field] = opts[field] = value
    if k == "LoadImage":
        set_value("image", ref.as_posix())
    if k == "CLIPTextEncode":
        set_value("text", (a.run/"prompt.txt").read_text(encoding="utf-8-sig").strip())
    if k == "RandomNoise" and a.stage == "text":
        set_value("noise_seed", a.seed)
    if k == "SeneschalTurn":
        set_value("subject", (a.run/"subject.txt").read_text(encoding="utf-8-sig").strip())
        set_value("seed", a.seed)
        set_value("steps", a.steps)
        set_value("views", a.views)
    if "filename_prefix" in opts:
        set_value("filename_prefix", f"Seneschal/{key}/{a.stage}/" + opts["filename_prefix"].split("/")[-1])
dest.mkdir(parents=True, exist_ok=False)
for suffix, data in [("", ui), ("_api", api)]:
    (dest / (name+suffix+".json")).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(Path(__file__).with_name("check.py")),
                str(dest), "--run", name], check=True)
