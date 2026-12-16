"""Audit actual render buffers, active weights and CPU reconstruction. Run from 01UE."""

import numpy as np, json, sys
from pathlib import Path
from scipy.spatial import cKDTree

run = sys.argv[1]
lab = Path("../../Anna_C1/UE59_ChinLab/Saved/ChinQA")
cache = Path("../../Anna_C1/cache")


def arrays(tag):
    data = (lab / f"{run}_{tag}.bin").read_bytes()
    n = int.from_bytes(data[:4], "little")
    a = np.frombuffer(data, "<f4", 12 * n, 4).reshape(4, n, 3).astype(float) * 10
    t = np.frombuffer(data, "<u4", offset=4 + 48 * n).reshape(-1, 3)
    return *a, t


def norm(x):
    return np.linalg.norm(x, axis=-1)


def metrics(tag):
    v, d, a, b, t = arrays(tag)
    roi = t[(norm(d)[t] > 0).any(1)]

    def stats(x):
        p, q, r = x[roi].transpose(1, 0, 2)
        return np.cross(q - p, r - p), norm(np.stack([q - p, r - p, r - q]))

    x, e = stats(a)
    y, f = stats(b)
    ok = (norm(x) > 1e-6) & (e.min(0) > 1e-5)
    angle = np.degrees(np.arccos(np.clip((x * y).sum(1)[ok] / norm(x)[ok] / norm(y)[ok], -1, 1)))
    ratio = norm(y)[ok] / norm(x)[ok]
    edge = f[:, ok] / e[:, ok]
    rec = dict(
        tag=tag,
        n=len(roi),
        excluded=int((~ok).sum()),
        area_min=ratio.min(),
        area_max=ratio.max(),
        edge_min=edge.min(),
        edge_max=edge.max(),
        degrees=angle.max(),
        flips=int((angle >= 90).sum()),
        mm=norm(a - b).max(),
    )
    if tag.startswith("lod"):
        i = int(tag[3:])
        w = np.array(json.loads((cache / f"honey/verts{i}.json").read_text())) * 10
        ds = np.zeros_like(w)
        for key, val in json.loads(Path(f"chin{i}.json").read_text()).items():
            ds[int(key)] = np.array(val) * 10
        dist, ids = cKDTree(w).query(v)
        rec.update(
            vertices=int((norm(d) > 0).sum()),
            match=dist.max(),
            max_error=norm(d - ds[ids]).max(),
            bottom=float(
                (
                    b[(v[:, 1] > 110) & (v[:, 2] > 1430) & (abs(v[:, 0]) < 35), 2].min()
                    - a[(v[:, 1] > 110) & (v[:, 2] > 1430) & (abs(v[:, 0]) < 35), 2].min()
                )
            ),
        )
        print(rec)
    return rec


rows = [metrics("lod" + str(i)) for i in range(8)]
rows.extend(
    metrics(tag)
    for tag in ["smile"]
    + [f"speech{i:03}" for i in range(406)]
    + [f"jaw{i:02}" for i in range(0, 61, 3)]
)
Path(f"lab/{run}/geometry.json").write_text(json.dumps(rows, indent=2))
for group in ("speech", "jaw", "smile"):
    seq = [x for x in rows if x["tag"].startswith(group)]
    for k in ("area_min", "area_max", "edge_min", "edge_max", "degrees", "flips", "excluded", "mm"):
        print(group, k, (min if "min" in k else max)((x[k], x["tag"]) for x in seq))
    if group == "speech":
        a = np.array([q[3] - q[2] for q in (arrays(x["tag"]) for x in seq)])
        step = norm(np.diff(a, axis=0)).max(1)
        print(
            "speech delta change mm",
            step.max(),
            np.argmax(step) + 1,
            "p95",
            np.percentile(step, 95),
        )
v, d, a, b, t = arrays("lod0")
p = np.load(cache / "pose.npz")
x = np.load(cache / "f6/key.npz")["F"]
src = np.load("source.npz")
dist, ids = cKDTree(v).query(src["v"])
assert dist.max() < 0.001
y = x + ((d[ids] * [1, -1, 1]) @ p["R"].T) * p["scale"]
roi = (x[:, 1] < -75) & (x[:, 2] > 118) & (x[:, 2] < 152)
print(
    "back to Blender mm",
    y[roi, 2].min() - x[roi, 2].min(),
    y[roi, 1].min() - x[roi, 1].min(),
    abs(x - y).max(0),
    abs(d[ids] - src["delta"]).max(),
    np.sum(norm(d[ids]) > 0),
)
