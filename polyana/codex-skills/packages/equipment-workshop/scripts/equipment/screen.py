"""Full-body, per-clip contact test, arm-relative and posed surface in Blender mm.
Can compare raw part sets and finished GLBs and repeat half a frame later.
"""

import collections
import time

import numpy as np
from mathutils.bvhtree import BVHTree as Tree

from .common import require, save
from .glb import Glb
from .rig import TAGS, Body, joined, params


def tree(v, f):
    return Tree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True)


def intersections(fixed_tree, fixed_bounds, other_vertices, other_faces, relative):
    """Test two rigid pieces in the first one's local frame, millimetres.

    relative maps the other object's vertices into this frame. This tests
    crossing surfaces, not containment. The caller supplies both poses.
    """
    vertices = other_vertices @ relative[:3, :3].T + relative[:3, 3]
    lo, hi = fixed_bounds
    if np.any(vertices.min(0) > hi) or np.any(vertices.max(0) < lo):
        return []
    return fixed_tree.overlap(tree(vertices, other_faces))


class Rigid:
    """Prepared rigid surface for repeated checks against independently posed neighbours."""

    def __init__(self, path):
        g = Glb(path)
        require(
            not g.clips
            and not g.j.get("skins")
            and not any(
                p.get("targets") for m in g.j["meshes"] for p in m["primitives"]
            ),
            "rigid pair requires baked, static meshes",
        )
        self.sha = g.sha
        self.vertices, self.faces, self.names = joined(path)
        self.bounds = (self.vertices.min(0) - 0.1, self.vertices.max(0) + 0.1)
        self.bvh = tree(self.vertices, self.faces)

    def contact(self, other, first_world, second_world):
        for frame in (first_world, second_world):
            require(
                frame.shape == (4, 4)
                and np.isfinite(frame).all()
                and np.allclose(frame[3], [0, 0, 0, 1])
                and np.allclose(frame[:3, :3].T @ frame[:3, :3], np.eye(3), atol=0.001),
                "need rigid placements in mm",
            )
        relative = np.linalg.inv(first_world) @ second_world
        hits = intersections(
            self.bvh, self.bounds, other.vertices, other.faces, relative
        )
        if not hits:
            return None
        a, b = hits[0]
        return {
            "parts": [str(self.names[a]), str(other.names[b])],
            "triangles": [int(a), int(b)],
            "pairs": len(hits),
        }


def inspect(
    src, items, dest, rate=1, step=1, finished=False, clips=(), *, exports=None
):
    t = time.perf_counter()
    b = Body(src)
    results = {}
    gear = []

    def include(name, path):
        if name in results:
            raise ValueError("duplicate contact assignment: " + name)
        v, f, tags = joined(path)
        gear.append((name, v, f, tags, tree(v, f)))
        results[name] = {
            "cases": 0,
            "byclip": {},
            "fail": [],
            "control": [],
            "pair": {"cases": 0, "fail": [], "control": 0},
        }

    for name, path in (exports or {}).items():
        include(name, path)
    for d in items:
        for lod in ("", "_lod"):
            name = d.name + lod
            path = (
                d / "coat" / ("steel" + lod + ".glb")
                if finished
                else d / ("raw" + lod + ".glb")
            )
            include(name, path)
    mn = np.min([g[1].min(0) for g in gear], 0) - 0.1
    mx = np.max([g[1].max(0) for g in gear], 0) + 0.1
    for clip, frame, m in b.poses(rate, only=clips, skip=step):
        relative = np.linalg.inv(b.frame(".R", m)) @ b.frame(".L", m)
        for key, vertices, faces, names, group in gear:
            pair = results[key]["pair"]
            pair["cases"] += 1
            if pair["cases"] == 1:
                # Deliberately move a second copy into the first.
                overlap = np.eye(4)
                overlap[:3, 3] = [0.5, 1, 0.5]
                pair["control"] = len(
                    intersections(group, (mn, mx), vertices, faces, overlap)
                )
            crossings = intersections(group, (mn, mx), vertices, faces, relative)
            if crossings:
                a, b_idx = crossings[0]
                pair["fail"].append(
                    {
                        "clip": clip,
                        "frame": frame,
                        "R": str(names[a]),
                        "L": str(names[b_idx]),
                        "count": len(crossings),
                    }
                )
        world = b.skin(m)
        for tag in TAGS:
            p = b.local(tag, world, m)
            # Exact triangle AABB rejection. Include even triangles whose three
            # corners lie outside the box on different sides.
            cand = np.ones(len(b.f), dtype=bool)
            for j in (2, 1, 0):
                k = np.flatnonzero(cand)
                a = p[b.f[k], j]
                cand[k] = (a.min(1) <= mx[j]) & (a.max(1) >= mn[j])
            selected = b.f[cand]
            ix, fi = np.unique(selected.ravel(), return_inverse=True)
            fi = fi.reshape(-1, 3)
            assert len(fi) > 30
            body = tree(p[ix], fi)
            negative = (
                tree(p[ix] + [0, -13.0, 0], fi)
                if clip == "Bend" and frame == 0
                else None
            )
            for key, points, faces, names, group in gear:
                hits = body.overlap(group)
                entry = results[key]
                entry["cases"] += 1
                entry["byclip"][clip] = entry["byclip"].get(clip, 0) + 1
                if negative:
                    entry["control"].append(len(negative.overlap(group)))
                if hits:
                    fs = np.array(hits)
                    hit = points[faces[fs[:, 1]]].reshape(-1, 3)
                    a, _r, z = params(hit)
                    a += (a < 0) * 360 if np.ptp(a) > 180 else 0
                    contacts = collections.Counter(map(str, names[fs[:, 1]]))
                    entry["fail"].append(
                        {
                            "clip": clip,
                            "frame": frame,
                            "tag": tag,
                            "n": len(hits),
                            "parts": dict(contacts),
                            "arc": np.round([a.min(), a.max()], 1).tolist(),
                            "axial": np.round([z.min(), z.max()], 1).tolist(),
                            "body": b.v[selected[fs[0, 0]]]
                            .mean(0)
                            .round()
                            .astype(int)
                            .tolist(),
                        }
                    )
    for k, item in results.items():
        failures = item["fail"]
        print(
            "BR_SCREEN",
            k,
            item["cases"],
            "hits",
            len(failures),
            dict(collections.Counter(v["clip"] for v in failures)),
            "max",
            max(failures, key=lambda v: v["n"], default="-"),
            "control",
            item["control"],
            flush=True,
        )
        if item["control"]:
            assert len(item["control"]) == 2 and min(item["control"]) > 0
    seconds = round(time.perf_counter() - t, 3)
    print("BR_SECONDS", seconds, flush=True)
    save(
        dest,
        {
            "source": b.g.sha,
            "rate": rate,
            "skip": step,
            "seconds": seconds,
            "results": results,
        },
    )
