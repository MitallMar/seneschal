"""Measured surfaces on the actual GLB. Run inside Blender with auto-execution disabled."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from itertools import combinations

import numpy as np
from base import Body, points, save, side
from equipment.rig import params
from equipment.screen import tree
from reading import Actor


def pairings(items, full):
    if full:
        return list(combinations(items, 2))
    pairs = [
        ("E16", "Body"),
        ("EQ16", "E37"),
        ("E11", "E31"),
        ("E11", "E21"),
        ("E31", "E21"),
        ("E16", "EQ18_yoke"),
        ("E21", "EQ18"),
        ("EQ18", "EQ16"),
        ("EQ18", "EQ14.R"),
        ("EQ18", "EQ14.L"),
        ("E37", "EQ17"),
        ("E39", "EQ17"),
        ("E39", "Body"),
        ("E16", "E21"),
    ]
    for tag in [".L", ".R"]:
        pairs.extend(
            [
                ("E18" + tag, "EQ13" + tag),
                ("E18" + tag, "E37" + tag),
                ("EQ16", "EQ14" + tag),
                ("E39" + tag, "E37" + tag),
                ("E39" + tag, "E39"),
                ("E18" + tag, "EQ14.R"),
                ("E18" + tag, "EQ14.L"),
                ("E18" + tag, "E39"),
                ("E18" + tag, "E11"),
                ("E18" + tag, "E31"),
                ("E18" + tag, "EQ34"),
                ("E39" + tag, "E31"),
                ("E39" + tag, "E21"),
                ("EQ13" + tag, "EQ14" + tag),
            ]
        )
    return pairs


def check(path, body, tests, full=False, selection=None):
    a = Actor(path)
    items = a.items
    pairs = selection or pairings(items, full)
    need = set(k for p in pairs for k in p)
    summary = {}
    sample = {}
    stamped = []
    for clip, ts in tests.items():
        sample[clip] = 0
        for frame, skin in a.frames(clip, 2, ts):
            sample[clip] += 1
            verts = {k: items[k].pose(skin) for k in need}
            lo = {k: v.min(0) for k, v in verts.items()}
            hi = {k: v.max(0) for k, v in verts.items()}
            cache = {}

            def bvh(k):
                if k not in cache:
                    cache[k] = tree(verts[k], items[k].f)
                return cache[k]

            for k, l in pairs:
                if np.any(hi[k] < lo[l]) or np.any(hi[l] < lo[k]):
                    continue
                hit = bvh(k).overlap(bvh(l))
                if not hit:
                    continue
                q = summary.setdefault(k + "/" + l, {}).setdefault(clip, [])
                q.append([float(frame), len(hit)])
                if l.startswith("E18") and k.startswith("EQ13"):
                    k, l = l, k
                    hit = [(y, x) for x, y in hit]
                if k.startswith("E18") and l.startswith("EQ13") and k[-1] == l[-1]:
                    tag = k[-2:]
                    frame_inv = np.linalg.inv(body.frame(tag, skin))
                    ids = items[k].f[np.array(hit)[:, 0]].ravel()
                    xyz = points(frame_inv, verts[k][ids])
                    ang, _, z = params(xyz)
                    stamped.append(
                        {
                            "side": tag,
                            "clip": clip,
                            "frame": float(frame),
                            "hits": len(hit),
                            "z": [round(float(z.min()), 2), round(float(z.max()), 2)],
                            "arc": [round(float(ang.min()), 2), round(float(ang.max()), 2)],
                            "center": xyz.mean(0).round(2).tolist(),
                        }
                    )
    return {
        "sha256": a.g.sha,
        "coverage": sample,
        "pairs": pairs,
        "overlap": summary,
        "cuff": stamped,
    }


def main():
    directory, rig, dest, mode = sys.argv[sys.argv.index("--") + 1 :]
    body = Body(Path(rig))
    if mode == "small":
        cases = {
            "Rest": [0],
            "Bend": [60],
            "Watch": [0, 44, 80, 118],
            "Climb": [0, 6, 12, 16, 17, 18, 21, 26, 38],
            "Block": [0, 18, 31, 42],
            "Walk": [0, 18, 40, 58, 81],
            "Turn": [36, 108],
        }
    else:
        cases = {k: None for k in ("Rest", "Watch", "Walk", "Climb", "Block", "Bend", "Turn")}
    model = Actor(Path(directory) / "detail.glb")
    if "ClimbGear" in model.g.clips:
        cases["ClimbGear"] = cases["Climb"]
    if "Grasp" in model.g.clips:
        cases["Grasp"] = [0, 24, 36, 60] if mode == "small" else None
    select = None
    if mode == "hands":
        select = [("E18" + side(s), "EQ13" + side(s)) for s in (-1, 1)]
        cases = {"Climb": list(np.arange(13, 21, 0.5)), "Bend": [55, 60, 65]}
    results = {}
    for tag in ["detail", "lod"]:
        results[tag] = check(
            Path(directory) / (tag + ".glb"), body, cases, mode in ("full", "small"), select
        )
    save(Path(dest), results)
    print("CROSS_OK", mode)


if __name__ == "__main__":
    main()
