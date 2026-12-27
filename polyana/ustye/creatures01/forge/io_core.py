"""Small fail-closed primitives shared by the standalone runner and Blender."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import time

SRC = Path(__file__).resolve().parents[1]
USTYE = SRC.parent
ART = Path(os.environ.get("DOLYA_ART", "C:/Polyana/Dolya/art"))
LIB = USTYE / "library/catalog"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path):
    def pairs(items):
        data = dict(items)
        require(len(data) == len(items), f"duplicate keys in {path}")
        return data
    def invalid(x):
        raise ValueError(f"{path}: invalid number {x}")
    return json.loads(Path(path).read_text("utf-8-sig"), object_pairs_hook=pairs, parse_constant=invalid)


def write(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                          encoding="utf-8", newline="\n")


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def key(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def inside(root, rel):
    path = (root / rel).resolve()
    require(path.is_relative_to(root.resolve()) and path != root.resolve(), f"outside root {rel}")
    return path


def sources(locks, art=ART, lib=LIB):
    """Check exact revisions even after 'current' changes. Never silently update a lock."""
    paths = {}
    require(bool(locks), "empty source selection")
    for address, slots in locks.items():
        name, rev = address.split("@")
        require(re.fullmatch("DI-[0-9]{4,}", name) and rev and slots, f"source {address}")
        item = read(lib / (name + ".json"))
        require(item["id"] == name, f"catalog id {name}")
        version, = [v for v in item["versions"] if v["rev"] == rev]
        for slot, expected in slots.items():
            f, = [x for x in version["files"] if x["slot"] == slot]
            p = inside(art, f["path"])
            require(p.stat().st_size == f["bytes"] and f["sha256"] == expected == sha(p),
                    f"source hash {address}/{slot}")
            paths[f"{address}/{slot}"] = p
    return paths


def run(cmd, log, *, timeout=360, cwd=None, marker=None, env=None):
    """Always keep combined logs and check process, diagnostics and positive completion."""
    start = time.perf_counter()
    with Path(log).open("xb") as out:
        proc = sp.run(list(map(str, cmd)), stdout=out, stderr=sp.STDOUT, cwd=cwd,
                      timeout=timeout, env=env, creationflags=getattr(sp, "CREATE_NO_WINDOW", 0))
    content = Path(log).read_text("utf8", errors="replace")
    faults = re.findall(r"(?im)^.*(?:\bERROR:|Traceback \(most recent call last\)|\bFATAL:|SCRIPT ERROR|Parse Error:).*", content)
    if proc.returncode or faults or (marker and marker not in content):
        raise RuntimeError(f"{Path(log).name} exit={proc.returncode} errors={len(faults)} "
                           f"marker={marker!r} {(faults or content.splitlines())[-2:]} see {log}")
    return round(time.perf_counter() - start, 3)
