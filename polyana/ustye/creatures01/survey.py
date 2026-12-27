"""Offline accounting of historical controls. Does not rebuild or train."""
import ast
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from forge.io_core import SRC, USTYE, read, require, sources, write

GROUPS = """hound01 houndlook01 houndmix01 borzye01 houndturn02 houndrun01
workshop/kinematics/pilot workshop/mocap01 workshop/mocap02 workshop/mocap03
workshop/mocap04 carriers01 shift26/20-motion/ready/M3/таран/v01""".split()


def survey():
    groups, blocks, rigs = {}, defaultdict(list), {}
    for g in GROUPS:
        files = sorted(f for f in (USTYE/g).rglob("*") if f.suffix in (".py", ".gd"))
        require(files, "missing " + g)
        groups[g] = {"files": len(files), "lines": sum(len(f.read_bytes().splitlines()) for f in files)}
        for f in files:
            if f.suffix == ".py":
                for n in ast.walk(ast.parse(f.read_text("utf-8-sig"))):
                    if isinstance(n, ast.FunctionDef) and n.end_lineno - n.lineno >= 5:
                        digest = hashlib.sha256(ast.dump(n).encode()).hexdigest()
                        blocks[digest].append([g, f.relative_to(USTYE/g).as_posix(), n.name, n.end_lineno-n.lineno+1])
    repeats = [v for v in blocks.values() if len(set(r[0] for r in v)) > 1]
    inputs = sources(read(SRC/"sources.json"))
    for address, f in inputs.items():
        name, slot = address.split("/")
        if slot != "glb":
            continue
        with f.open("rb") as stream:
            magic, version, size, length, chunk = struct.unpack("<4sIII4s", stream.read(20))
            require((magic, version, size, chunk) == (b"glTF", 2, f.stat().st_size, b"JSON"), name)
            gltf = json.loads(stream.read(length))
        skin, = gltf["skins"]
        joints = [gltf["nodes"][i]["name"] for i in skin["joints"]]
        clips = [a["name"] for a in gltf["animations"]]
        require(len(set(joints)) == len(joints) and len(set(clips)) == len(clips), name)
        rigs[name] = dict(joints=joints, clips=clips, images=len(gltf.get("images", [])))
    return dict(groups=groups, duplicates=repeats, rigs=rigs, locks=len(inputs),
                source_bytes=sum(p.stat().st_size for p in inputs.values()))


if __name__ == "__main__":
    result = survey()
    if len(sys.argv) > 1:
        write(sys.argv[1], result)
    print("locks", result["locks"], "bytes", result["source_bytes"],
          *[sum(g[k] for g in result["groups"].values()) for k in ("files", "lines")],
          "repeated lines", sum(len(g[1:]) * g[0][-1] for g in result["duplicates"]))
    for address, r in result["rigs"].items():
        print(address, len(r["joints"]), len(r["clips"]), r["clips"][:4])
