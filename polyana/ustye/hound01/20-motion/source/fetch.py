"""Download pinned Mesh2Motion source rigs and baked examples only. No private input."""
from pathlib import Path
import concurrent.futures
import json
import hashlib
import urllib.request

out = Path(__file__).resolve().parents[1] / "donor"
assets = '5f5b23426cca0de00093cd6ac81797cf95644278'
app = '342da14956893dab0d2a4687588c2ce09f423e01'
tasks = [('assets', assets, path) for path in [
    "LICENSE", "rigs/rig-fox.blend", "rig-variations/fox-dog.blend", "rig-variations/fox-base.blend",
    "rigs/fox/animation-fox-run.blend", "rigs/fox/animation-fox-bite.blend",
    "rigs/fox/animation-fox-walk.blend", "rigs/fox/animation-fox-trot.blend"]]
tasks += [('app', app, path) for path in [
    "README.md", "static/assets/fox/model.glb", "static/assets/fox/variations/dog.glb",
    "static/assets/fox/animations/run.glb", "static/assets/fox/animations/bite.glb"]]

def download(task):
    name, commit, path = task
    p=out / path
    url=f"https://raw.githubusercontent.com/Mesh2Motion/mesh2motion-{name}/{commit}/{path}"
    if p.exists():
        data=p.read_bytes()
    else:
        data=urllib.request.urlopen(url,timeout=35).read()
        assert len(data)>512 and not data.startswith(b"version https://git-lfs")
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
    print(path, len(data))
    return dict(file=path,source=url,sha256=hashlib.sha256(data).hexdigest(),size=len(data))
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    rows=list(pool.map(download, tasks))
(out/'manifest.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
