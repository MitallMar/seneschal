"""Blender background audit of imported matrices against the original chest regions."""

from pathlib import Path
import sys, json, numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).parent.resolve()
sys.path.insert(0, str(HERE.parent / "hound01/40-stage/source"))
from ground import read_skin

archive, job = map(Path, sys.argv[sys.argv.index("--") + 1 :])
groups = json.loads((archive / "review/regions.json").read_text())


def create(part, x):
    return BVHTree.FromPolygons(x, groups[part], all_triangles=True, epsilon=0.0)


result = {}
for tag, folder in [("before", archive / "50-trials/Hound02"), ("after", job)]:
    data, mat, _, _, weights = read_skin(folder)
    for name in ["run", "start", "stop", "trotRun", "runTrot"]:
        offset, n = data["clips"][name]
        dst = result.setdefault(name, {})[tag] = {k: [] for k in ("elbowR", "foreR")}
        for k in range(offset, offset + n):
            v = (weights @ mat[k]).tolist()
            body = create("body", v)
            for part, rows in dst.items():
                rows.append(len(body.overlap(create(part, v))))
for name, item in result.items():
    for part in item["before"]:
        a, b = [np.array(item[tag][part]) for tag in ["before", "after"]]
        print(
            name,
            part,
            np.sum(a > 0),
            np.sum(b > 0),
            "new",
            np.where((a == 0) & (b > 0))[0] / 4,
            "peak",
            max(a),
            max(b),
        )
(job / "chest.json").write_text(json.dumps(result))
print("PASS BVH", len(result))
