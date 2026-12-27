"""Background Blender probe. No scene is loaded, written, or exported."""

import hashlib
import json
import os
import sys
import types
from pathlib import Path

sys.dont_write_bytecode = True
USTYE = Path(__file__).resolve().parents[3]
SRC = USTYE / "hound01/20-motion/source"
ART = Path(os.environ.get("DOLYA_ART", "C:/Polyana/Dolya/art"))
samples = ART / "Hound01/20-motion/donor/samples.json"
pins = {
    "anatomy.py": "172a3c4fe4cad681f3c264bb63ea20c9b2d5eb4af6fd7c49d742984e5b563335",
    "clips.py": "e234b52fc50d41d453e15e55c241bea38e9bd626b2729cc825d27a1fbcec6952",
    "transitions.py": "e8f04433c76321778fc6413d8e08a8adabe6fdb2970023e98c7b39e78252b8a8",
    "gaits.py": "ae62c94c779a319bafefbd38a43eafa020921e6961296e862e2a49fa997afd3d",
    "rest.json": "9a1f5589040b2051b08aca32029d44a7cb64c31cc929775fc5258050b9724190",
}
if (
    hashlib.sha256(samples.read_bytes()).hexdigest()
    != "0eff970d7896d40c051a70c8a2c082c883ef20531687792d183d97a4b1dfdc90"
):
    raise ValueError("donor samples")
for name, digest in pins.items():
    if hashlib.sha256((SRC / name).read_text("utf-8-sig").encode()).hexdigest() != digest:
        raise ValueError(name)
sys.path.insert(0, str(SRC))
import anatomy


# The archived script looks for an adjacent donor. Redirect just this path in memory.
def module(name, old, new):
    p = SRC / (name + ".py")
    src = p.read_text("utf-8-sig")
    if src.count(old) != 1:
        raise ValueError(old)
    m = types.ModuleType(name)
    m.__file__ = str(p)
    # Local text is pinned by SHA-256 above. The only edits are the donor path and one expression.
    exec(compile(src.replace(old, new), str(p), "exec"), m.__dict__)  # noqa: S102
    return m


clips = module("clips", "DIR.parent/'donor'/'samples.json'", "Path(" + repr(str(samples)) + ")")
sys.modules["clips"] = clips
trial = module("anatomy", "fade(line.z,", "fade((toe-u).z,")
library = clips.library(True, False)
joints = ("ShinL", "TarsusL", "ShinR", "TarsusR", "PawHL", "PawHR")
normal = ("FL", "FR", "HL", "HR")
alternate = ("FR", "FL", "HR", "HL")


def sample(fn, frame, method, order, lift=0.0):
    pose = fn(frame)
    if lift:
        pose.goals["FR"].p.z += lift
    pose.goals = {k: pose.goals[k] for k in order}
    values = method(pose)
    return [list(values[k][0]) for k in joints]


out = {}
for key, (count, fn, _, _) in library.items():
    if key == "fall":  # floor adjustment and roll are applied later by export.py
        continue
    for mode, func, order, lift in [
        ("old", anatomy.Frame.pose, normal, 0.0),
        ("swapped", anatomy.Frame.pose, alternate, 0.0),
        ("fixed", trial.Frame.pose, normal, 0.0),
        ("reversed", trial.Frame.pose, normal[::-1], 0.0),
        ("lift", anatomy.Frame.pose, normal, 0.02),
        ("lift_fixed", trial.Frame.pose, normal, 0.02),
    ]:
        out.setdefault(key, {})[mode] = [sample(fn, i, func, order, lift) for i in range(count + 1)]
try:
    sample(library["run"][1], 0, anatomy.Frame.pose, normal[::-1])
except UnboundLocalError as exc:
    if "line" not in str(exc):
        raise
    rear_first = "UnboundLocalError: line"
else:
    raise ValueError("missing rear-first control")
if "--rank" not in sys.argv:
    print(
        "BORZYE_ORDER "
        + json.dumps({"joints": joints, "rear_first": rear_first, "clips": out}, separators=(",", ":"))
    )
else:
    import math

    import numpy as np

    groups = {
        "trunk": [k + str(j) for k in ("hip", "front") for j in range(3)]
        + ["bend", "tilt", "bank", "twist", "hip_turn"],
        "neck_head": ["neck", "look", "head", "aim", "roll"],
        "tail": ["wag", "delay", "tail", "wave"],
        "ears": ["ears", "flick"],
        "jaw": ["open"],
        "slide": ["slide_" + leg for leg in normal],
    }
    for leg in normal:
        groups[leg] = [s + "_" + leg + str(j) for s in ("p", "q") for j in range(3)]
    columns = [c for fields in groups.values() for c in fields]

    def modify(frame, name, delta):
        if name.startswith("slide_"):
            frame.slide[name[-2:]] += delta
        elif name.startswith("p_"):
            frame.goals[name[2:4]].p[int(name[-1])] += delta
        elif name.startswith("q_"):
            g = frame.goals[name[2:4]]
            axis = np.eye(3)[int(name[-1])]
            g.q = anatomy.Q(tuple(axis), delta) @ g.q
        elif name[-1].isdigit():
            getattr(frame, name[:-1])[int(name[-1])] += delta
        else:
            setattr(frame, name, getattr(frame, name) + (delta if name == "bend" else math.degrees(delta)))
        return frame

    def jacobian(fn, i, h, method):
        cols = []
        for tag in columns:
            hi, lo = [method(modify(fn(i), tag, e)) for e in (h, -h)]
            data = []
            for name in hi:
                a, b = hi[name], lo[name]
                diff = a[1] @ b[1].conjugated()
                sign = 1 if diff.w >= 0 else -1
                data.append([*(a[0] - b[0]), *(2 * sign * np.asarray(list(diff)[1:]))])
            cols.append(np.asarray(data) / (2 * h))
        return np.stack(cols, axis=-1), list(hi)

    def stats(x):
        u = np.linalg.svd(x.reshape(-1, x.shape[-1]), compute_uv=False)
        return [int((u > tol).sum()) for tol in (0.0005, 0.001, 0.005)]

    def relative(J, names, frame, method, free):
        """Local velocities of the child in its parent's moving frame.

        A common orthogonal change of axes leaves singular values unchanged.
        For a planted goal, its position and orientation inputs are frozen.
        """
        table = method(frame)
        ranks = {}
        for i, name in enumerate(names):
            parent = frame.bind[name][2]
            mat = J[i].copy()
            if parent:
                up = J[names.index(parent)]
                offset = np.asarray(list(table[name][0] - table[parent][0]))
                mat -= up
                mat[:3] -= np.cross(up[3:].T, offset).T
            ranks[name] = {
                "rotation": stats(mat[3:]),
                "offset": stats(mat[:3]),
                "joint": stats(mat),
                "locked": stats(mat[:, free]),
                "locked_rotation": stats(mat[3:, free]),
                "locked_offset": stats(mat[:3, free]),
            }
        return ranks

    def observe(J, names, frame, method, active):
        table = method(frame)

        def point(name, delta):
            idx = names.index(name)
            v = np.asarray(list(table[name][1] @ delta))
            return J[idx, :3] + np.cross(J[idx, 3:].T, v).T

        x = list(J[:, :3])
        cols = []
        samples = {}
        for leg in normal:
            name = "Paw" + leg
            mark = point(name, anatomy.v(0.0, 0.0, -anatomy.ball(leg).z))
            x.append(mark)
            if leg in active:
                cols.append(mark)
        samples["pads"] = stats(np.array(x))
        for leg in normal:
            name = "Paw" + leg
            x.append(point(name, frame.bind[name][1] - frame.bind[name][0]))
        samples["toes"] = stats(np.array(x))
        for name in ("Jaw", "EarL", "EarR"):
            x.append(point(name, frame.bind[name][1] - frame.bind[name][0]))
        samples["face"] = stats(np.array(x))
        _, sig, V = np.linalg.svd(np.vstack(x), full_matrices=False)
        missing = (
            {key: round(float(v), 5) for key, v in zip(columns, V[-1]) if abs(v) > 0.01}
            if sig[-1] < 0.001
            else {}
        )
        for name, offset in [
            ("Lumbar", (0.12, 0, 0.03)),
            ("Tail0", (0.04, 0, 0.03)),
            ("Pelvis", (0.12, 0, 0.03)),
        ]:
            x.append(point(name, anatomy.v(*offset)))
            samples[name] = stats(np.array(x))
        lock_rank = stats(np.array(cols)) if cols else [0] * 3
        return {"extra": samples, "hidden": missing, "point_free": [len(columns) - v for v in lock_rank]}

    result = []
    for clip, frame in [
        ("alert", 25),
        ("walk", 11),
        ("trot", 17),
        ("run", 4),
        ("run", 13),
        ("run", 25),
        ("strike", 12),
    ]:
        fn = library[clip][1]
        active = [k for k, g in fn(frame).goals.items() if g.g]
        free = [j for j, t in enumerate(columns) if not any(t in groups[leg] for leg in active)]
        for source, method in [("archive", anatomy.Frame.pose), ("own_leg", trial.Frame.pose)]:
            for h in (0.002, 0.001):
                J, names = jacobian(fn, frame, h, method)
                subsets = {
                    k: stats(J[:, :, [columns.index(f) for f in tags]]) for k, tags in groups.items()
                }
                strongest = {
                    k: [names[t] for t, v in enumerate(np.linalg.norm(J[:, :, j], axis=1)) if v > 0.003]
                    for j, k in enumerate(columns)
                }
                result.append(
                    {
                        "clip": clip,
                        "frame": frame,
                        "held": active,
                        "step": h,
                        "formula": source,
                        "all": stats(J),
                        "centers": stats(J[:, :3]),
                        "locked": stats(J[:, :, free]),
                        "blocks": subsets,
                        "affected": strongest,
                        "markers": observe(J, names, fn(frame), method, active),
                        "joints": relative(J, names, fn(frame), method, free),
                    }
                )
    print("BORZYE_RANK " + json.dumps({"groups": groups, "results": result}, separators=(",", ":")))
