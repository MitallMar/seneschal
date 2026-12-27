"""Held shape and the entire closing stroke on the orc. Fixtures do not model applied loads."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from base import HERE, Body, fresh, read, require, save


def plan(out):
    from equipment.catalog import Catalog
    from equipment.grasp import Handle, Palm
    from handbench import cylinder, shape
    from hold import profile
    from sizes import variant

    cat = Catalog()
    folder = cat.file("DI-0045@rig01", "glb").parent
    cat.file("DI-0045@rig01", "bind")
    palm = Palm(Body(folder), ".R")
    book = read(HERE / "grips.json")
    fresh(out)
    for code in ("E02", "E02long", "rope22", "rope38", "E31C"):
        if code.startswith("rope"):
            handle = Handle.round(float(code[4:]))
            meshes = [cylinder(float(code[4:]))]
        else:
            ref = "DI-0097@v02" if code == "E31C" else "DI-0083@E02_model01"
            handle = profile(code.replace("long", ""))
            meshes = [shape(cat.file(ref, k)) for k in ("glb", "lod")]
        row = book["rejected" if code == "E02" else "fits"]["orc_m_" + code]
        q = np.array(row["params"])
        frames = []
        for t in np.linspace(0, 1, 121):
            delta = palm.engage(q, handle, t)
            pos, rot = palm.placement(delta, handle)
            frames.append((palm.pose(delta[4:])[2] - pos) @ rot.T + [0, 0, row["slide"]])
        data = {
            "faces": palm.faces,
            "vertices": np.array(frames, dtype=np.float32),
            "count": len(meshes),
        }
        for i, (v, f) in enumerate(meshes):
            data["v" + str(i)] = variant(v, code)
            data["f" + str(i)] = f
        np.savez(out / (code + ".npz"), **data)
    save(out / "sources.json", cat.inputs)


def audit(out):
    from equipment.screen import tree

    stats = {}
    for file in sorted(out.glob("*.npz")):
        d = np.load(file, allow_pickle=False)
        tools = [tree(d["v" + str(i)], d["f" + str(i)]) for i in range(int(d["count"]))]
        rows = []
        for i, v in enumerate(d["vertices"]):
            hand = tree(v, d["faces"])
            hits = [len(hand.overlap(tool)) for tool in tools]
            if any(hits):
                rows.append([i, hits])
        stats[file.stem] = {
            "steps": len(d["vertices"]),
            "meshes": len(tools),
            "hits": rows,
            "held": rows[-1][1] if rows and rows[-1][0] == 120 else [0] * len(tools),
        }
        print(file.stem, len(rows), stats[file.stem]["held"])
    require(len(stats) == 5 and all(stats["E02"]["held"]), "missing negative control")
    save(out / "proof.json", stats)


if __name__ == "__main__":
    if "--" in sys.argv:
        audit(Path(sys.argv[-1]))
    else:
        plan(Path(sys.argv[1]))
