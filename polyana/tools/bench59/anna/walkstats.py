import json, math
from pathlib import Path
import numpy as np

w = Path(__file__).resolve().parent


def read(name):
    return json.loads((w / name / "rows.json").read_text())


def stance(rows, offset=0):
    v = []
    for s in "lr":

        def touching(p):
            return (
                p["joints"]["ball_" + s][2] < 501.6
                and p["joints"]["foot_" + s][2] < 511.5
            )

        for p, q in zip(rows, rows[1:]):
            if touching(p) and touching(q):
                v.append(
                    (q["joints"]["ball_" + s][1] - p["joints"]["ball_" + s][1])
                    / (q["t"] - p["t"])
                    + offset
                )
    return [len(v), *np.round(np.percentile(np.abs(v), [50, 90, 100]), 3).tolist()]


old = read("test/normal")[175:310]
print("old in place and projected at 120", stance(old), stance(old, 120))
a = read("stride/final")
assert len(a) == 357 and all(
    abs(q["t"] - p["t"] - 1 / 30) < 0.0001 for p, q in zip(a, a[1:])
)
assert all(
    abs(sum(x["weights"]) - 1) < 0.00001
    and x["elf"] == 1
    and math.dist(x["head"], x["joints"]["head"]) < 0.001
    for x in a
)
assert all(x["state"] == ("Walk" if 32 <= i < 330 else "Idle") for i, x in enumerate(a))
for lo, hi, goal in ((44, 134, 90), (149, 311, 120)):
    group = a[lo : hi + 1]
    v = np.diff([p["pos"][1] for p in group]) / np.diff([p["t"] for p in group])
    assert np.allclose(v, goal) and all(x["weights"][1] > 0.9999 for x in group)
    print(
        "cm/s",
        round(np.mean(v), 3),
        "km/h",
        round(0.036 * np.mean(v), 3),
        "slip",
        stance(group),
    )


def depth(rows):
    return round(
        max(0, 499.9 - min(x["joints"]["ball_" + s][2] for x in rows for s in "lr")), 3
    )


print("distance", a[-1]["pos"][1], "start", depth(a[:44]), "walk", depth(a[44:312]))
assert depth(a[44:312]) == depth(a[-45:]) == 0
for tag in ("phase", "stable"):
    depths = []
    for delta in range(0, 34, 3):
        q = (
            read("stride/" + tag + str(delta))
            if tag == "stable" or delta
            else read("stride/walk")
        )
        assert len(q) == 330 + delta
        depths.append(depth(q[-45:]))
        if not delta:
            print(tag, "moving", depth(q[44:285]), "full", depth(q))
    print(tag, "stops", depths)
from scipy.spatial.transform import Rotation

for key in ("keys", "stable"):
    rows = json.loads((w / ("stride/" + key + ".json")).read_text())
    for side in "lr":
        q = Rotation.from_quat([r["calf_" + side][1] for r in rows])
        print(
            key,
            side,
            "max deg",
            round(max(np.degrees((q[:-1].inv() * q[1:]).magnitude())), 2),
        )
