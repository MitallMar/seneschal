"""Check the line on triangle sections of the actual Sculta and Blender output."""

from pathlib import Path

import numpy as np
from base import read, require, save
from equipment.rig import joined, parts
from form import bow
from sections import cut


def measure(mesh, L, assembly):
    if assembly:
        v, f, _ = joined(mesh)
        span = (0.25, 0.78)
        tri = v[f]
    else:
        tri = next(v[f] for name, v, f in parts(mesh) if name == "Steel_shield")
        span = (0.225, 0.83)
    z = np.linspace(*span, 90) * L
    tri = tri[tri[:, :, 1].min(1) < 0]
    contours = [cut(tri, k) for k in z]
    edge = np.stack([m[m[:, 1].argmin()] for m in contours])
    return bow(z, edge)


def check(folder, ref=None):
    results = {}
    for d in sorted(folder.glob("*/")):
        for kit in ("bare", "boot"):
            p = d / kit
            recipe = read(p / "recipe.json")
            length = recipe["profile"]["length"]
            limit = recipe["design"]["form"]
            for s in ("", "_lod"):
                raw = measure(p / ("raw" + s + ".glb"), length, False)
                output = measure(p / "coat" / ("steel" + s + ".glb"), length, True)
                key = d.name + "_" + kit + s
                record = {"shield": raw, "final": output}
                for data in (raw, output):
                    require(
                        data["max_mm"] < limit["tolerance_mm"]
                        and abs(data["lean_deg"]) <= limit["max_lean_deg"] + 0.1,
                        f"straight line failed: {key} {data}",
                    )
                if ref:
                    record["before"] = measure(
                        ref / d.name / kit / ("raw" + s + ".glb"), length, False
                    )
                results[key] = record
    return results


if __name__ == "__main__":
    import sys

    root, out, *ref = map(Path, sys.argv[1:])
    stats = check(root, *ref)
    save(out, stats)
    print(
        len(stats),
        {k: max(r[k]["max_mm"] for r in stats.values()) for k in next(iter(stats.values()))},
    )
