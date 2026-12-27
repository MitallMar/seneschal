"""Calibrate and screen real two-LOD handles and rope sections. Only body-local intermediate files."""

import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from base import GEAR, RIGS, Body, fresh, require, save
from equipment.rig import joined


def shape(path):
    v, f, _ = joined(path)
    return v, f


def cylinder(diameter):
    a = np.arange(48) * np.pi / 24
    xy = np.stack([np.cos(a), np.sin(a)], axis=1) * diameter * 0.5
    v = np.vstack([np.column_stack([xy, np.full(48, z)]) for z in np.linspace(-220, 220, 23)])
    f = []
    for i in range(22 * 48):
        j = i + 1 if i % 48 != 47 else i - 47
        f.extend([[i, j, i + 48], [i + 48, j, j + 48]])
    return v, np.array(f)


def plan(args):
    from concurrent.futures import ProcessPoolExecutor

    from equipment.catalog import Catalog

    base = fresh(args.out)
    cat = Catalog()
    table = {
        "E11": GEAR["E11"],
        "E31": GEAR["E31"],
        "E02": "DI-0083@E02_model01",
        "E02long": "DI-0083@E02_model01",
    }
    if args.sizes:
        table = {"E31B": GEAR["E31"], "E31C": GEAR["E31"]}
    inputs = {}
    jobs = []
    for body in args.names:
        ref = RIGS[body]
        bind = cat.file(ref, "bind")
        rig = cat.file(ref, "glb").parent
        require(bind.parent == rig, "bad body")
        for code in (
            list(table)
            if args.sizes
            else (list(table) + ["rope22", "rope38"] if body == "orc_m" else ["E11", "E31"])
        ):
            files = (
                [] if code not in table else [str(cat.file(table[code], s)) for s in ("glb", "lod")]
            )
            key = body + "_" + code
            inputs[key] = {
                "code": code,
                "rig": ref,
                "asset": table.get(code, "local straight section"),
            }
            jobs.append((rig, code, files, base, key, args.count))
    save(base / "inputs.json", {"sources": cat.inputs, "jobs": inputs})
    with ProcessPoolExecutor(max_workers=4) as pool:
        for name in pool.map(candidates, jobs):
            print(name, flush=True)


def candidates(job):
    from equipment.grasp import Handle, Palm
    from hold import profile

    rig, code, files, base, key, count = job
    body = Body(rig)
    p = Palm(body, ".L" if code == "E11" else ".R")
    handle = profile(code.replace("long", "")) if files else Handle.round(float(code[4:]))
    meshes = [shape(x) for x in files] if files else [cylinder(float(code[4:]))]
    data = {"f": p.faces, "v": p.v, "labels": p.segments, "n": len(meshes)}
    for i, (v, f) in enumerate(meshes):
        from sizes import variant

        v = variant(v, code)
        data["tv" + str(i)] = v
        data["tf" + str(i)] = f
    options = [
        (0.78, 82),
        (0.95, 77),
        (0.47, 83),
        (0.78, 89),
        (0.53, 74),
        (1.45, 82),
        (0.36, 77),
        (0.68, 70),
        (1.17, 90),
        (1.75, 76),
        (0.75, 65),
        (2.2, 76),
    ]
    q = []
    frames = []
    for margin, hinge in options[:count]:
        take = p.solve(handle, margin=margin, hinge=hinge)
        q.append(take)
        path = []
        center, rot = p.placement(take, handle)
        for t in (0.0, 0.2, 0.36, 0.52, 0.65, 0.76, 0.9, 1.0):
            step = p.engage(take, handle, t)
            center, rot = p.placement(step, handle)
            V = p.pose(step[4:])[2]
            path.append((V - center) @ rot.T)
        frames.append(path)
    data["params"] = np.array(q)
    data["positions"] = np.array(frames, dtype=np.float32)
    np.savez(base / (key + ".npz"), **data)
    return key


def test(file):
    from equipment.screen import tree

    data = np.load(file, allow_pickle=False)
    obs = []
    tools = [tree(data["tv" + str(i)], data["tf" + str(i)]) for i in range(int(data["n"]))]
    faces = data["f"]
    ids = data["labels"]
    weld = np.unique(np.round(data["v"], 2), axis=0, return_inverse=True)[1].ravel()
    for trial, (q, frames) in enumerate(zip(data["params"], data["positions"])):
        name = file.stem.split("_")[-1]
        slides = {
            "E11": [10, 0, 6, 12, 4, 8, -4, 14, 2, -8, 16, 18, -12],
            "E02": [-18, -10, 0, 6, 10, 14, 20, 24],
            "E02long": [14, 10, 18, 6, 22],
        }
        choices = []
        for dz in slides.get(name, [0]):
            tr = tree(frames[-1] + [0, 0, dz], faces)
            measure = sum(len(tr.overlap(hull)) for hull in tools)
            choices.append((measure, dz))
        best_count = min(c[0] for c in choices)
        clear = sorted(dz for n, dz in choices if n == best_count)
        slide = min(clear, key=lambda z: abs(z - np.mean(clear)))
        frames = frames + [0, 0, slide]
        collisions = []
        for v in frames:
            hand = tree(v, faces)
            collisions.append([len(hand.overlap(tool)) for tool in tools])
        self_hits = np.array(
            [
                (i, j)
                for i, j in hand.overlap(hand)
                if i < j and not set(weld[faces[i]]).intersection(weld[faces[j]])
            ]
        )
        d = np.array([tools[0].find_nearest(pt)[3] for pt in frames[-1]])
        proximity = np.array([float(d[ids // 3 == k].min()) for k in range(6)])
        tips = np.array([float(d[ids == k * 3 + 2].min()) for k in range(5)])
        score = (
            100000 * sum(collisions[-1])
            + 10 * sum(map(sum, collisions))
            + len(self_hits) * 2
            + proximity.mean()
            + 0.25 * tips[1:].mean()
            + 0.17 * proximity.max()
        )
        obs.append(
            dict(
                params=q.tolist(),
                slide=slide,
                trial=trial,
                hits=collisions,
                self_hits=len(self_hits),
                gap_mm=proximity.round(3).tolist(),
                tip_mm=tips.round(3).tolist(),
                score=float(score),
            )
        )
    best = min(obs, key=lambda d: d["score"])
    print(
        file.stem,
        best["trial"],
        best["self_hits"],
        round(best["score"], 2),
        best["gap_mm"],
        best["tip_mm"],
        flush=True,
    )
    return {"selected": best, "options": obs}


if __name__ == "__main__":
    if "--" in sys.argv:
        directory = Path(sys.argv[-1])
        result = {f.stem: test(f) for f in sorted(directory.glob("*.npz"))}
        save(directory / "scores.json", result)
        print("CONTACTS", len(result))
    else:
        import argparse

        parser = argparse.ArgumentParser()
        parser.add_argument("out", type=Path)
        parser.add_argument("names", nargs="+", choices=list(RIGS))
        parser.add_argument("--count", type=int, default=10)
        parser.add_argument("--sizes", action="store_true")
        plan(parser.parse_args())
