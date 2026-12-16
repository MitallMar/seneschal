import numpy as np, json, sys
from pathlib import Path

root = Path(__file__).resolve().parent
v, f = json.loads((root / "mesh.json").read_text())
tri = np.array(v)[np.array(f)]
low, high = tri.min(1), tri.max(1)


def hit(p, q):
    mask = ((low <= np.maximum(p, q)) & (high >= np.minimum(p, q))).all(1)
    if not mask.any():
        return False
    a, b, c = tri[mask].transpose(1, 0, 2)
    e = b - a
    h = c - a
    d = q - p
    r = p - a
    m = np.cross(d, h)
    s = np.cross(r, e)
    dot = lambda x, y: (x * y).sum(1)
    det = dot(e, m)
    u = dot(r, m) / (det + 1e-18)
    z = dot(s, d) / (det + 1e-18)
    t = dot(s, h) / (det + 1e-18)
    return (
        (abs(det) > 1e-10) & (u >= 0) & (z >= 0) & (z + u <= 1) & (t >= 0) & (t <= 1)
    ).any()


for tag in sys.argv[1:]:
    rows = list(map(json.loads, (root / tag / "path.jsonl").read_text().splitlines()))
    bytime = {round(r["t"], 6): r for r in rows}
    print(
        tag,
        len(rows),
        len(bytime),
        [round(x, 4) for x in list(bytime)[-50:][:7]],
        list(bytime)[-3:],
    )
    for col in (1, 2):
        last = {}
        hits = set()
        ids = set()
        jump = []
        switch = 0
        slots = {}
        in_view = []
        for t, r in bytime.items():
            assert r["hidden"] and r["n"][0] == r["n"][1]
            assert all(abs(s[3]) < 1 for s in r["sparks"])
            current = {s[0]: np.array(s[col]) for s in r["sparks"]}
            names = r.get("slots", list(range(len(current))))
            names = dict(zip(current, names))
            switch += sum(names[k] != slots[k] for k in names.keys() & slots.keys())
            slots = names
            for k, q in current.items():
                ids.add(k)
                if k in last:
                    p = last[k]
                    if max(p[2], q[2]) >= -0.1 and min(p[2], q[2]) <= 21 and hit(p, q):
                        hits.add(k)
                    jump.append(np.linalg.norm(q - p))
                    if min(p[2], q[2]) < 20 and max(p[2], q[2]) > -16:
                        in_view.append(jump[-1])

            last = current
        print(
            col,
            len(ids),
            len(hits),
            np.percentile(jump, [50, 95, 100]).round(2),
            switch,
            "near bowl",
            np.percentile(in_view, [95, 100]).round(2),
        )
