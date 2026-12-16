from prepare import *

t = plan["trees"]
xy = np.array([[a["x"], a["y"]] for a in t])
radii = np.array([a["d"] * 0.5 for a in t])


def margin(points):
    d = (
        np.minimum.reduce(
            [p.seg_dist(xy[:, 0], xy[:, 1], a, b) for a, b in zip(points, points[1:])]
        )
        - radii
    )
    return float(d.min()), int(np.argmin(d))


print("old", margin(p.APPROACH))
valid = []
for i in range(-20, 21):
    for j in range(-20, 21):
        a, b, c, d = p.APPROACH
        pts = [a, (round(b[0] + i * 0.1, 1), b[1]), (round(c[0] + j * 0.1, 1), c[1]), d]
        m, idx = margin(pts)
        if m >= 0.8:
            valid.append((max(abs(i), abs(j)), i * i + j * j, -m, pts))
_, _, m, pts = min(valid)
print(pts, -m)
out = []
for a, b in zip(pts, pts[1:]):
    out.extend(
        np.linspace(a, b, math.ceil(math.dist(a, b) / 0.35), endpoint=False).tolist()
    )
out.append(pts[-1])
track = [[x, y, float(height([[x, y]])[0]) + 0.95] for x, y in out]
(root / "approach.json").write_text(
    json.dumps(
        dict(
            old=plan["approach"],
            proposed=pts,
            old_margin=margin(p.APPROACH)[0],
            new_margin=-m,
            track=track,
        ),
        indent=2,
    )
)
