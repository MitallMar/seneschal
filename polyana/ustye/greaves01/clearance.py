"""Rest gaps at belt centres and the front. Triangle ray casts include the actual shoe."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from base import *
from equipment.glb import Glb
from equipment.rig import parts
from equipment.screen import tree
from mathutils import Vector


def audit(src, suit):
    b = Body(src)
    v, f, *_ = Glb(suit / "boots.glb").skin()
    results = {}
    for i, leg in enumerate(legs(b)):
        body = tree(leg.local(b.v), leg.faces)
        shoe = tree(leg.local(v), np.array_split(f, 2)[i])
        for k in ("bare", "boot"):
            r = read(suit / k / "recipe.json")
            for suffix in ("", "_lod"):
                meshes = {
                    name: tree(x, t) for name, x, t in parts(suit / k / ("raw" + suffix + ".glb"))
                }
                stats = {}
                for j, u in enumerate(r["design"]["armour"]["straps"]):
                    z = leg.L * u
                    c = [
                        np.interp(z, r["profile"]["stations"], row)
                        for row in np.array(r["profile"]["centers"]).T
                    ]
                    gaps = []
                    for a in range(110, 251, 2):
                        ray = Vector((*directions(a), 0))
                        o = Vector((*c, z))
                        inner = meshes["Wrap_strap" + str(j)].ray_cast(o, ray, 200.0)[3]
                        skin = body.ray_cast(o, ray, 200.0)[3]
                        if inner is None or skin is None:
                            continue
                        if k == "boot":
                            boot = shoe.ray_cast(o, ray, 200.0)[3]
                            if boot is not None:
                                skin = max(skin, boot)
                        gaps.append(inner - skin)
                    require(len(gaps) > 62 and min(gaps) > 0, "missed strap or skin")
                    stats[str(j)] = {
                        "samples": len(gaps),
                        "minimum": min(gaps),
                        "median": float(np.median(gaps)),
                        "maximum": max(gaps),
                    }
                results[k + suffix + leg.tag] = stats
    return results


if __name__ == "__main__":
    work, case, dest = map(Path, sys.argv[sys.argv.index("--") + 1 :])
    results = {p.name: audit(work / "input" / p.name, p) for p in case.glob("*/")}
    save(dest, results)
    print("GAPS_OK", len(results))
