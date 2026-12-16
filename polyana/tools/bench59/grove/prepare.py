from pathlib import Path
import numpy as np, json, time, copy, math, statistics
from scipy.interpolate import RegularGridInterpolator
import great_forest_plan as p

root = Path(__file__).resolve().parent
terrain = Path("C:/Polyana/Export/Terrain")
plan = json.loads((terrain / "great_forest_plan.json").read_text())
raw = p._poisson
saved = []


def intercept(rng, n, box, dist, existing, reject):
    if n == 6000:
        saved.append((copy.deepcopy(rng), n, box, dist, existing, reject))
    return raw(rng, n, box, dist, existing, reject)


p._poisson = intercept
trees = p.make_trees()
p._poisson = raw
assert len(trees) == len(plan["trees"]) and all(
    all(t[k] == t2[k] for k in ("kind", "x", "y", "d"))
    for t, t2 in zip(trees, plan["trees"])
)
rng, n, box, dist, giants, reject = saved[0]
assert len(giants) == 38 and dist((0, 0)) == 4.5
xs, ys = p.grid()
with (terrain / "SM_GreatForest_Ground.obj").open() as f:
    for _ in range(4):
        next(f)
    xyz = (
        np.loadtxt(f, usecols=(1, 2, 3), max_rows=len(xs) * len(ys)).reshape(
            len(ys), len(xs), 3
        )
        / 100
    )
assert (
    np.max(abs(xyz[:, :, 0] - xs[None, :])) < 1e-4
    and np.max(abs(xyz[:, :, 1] + ys[:, None])) < 1e-4
)
z = xyz[:, :, 2]
err = max(
    abs(z[np.abs(ys - t["y"]).argmin(), np.abs(xs - t["x"]).argmin()] - t["z"])
    for t in plan["trees"]
)
print("vertex error", err)
assert err < 0.0001
height = RegularGridInterpolator((xs, ys), z.T)


def corridor(x, y):
    return min(
        float(p.seg_dist(x, y, a, b)) for a, b in zip(p.APPROACH, p.APPROACH[1:])
    )


def prune(pts, square=False):
    selected = []
    for i, (x, y) in enumerate(pts):
        if square:
            good = all(
                abs(x - pts[j][0]) > 4.5 or abs(y - pts[j][1]) > 4.5 for j in selected
            )
        else:
            good = all(
                (x - pts[j][0]) ** 2 + (y - pts[j][1]) ** 2 >= 20.25 for j in selected
            )
        if good:
            selected.append(i)
    return selected


def anchors(mode):
    if mode == "plan":
        return giants
    return [
        (-13.0, -10.8)
        if q == (-12.0, -10.8)
        else (15.0, 4.5)
        if q == (14.0, 4.5)
        else q
        for q in giants
    ]


def run():
    data = {}
    for seed in [11, 12, 13]:
        gen = copy.deepcopy(rng) if seed == 11 else np.random.default_rng(seed)
        xy = gen.uniform((box[0], box[2]), (box[1], box[3]), (n, 2))
        keep = [
            (x, y)
            for x, y in xy.tolist()
            if not reject((x, y))
            and all((x - u) ** 2 + (y - v) ** 2 >= 20.25 for u, v in giants)
        ]
        if seed == 11:
            oracle = raw(copy.deepcopy(rng), n, box, dist, giants, reject)
            assert [keep[i] for i in prune(keep)] == oracle
        for mode in ("plan", "clear", "grove"):
            label = mode + str(seed)
            pts = keep
            if mode != "plan":
                r = np.random.default_rng(501)
                centres = r.uniform([-39, -39], [39, 13], (22, 2))
                pts = [
                    (x, y)
                    for x, y in xy.tolist()
                    if not reject((x, y))
                    and all(
                        (x - u) ** 2 + (y - v) ** 2 >= 20.25 for u, v in anchors(mode)
                    )
                    and corridor(x, y) >= 1.6
                    and not (-2.5 < x < 4 and 8 < y < 16)
                    and (
                        mode == "clear"
                        or min((x - a) ** 2 + (y - b) ** 2 for a, b in centres) < 6.8**2
                    )
                ]
            points = np.column_stack([pts, height(pts)]).tolist()
            entry = {"points": points}
            if mode == "grove":
                entry["centres"] = centres.tolist()
            for kind in ("circle", "square"):
                times = []
                for _ in range(11):
                    t = time.perf_counter()
                    pick = prune(pts, kind == "square")
                    times.append(1000 * (time.perf_counter() - t))
                entry[kind] = pick
                entry[kind + "_ms"] = times[1:]
            data[label] = entry
            print(label, len(pts), len(entry["circle"]), len(entry["square"]))
    target = root / "sets.json"
    if target.exists():
        for k, r in json.loads(target.read_text()).items():
            assert all(data[k][f] == r[f] for f in ("points", "circle", "square"))
            data[k] = r
    target.write_text(json.dumps(data))


if __name__ == "__main__":
    run()
