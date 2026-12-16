from prepare import *

ds = json.loads((root / "sets.json").read_text())
res = json.loads((root / "result.json").read_text())


def line(points):
    out = []
    for a, b in zip(points, points[1:]):
        out.extend(
            np.linspace(
                a, b, math.ceil(math.dist(a, b) / 0.35), endpoint=False
            ).tolist()
        )
    out.append(points[-1])
    return [[x, y, float(height([[x, y]])[0]) + 0.95] for x, y in out]


tracks = {
    "entry": line(p.APPROACH),
    "path": line([(x, float(p.path_y(x))) for x in np.linspace(-39, 39, 321)]),
    "water": line([(0, 7), (0, 14.2)]),
}


def forest(k, m):
    r = []
    for (x, y), t in zip(anchors(k[:-2]), plan["trees"]):
        r.append([x, y, float(height([[x, y]])[0]), t["d"], "pine_giant"])
    for t in plan["trees"]:
        if t["kind"] == "snag":
            r.append([t["x"], t["y"], t["z"], t["d"], "snag"])
    for i in res[k][m]["pick"]:
        x, y, h = ds[k]["points"][i]
        rng = np.random.default_rng(i + 1982)
        typ = str(
            rng.choice(
                ["alder", "willow", "birch"]
                if y > p.shore_y(x) - 9
                else ["pine_mid", "pine_mid", "pine_young", "spruce"]
            )
        )
        r.append([x, y, h, round(float(rng.uniform(0.25, 0.7)), 2), typ])
    return r


layers = {
    "original": [[t[k] for k in ("x", "y", "z", "d", "kind")] for t in plan["trees"]]
}
for k in ds:
    for m in res[k]:
        layers[k + "-" + m] = forest(k, m)
for k, trees in layers.items():
    pairs = [
        math.hypot(x - u, y - v) - (d + e) / 2
        for i, (x, y, _, d, _) in enumerate(trees)
        for u, v, _, e, _ in trees[i + 1 :]
    ]
    assert min(pairs) > 0
    if "11" in k or k == "original":
        print(k, len(trees), round(min(pairs), 2))
(root / "scene.json").write_text(json.dumps(dict(layers=layers, tracks=tracks)))
