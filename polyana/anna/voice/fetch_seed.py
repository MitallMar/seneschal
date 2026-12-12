"""Fetch only code, config and licence from the upstream tree, checking Git object IDs."""
import concurrent.futures as cf
import hashlib
import json
from pathlib import Path
import sys
import time
from urllib.request import urlopen

REV = "51383efd921027683c89e5348211d93ff12ac2a8"
BASE = "Plachtaa/seed-vc"
root = Path(sys.argv[1]) / "src" / "seed"
def read(url):
    for i in range(5):
        try:
            with urlopen(url, timeout=40) as f:
                return f.read()
        except OSError:
            if i == 4:
                raise
            time.sleep(i+1)

def copy(item):
    path = item["path"]
    if item["type"] != "blob" or not (path.startswith(("modules/", "configs/")) or path in
            {"inference.py", "inference_v2.py", "hf_utils.py", "LICENSE", "README.md", "requirements.txt"}):
        return
    target = root / path
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError(path)
    data = target.read_bytes() if target.exists() else read(f"https://raw.githubusercontent.com/{BASE}/{REV}/{path}")
    if hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest() != item["sha"]:
        raise ValueError(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    print(path, flush=True)

tree = json.loads(read(f"https://api.github.com/repos/{BASE}/git/trees/{REV}?recursive=1"))
if tree["sha"] != REV or tree["truncated"]:
    raise ValueError("Invalid tree")
with cf.ThreadPoolExecutor(5) as pool:
    list(pool.map(copy, tree["tree"]))
(root / "REVISION").write_text(REV)
