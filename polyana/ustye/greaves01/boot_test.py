"""Check both posed shoes against the entire body, each other and themselves."""

import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from base import Body, positions, save
from equipment.glb import Glb
from equipment.rig import groups
from equipment.screen import tree


class Shoe:
    def __init__(self, file, b):
        self.v, self.f, self.ids, self.weights, self.ibm = Glb(file).skin()
        assert np.allclose(self.ibm, b.ibm)
        self.f = self.f.astype(np.int32)
        self.maps = groups(self.ids, self.weights)

    skin = Body.skin


def candidates(v, faces, lo, hi):
    select = faces
    for j in (2, 1, 0):
        a = v[select, j]
        select = select[(a.min(1) <= hi[j]) & (a.max(1) >= lo[j])]
        if not len(select):
            return None
    ids, fs = np.unique(select.ravel(), return_inverse=True)
    return tree(v[ids], fs.reshape(-1, 3))


def run(root, src, step, rate, only=(), dest=None):
    t = time.perf_counter()
    b = Body(src)
    boot = Shoe(root / "boots.glb", b)
    k = len(boot.v) // 2
    stat = {}
    checks = 0
    for c, frame, pose in positions(b, rate):
        if only and c not in only:
            continue
        if step != 1 and frame % step and frame not in (15, 20, 22, 25, 33, 38):
            continue
        checks += 1
        world = b.skin(pose)
        boots = boot.skin(pose)
        ob = tree(boots, boot.f)
        rest = candidates(world, b.f, boots.min(0) - 0.1, boots.max(0) + 0.1)
        hits = rest.overlap(ob)
        pairs = np.array(ob.overlap(ob), dtype=np.int32).reshape(-1, 2)
        if len(pairs):
            pairs = pairs[pairs[:, 0] < pairs[:, 1]]
            a = boot.f[pairs[:, 0]]
            u = boot.f[pairs[:, 1]]
            pairs = pairs[~(a[:, :, None] == u[:, None, :]).any((1, 2))]

        def record(kind, indices, c=c, frame=frame):
            if not len(indices):
                return
            v = boot.v[boot.f[np.asarray(indices)]].reshape(-1, 3)
            row = stat.setdefault(kind, [])
            row.append(
                {
                    "clip": c,
                    "frame": frame,
                    "count": len(indices),
                    "lo": v.min(0).round().astype(int).tolist(),
                    "hi": v.max(0).round().astype(int).tolist(),
                    "rings": [
                        int(x) for x in np.unique((np.asarray(indices) % (len(boot.f) // 2)) // 96)
                    ],
                }
            )

        if hits:
            record("body", [p[1] for p in hits])
        if len(pairs):
            cross = (boot.f[pairs[:, 0], 0] < k) != (boot.f[pairs[:, 1], 0] < k)
            record("self", pairs[~cross].ravel())
            record("pair", pairs[cross].ravel())
    save(
        dest or root / "boot_hits.json",
        {"cases": checks, "fail": stat, "seconds": time.perf_counter() - t},
    )
    print(
        b.name,
        checks,
        {k: (len(a), max(a, key=lambda r: r["count"])) for k, a in stat.items()},
        round(time.perf_counter() - t, 2),
        flush=True,
    )


if __name__ == "__main__":
    d, inputs, stride, rate, *more = sys.argv[sys.argv.index("--") + 1 :]
    run(Path(d), Path(inputs), float(stride), int(rate), more[1:], Path(more[0]) if more else None)
