from prepare import *
from collections import defaultdict
from itertools import combinations

ds = json.loads((root / "sets.json").read_text())
meas = defaultdict(list)
for folder, i in [("measure", n) for n in range(48)] + [
    ("corridor", n) for n in range(24)
]:
    a = json.loads((root / folder / (str(i) + ".json")).read_text())
    key = a["key"]
    v = a.pop("view")
    ids = []
    for j in range(v["totalElements"]):
        q = v["element_" + str(j)]
        idx = int(q["@Points.$Seed"]) - 1
        assert (
            np.max(
                abs(
                    np.array(q["@Points.$Transform"]["translation"])
                    - np.array(ds[key]["points"][idx]) * 100
                )
            )
            < 1e-4
        )
        ids.append(idx)
    assert len(set(ids)) == len(ids)
    meas[key, a["method"]].append((sorted(ids), a))
results = {}


def report(key, method, ids):
    r = ds[key]
    mode = key[:-2]
    base = anchors(mode)
    mids = np.array([r["points"][i] for i in ids])

    def qa(x, y):
        return [
            bool(p.in_clearing(x, y)),
            bool(abs(y - p.path_y(x)) < 1.6),
            bool(corridor(x, y) < 1.6),
            bool(-2.5 < x < 4 and 8 < y < 16),
            bool(y > p.shore_y(x) - 0.5),
        ]

    tests = np.sum(
        [qa(x, y) for x, y in base + list(map(tuple, mids[:, :2]))], axis=0
    ).tolist()
    dist = [(abs(x - a), abs(y - b)) for (x, y, z) in mids for a, b in base]
    pairs = [(abs(x - a), abs(y - b)) for (x, y, z), (a, b, c) in combinations(mids, 2)]
    nearest = min(math.hypot(*v) for v in dist + pairs)
    bad = sum(math.hypot(*v) < 4.5 - 1e-6 for v in dist + pairs)
    sq = int(sum(max(v) <= 4.5 for v in pairs))
    out = {
        "n": len(ids),
        "pick": ids,
        "min": nearest,
        "bad": bad,
        "sq": sq,
        "tests": tests,
    }
    if method in ("native", "ex"):
        runs = meas[key, method]
        assert len(runs) == 4 and all(s == ids for s, a in runs)
        out["equal"] = len(set(ids) ^ set(r["square"]))
        for m in ["setup", "exec", "read", "wait"]:
            out[m] = [round(1000 * a[m], 3) for _, a in runs]
    else:
        out["exec"] = r[method + "_ms"]
    assert bad == 0 and (mode == "plan" or tests == [0] * 5)
    if method == "ex":
        assert out["equal"] == 0 and sq == 0
    print(
        key,
        method,
        len(ids),
        round(nearest, 3),
        bad,
        sq,
        tests,
        round(statistics.median(out["exec"]), 2),
        out.get("equal", "-"),
    )
    return out


for key, r in ds.items():
    results[key] = {
        m: report(key, m, r[m] if m in r else meas[key, m][0][0])
        for m in ("circle", "square", "native", "ex")
    }
(root / "result.json").write_text(json.dumps(results))
for m in ("circle", "square", "ex", "native"):
    for mode in ("plan", "clear", "grove"):
        print(
            m,
            mode,
            [
                round(
                    statistics.median(
                        [
                            v
                            for k, r in results.items()
                            if k.startswith(mode)
                            for v in r[m][col]
                        ]
                    ),
                    3,
                )
                for col in (
                    ["exec", "setup", "wait", "read"]
                    if m in ("ex", "native")
                    else ["exec"]
                )
            ],
        )
