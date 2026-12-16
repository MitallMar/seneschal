import sys, json, numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.ndimage import gaussian_filter1d
from pathlib import Path

stable = sys.argv[1] == "stable"
assert sys.argv[1] in ("stable", "first")
w = Path(__file__).resolve().parent / "stride"
data = json.loads((w / "joints.json").read_text())


def norm(v):
    return np.linalg.norm(v)


def unit(v):
    return v / norm(v)


def turn(a, b):
    x, y = unit(a), unit(b)
    return R.from_quat([*np.cross(x, y), 1 + np.dot(x, y)])


def leg(row, s):
    keys = [part + "_" + s for part in ["thigh", "calf", "foot", "ball"]]
    hip, knee, ankle, ball = [np.array(row[k][0]) for k in keys]
    target = ankle.copy()
    target[1] -= 0.35 * (ball[1] - row["root"][0][1] - 9)
    a, b = norm(knee - hip), norm(ankle - knee)
    cap = (
        target[2] + np.sqrt((a + b - 0.6) ** 2 - norm((hip - target)[:2]) ** 2) - hip[2]
    )
    return keys, hip, knee, ankle, target, a, b, cap


caps = np.array([min(leg(row, s)[-1] for s in "lr") for row in data])
rise = np.minimum(gaussian_filter1d(caps[:-1], 1, mode="wrap") - 0.7, caps[:-1])
print("pelvis lift", min(rise), max(rise))
out = []
for ix, row in enumerate(data):
    dz = np.array([0, 0, rise[ix % 45]])
    target_tracks = {"pelvis": [(row["pelvis"][2] + dz).tolist(), row["pelvis"][3]]}
    for side in "lr":
        keys, h, k, f, t, a, b, _ = leg(row, side)
        hip = h + dz
        axis = unit(t - hip)
        d = norm(t - hip)
        along = (a * a - b * b + d * d) / (2 * d)
        # Keep the original direction of flexion when the ankle moves.
        bend = k - h
        if stable:
            old = unit(f - h)
            bend = bend - np.dot(bend, old) * old
        pole = unit(bend - np.dot(bend, axis) * axis)
        knee = hip + axis * along + pole * np.sqrt(a * a - along * along)
        q = [R.from_quat(row[key][1]) for key in keys]
        parent = R.from_quat(row["pelvis"][1])
        new = [turn(k - h, knee - hip) * q[0], turn(f - k, t - knee) * q[1], q[2]]
        for key, rot in zip(keys, new):
            quat = (parent.inv() * rot).as_quat()
            if np.dot(quat, row[key][3]) < 0:
                quat *= -1
            target_tracks[key] = [row[key][2], quat.tolist()]
            parent = rot
    out.append(target_tracks)
(w / ("stable.json" if stable else "keys.json")).write_text(
    json.dumps(out, allow_nan=False)
)
