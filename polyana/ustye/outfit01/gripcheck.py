"""Independent BVH on exported fingers, haft, grip stops, shield and neighbours in Blender."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from base import require, save
from equipment.screen import tree
from reading import Actor


def audit(path, all_frames=True):
    a = Actor(path)
    metrics = {}
    tests = [
        ("EQ13.R", "E31"),
        ("EQ13.L", "E11"),
        ("E11", "E31"),
        ("E18.R", "E31"),
        ("E18.L", "E11"),
        ("E16", "E31"),
        ("E31", "E39"),
        ("E18.L", "E31"),
        ("E18.R", "E11"),
    ]
    for clip in ("Watch", "Grasp"):
        if clip not in a.g.clips:
            continue
        result = metrics[clip] = {"samples": 0, "crossings": {}, "control": []}
        for f, skin in a.frames(clip, 2 if all_frames else 1):
            result["samples"] += 1
            verts = {}
            trees = {}
            ext = {}

            def mesh(key):
                if key not in verts:
                    v = verts[key] = a.items[key].pose(skin)
                    ext[key] = v.min(0), v.max(0)
                return verts[key]

            def bvh(key):
                if key not in trees:
                    trees[key] = tree(mesh(key), a.items[key].f)
                return trees[key]

            for i, j in tests:
                mesh(i)
                mesh(j)
                if np.any(ext[i][1] < ext[j][0]) or np.any(ext[j][1] < ext[i][0]):
                    continue
                hit = bvh(i).overlap(bvh(j))
                if hit:
                    result["crossings"].setdefault(i + "/" + j, []).append([float(f), len(hit)])
            if f == 17:
                for key, other in tests[:2]:
                    delta = skin[a.g.names["Hand." + key[-1]], :3, 0] * 24
                    n = max(
                        len(tree(mesh(other) + sign * delta, a.items[other].f).overlap(bvh(key)))
                        for sign in (-1, 1)
                    )
                    result["control"].append(n)
        require(len(result["control"]) == 2 and min(result["control"]) > 0, "control missed hand")
    return {"file": a.g.sha, "results": metrics}


if __name__ == "__main__":
    root, dest, *flags = sys.argv[sys.argv.index("--") + 1 :]
    out = {}
    for k in ("detail", "lod"):
        report = out[k] = audit(Path(root) / (k + ".glb"), not flags)
        for clip, d in report["results"].items():
            print(
                k,
                clip,
                d["samples"],
                {name: (len(v), v[0], v[-1]) for name, v in d["crossings"].items()},
                flush=True,
            )
    save(Path(dest), out)
    print("GRIP_REPORT")
