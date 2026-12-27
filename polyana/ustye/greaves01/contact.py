"""Collision audit on the two assembled legs, in mm. Blender BVH and sampled skin."""

import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from collections import Counter

import numpy as np
from base import Body, legs, points, positions, save, sha
from boot_test import Shoe, candidates, tree
from equipment.rig import joined
from equipment.screen import intersections


class Geometry:
    def __init__(self, src, final):
        self.v, self.f, self.names = joined(src)
        self.tree = tree(self.v, self.f)
        self.lo = self.v.min(0) - 0.02
        self.hi = self.v.max(0) + 0.02
        self.sha = sha(src)
        self.final = final

    def hits(self, verts, faces):
        other = candidates(verts, faces, self.lo, self.hi)
        if other is None:
            return []
        return self.tree.overlap(other)

    def detail(self, ix):
        ids = np.asarray(ix)
        q = self.v[self.f[ids]].reshape(-1, 3)
        return {
            "n": len(ix),
            "nodes": dict(Counter(map(str, self.names[ids]))),
            "min": q.min(0).round(2).tolist(),
            "max": q.max(0).round(2).tolist(),
        }


def run(src, case, dest, final=False, rate=1, step=1, clips=(), modes=("bare", "boot")):
    start = time.perf_counter()
    b = Body(src)
    pair = legs(b)
    shoe = Shoe(case / "boots.glb", b)
    gear = {}
    records = {}
    for mode in modes:
        for suffix in ("", "_lod"):
            key = mode + suffix
            path = case / mode
            mesh = (
                path / "coat" / ("steel" + suffix + ".glb")
                if final
                else path / ("raw" + suffix + ".glb")
            )
            gear[key] = Geometry(mesh, final)
            records[key] = {
                "mesh": gear[key].sha,
                "body": 0,
                "shoe": 0,
                "pair": 0,
                "controls": [],
                "fail": [],
            }
    samples = Counter()
    for c, frame, pose in positions(b, rate):
        if clips and c not in clips:
            continue
        if step != 1 and frame % step and frame not in (6, 15, 20, 22, 25, 33, 38):
            continue
        samples[c] += 1
        world = b.skin(pose)
        feet = shoe.skin(pose)
        matrices = [l.frame(pose) for l in pair]
        relative = np.linalg.inv(matrices[0]) @ matrices[1]
        for key, g in gear.items():
            r = records[key]
            hits = intersections(g.tree, (g.lo, g.hi), g.v, g.f, relative)
            r["pair"] += 1
            if hits:
                r["fail"].append(
                    dict(
                        clip=c,
                        frame=frame,
                        side="both",
                        kind="pair",
                        **g.detail([a for a, _ in hits]),
                    )
                )
        for l, m in zip(pair, matrices):
            inv = np.linalg.inv(m)
            v = points(inv, world)
            boots = points(inv, feet)
            for key, g in gear.items():
                r = records[key]
                for kind, verts, faces in (("body", v, b.f), ("shoe", boots, shoe.f)):
                    if kind == "shoe" and key.startswith("bare"):
                        continue
                    hits = g.hits(verts, faces)
                    r[kind] += 1
                    if hits:
                        r["fail"].append(
                            dict(
                                clip=c,
                                frame=frame,
                                side=l.tag,
                                kind=kind,
                                **g.detail([a for a, _ in hits]),
                            )
                        )
                    if c == "Rest":
                        control = g.hits(verts + [0, -22.0, 0], faces)
                        r["controls"].append({"side": l.tag, "kind": kind, "n": len(control)})
    data = {
        "source": b.g.sha,
        "boot": sha(case / "boots.glb"),
        "final": final,
        "samples": dict(samples),
        "tests": records,
        "rate": rate,
        "seconds": round(time.perf_counter() - start, 2),
    }
    save(dest, data)
    print(
        "GREAVE_HITS",
        b.name,
        data["seconds"],
        {k: len(v["fail"]) for k, v in records.items()},
        flush=True,
    )


if __name__ == "__main__":
    src, case, dest, final, rate, step, *clips = sys.argv[sys.argv.index("--") + 1 :]
    modes = (clips.pop(),) if clips and clips[-1] in ("boot", "bare") else ("bare", "boot")
    run(Path(src), Path(case), Path(dest), bool(int(final)), int(rate), int(step), clips, modes)
