"""Offline test of local joint envelopes. Never modify the source GLB."""

import json
import struct
from copy import deepcopy
from math import cos, sin, sqrt

import numpy as np
from base import HERE, legs, ramp, read, require, unit
from equipment.glb import YUP
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

LIMITS = read(HERE / "limits.json")
JOINTS = ("outward", "pitch", "roll")


def envelope(*items):
    """Intersection of ranges in a common calibrated coordinate system."""
    bounds = deepcopy(LIMITS["human_trial"])
    for item in items:
        for name, (lo, hi) in LIMITS[item].items():
            a, b = bounds[name]
            bounds[name] = [max(lo, a), min(hi, b)]
            require(bounds[name][1] > bounds[name][0], "empty motion range " + name)
    return bounds


def ankle(leg, skin):
    shin = skin[..., leg.bone, :3, :3] @ leg.mount[:3, :3]
    foot = skin[..., leg.bones[2], :3, :3] @ leg.boot[:3, :3]
    return Rotation.from_matrix(shin.swapaxes(-1, -2) @ foot).as_euler("ZXY", degrees=True)


def angle(a, b, c):
    return np.rad2deg(np.arccos(np.clip((unit(b - a) * unit(c - b)).sum(-1), -1, 1)))


def chain_metrics(body, key, rate=1):
    g = body.g
    t = np.arange(round(g.duration(key) * 60) * rate + 1) / (60 * rate)
    world = g.pose(key, t)
    state = world @ body.ibm
    data = {}
    for leg in legs(body):

        def loc(name, leg=leg):
            return world[:, g.names[name + leg.tag], :3, 3]

        knee = angle(loc("Thigh"), loc("Shin"), loc("Foot"))
        elbow = angle(loc("UpperArm"), loc("Forearm"), loc("Hand"))
        trunk = world[:, g.names["Pelvis"], :3, 3] - world[:, g.names["Neck"], :3, 3]
        shoulder = angle(loc("UpperArm") - trunk, loc("UpperArm"), loc("Forearm"))
        data[leg.tag] = dict(
            knee=knee,
            elbow=elbow,
            shoulder_elevation=shoulder,
            **dict(zip(JOINTS, ankle(leg, state).T)),
        )
    return t, data


def bounds(profile, lock):
    return np.array(
        [profile["outward"], profile["pitch_load" if lock else "pitch_free"], profile["roll"]]
    ).T


def load_weight(key, tag, t):
    a, b = LIMITS["contacts"][key][tag]
    d = np.maximum(a - t, t - b)
    if key == "Climb" and tag == ".L":
        d = np.minimum(d, t - 2)
    return 1.0 - ramp(d, 0.0, 4.0)


def phase_bounds(profile, key, tag, t):
    loaded = load_weight(key, tag, t)
    return bounds(profile, False) + (bounds(profile, True) - bounds(profile, False)) * loaded


def softness(v, lo, hi, width=2.0):
    """Identity away from the limit. C1 shoulder ending in a hard stop."""
    width = np.minimum(width, (hi - lo) * 0.25)
    x = np.clip((v - lo + width) / (2 * width), 0, 1)
    y = np.clip((hi + width - v) / (2 * width), 0, 1)
    return np.where(
        v < lo + width, lo + width * x * x, np.where(v > hi - width, hi - width * y * y, v)
    )


def between(a, b):
    # Shortest rotation between two non-antipodal unit vectors.
    ax = np.cross(a, b)
    return Rotation.from_quat([*ax, 1 + a @ b]).as_matrix()


def normalize(v):
    return v / np.linalg.norm(v)


class Chain:
    def __init__(self, l, world, key, t, profile, ceiling):
        self.leg = l
        self.H, self.K, self.F = world[l.bones[:3], :3, 3]
        self.U = np.linalg.norm(self.K - self.H)
        self.L = np.linalg.norm(self.F - self.K)
        self.d0 = normalize(self.H - self.F)
        k = self.K - self.F
        self.pole = normalize(k - self.d0 * (k @ self.d0))
        self.base = normalize(self.K - self.F)
        self.upper = normalize(self.K - self.H)
        self.flex = angle(self.H, self.K, self.F)
        skin = world @ l.body.ibm
        self.shin = skin[l.bone, :3, :3] @ l.mount[:3, :3]
        self.foot = skin[l.bones[2], :3, :3] @ l.boot[:3, :3]
        self.ank = ankle(l, skin)
        start, end = LIMITS["contacts"][key][l.tag]
        self.lock = start <= t <= end or (key == "Climb" and l.tag == ".L" and t <= 2)
        self.free = (
            0.0 if self.lock else min(1.0, abs(t - start) / 4 if t < start else abs(t - end) / 4)
        )
        self.lo, self.hi = phase_bounds(profile, key, l.tag, t)
        self.ceiling = min(profile["knee"][1], ceiling)
        self.minimum = sqrt(
            self.L**2 + self.U**2 + 2 * self.U * self.L * cos(np.deg2rad(self.ceiling))
        )
        self.limit = self.L + self.U - 0.02
        self.clear_hand = (key == "Climb" and l.tag == ".L") * ramp(t, 5, 11) * ramp(t, 26, 17)
        self.width = l.H * 0.088
        self.wrist = world[l.names["Hand.L"], :3, 3]

    def solve(self, shift, variables, finish=False):
        H = self.H + shift
        twist = variables[0]
        F = self.F + variables[1:] * 100 * self.free
        d = H - F
        length = np.linalg.norm(d)
        d /= length
        # The knee is on the intersection circle of two spheres.
        x = (self.L**2 + length**2 - self.U**2) / (2 * length)
        r = sqrt(max(0.01, self.L**2 - x * x))
        pole = normalize(self.pole - d * (self.pole @ d))
        side = np.cross(d, pole)
        K = F + x * d + r * (cos(twist) * pole + sin(twist) * side)
        z = normalize(K - F)
        # Pitch and roll do not depend on axial twist of the shin.
        local = z @ self.foot
        pitch = np.degrees(np.arcsin(np.clip(local[1], -1, 1)))
        roll = np.degrees(np.arctan2(-local[0], local[2]))
        a = np.array([pitch, roll])
        err = a - np.clip(a, self.lo[1:] + 0.75, self.hi[1:] - 0.75)
        if not finish:
            return [
                *(err * (0.08 if self.free == 1 else 2.0)),
                self.clear_hand * max(0.0, K[0] - self.wrist[0] + self.width) / 9.0,
                max(self.minimum - length, 0) * 0.45,
                max(length - self.limit, 0) * 3,
                *((K - self.K) / 155),
                twist * 1.35,
                *variables[1:],
            ]
        new_x = between(self.base, z) @ self.shin
        old_yaw = Rotation.from_matrix(new_x.T @ self.foot).as_euler("ZXY", degrees=True)[0]
        target = softness(np.array([old_yaw, pitch, roll]), self.lo + 0.35, self.hi - 0.35)
        if self.lock:
            target[1:] = a
        spin = Rotation.from_euler("Z", old_yaw - target[0], degrees=True).as_matrix()
        shin = new_x @ spin
        foot = shin @ Rotation.from_euler("ZXY", target, degrees=True).as_matrix()
        return H, K, F, shin, foot, target


def frame(b, world, key, t, profile, ceiling, prior=None):
    chains = [Chain(l, world, key, t, profile, ceiling) for l in legs(b)]
    if all(
        c.flex <= c.ceiling - 0.5 and np.allclose(c.ank, softness(c.ank, c.lo, c.hi), atol=0.001)
        for c in chains
    ):
        return np.zeros(11)

    def residual(x):
        shift = x[:3] * 100
        cost = [2.0, 1.25, 2.4] if key == "Block" else [1.9, 1.3, 1.0]
        regularizer = (
            []
            if prior is None
            else (x - prior) * [1.4, 1.4, 1.4, 11.0, 1.0, 1.0, 1.0, 11.0, 1.0, 1.0, 1.0]
        )
        return [
            *(x[:3] * cost),
            *chains[0].solve(shift, x[3:7]),
            *chains[1].solve(shift, x[7:11]),
            *regularizer,
        ]

    return least_squares(
        residual, np.zeros(11) if prior is None else prior, max_nfev=45, ftol=1.0e-6
    ).x


def plant_hand(b, world, t, shift, matrices):
    """Keep the original palm target during support. Move clear on release."""
    ids = b.g.names
    spine, upper, lower, hand = [ids[k] for k in ("Spine", "UpperArm.L", "Forearm.L", "Hand.L")]
    hold = ramp(t, 4, 9) * ramp(t, 22, 17)
    release = ramp(t, 17, 21) * ramp(t, 30, 24)
    if not (hold or release):
        return
    base, S, E, W = world[[spine, upper, lower, hand], :3, 3]
    target = W + (1 - hold) * shift + np.array([0.055 * b.spec["height_mm"] * release, 0.0, 0.0])
    a = np.linalg.norm(E - S)
    d = np.linalg.norm(W - E)
    anchor = base + shift
    # Find the smallest upper torso lean required for reach.
    tilt = 0.0
    for theta in np.arange(0.0, 36.0, 0.25):
        rotation = Rotation.from_euler("X", theta, degrees=True).as_matrix()
        tilt = theta
        if np.linalg.norm(anchor + rotation @ (S - base) - target) < a + d - 2:
            break
    rotation = Rotation.from_euler("X", tilt, degrees=True).as_matrix()
    start = anchor + rotation @ (S - base)
    arm = target - start
    span = np.clip(np.linalg.norm(arm), abs(a - d) + 2.0, a + d - 1.0)
    axis = normalize(arm)
    pole = rotation @ (E - S) + np.array([release * 18, 0.0, 0.0])
    pole = normalize(pole - axis * (axis @ pole))
    x = (a * a + span * span - d * d) / (2 * span)
    joint = start + axis * x + pole * sqrt(max(0, a * a - x * x))
    matrices[spine] = rotation @ world[spine, :3, :3]
    matrices[upper] = between(normalize(E - S), normalize(joint - start)) @ world[upper, :3, :3]
    matrices[lower] = (
        between(normalize(W - E), normalize(start + axis * span - joint)) @ world[lower, :3, :3]
    )
    matrices[hand] = world[hand, :3, :3]


def result(b, world, key, t, profile, ceiling, x):
    shift = x[:3] * 100
    matrices = {}
    for i, leg in enumerate(legs(b)):
        c = Chain(leg, world, key, t, profile, ceiling)
        H, K, _F, shin, foot, _target = c.solve(shift, x[3 + 4 * i : 7 + 4 * i], True)
        thigh = between(c.upper, normalize(K - H)) @ world[leg.bones[0], :3, :3]
        matrices[leg.bones[0]] = thigh
        matrices[leg.bone] = shin @ leg.mount[:3, :3].T @ np.linalg.inv(b.ibm[leg.bone, :3, :3])
        matrices[leg.bones[2]] = (
            foot @ leg.boot[:3, :3].T @ np.linalg.inv(b.ibm[leg.bones[2], :3, :3])
        )
    if key == "Climb":
        ids = b.g.names
        for name in ("Spine", "UpperArm.L", "Forearm.L", "Hand.L"):
            matrices[ids[name]] = world[ids[name], :3, :3]
        plant_hand(b, world, t, shift, matrices)
    return shift, matrices


def update(b, key, profile, ceiling):
    g = b.g
    t = np.arange(round(g.duration(key) * 60) + 1)
    frames = g.pose(key, t / 60)
    values = []
    for n, p in enumerate(frames):
        prior = values[-1] if values and key == "Climb" else None
        values.append(frame(b, p, key, n, profile, ceiling, prior))
    values = np.asarray(values)
    if key == "Climb":
        # A regularized second pass prevents a switch of knee pole between keys.
        guide = gaussian_filter1d(values, 1.1, axis=0)
        values = np.asarray(
            [frame(b, p, key, n, profile, ceiling, guide[n]) for n, p in enumerate(frames)]
        )
    if not values.any():
        return {}, 0
    results = [
        result(b, p, key, n, profile, ceiling, x) for n, (p, x) in enumerate(zip(frames, values))
    ]
    corrections = {}
    pelvis = g.names["Pelvis"]
    parent = frames[:, g.parent[pelvis]]
    shift = np.stack([r[0] for r in results])
    positions = frames[:, pelvis, :3, 3] + shift - parent[:, :3, 3]
    corrections[pelvis, "translation"] = (
        np.einsum("nji,nj->ni", parent[:, :3, :3], positions) @ YUP * 0.001
    )
    absolute = {idx: np.stack([r[1][idx] for r in results]) for idx in results[0][1]}

    def rotation_of(j):
        if j in absolute:
            return absolute[j]
        if j not in g.parent:
            return frames[:, j, :3, :3]
        parent = g.parent[j]
        return (
            rotation_of(parent)
            @ frames[:, parent, :3, :3].transpose(0, 2, 1)
            @ frames[:, j, :3, :3]
        )

    for idx, rotation in absolute.items():
        parent = g.parent[idx]
        rel = rotation_of(parent).transpose(0, 2, 1) @ rotation
        q = Rotation.from_matrix(YUP.T @ rel @ YUP).as_quat()
        for i in range(1, len(q)):
            if q[i] @ q[i - 1] < 0:
                q[i] *= -1
        corrections[idx, "rotation"] = q
    return corrections, float(np.linalg.norm(shift, axis=1).max())


def bake(b, dest, items, ceiling, only=()):
    """Derivative GLB with the same meshes, weights, skin, nodes and key times."""
    profile = envelope(*items)
    doc = deepcopy(b.g.j)
    data = bytearray(b.g.b)
    record = {}
    for animation in doc["animations"]:
        key = animation["name"]
        if only and key not in only:
            continue
        if key not in LIMITS["contacts"]:
            continue
        targets, lift = update(b, key, profile, ceiling)
        record[key] = lift
        for chan in animation["channels"]:
            name = chan["target"]["node"], chan["target"]["path"]
            if name not in targets:
                continue
            val = np.array(targets.pop(name), dtype="<f4")
            sam = animation["samplers"][chan["sampler"]]
            ts = b.g.arr(sam["input"])[:, 0]
            require(
                len(ts) == len(val) and np.allclose(ts, np.arange(len(val)) / 60),
                "unexpected key times",
            )
            require(np.isfinite(val).all(), "invalid IK")
            view = {"buffer": 0, "byteOffset": len(data), "byteLength": val.nbytes}
            acc = {
                "bufferView": len(doc["bufferViews"]),
                "count": len(val),
                "componentType": 5126,
                "type": "VEC" + str(val.shape[1]),
            }
            doc["bufferViews"].append(view)
            sam["output"] = len(doc["accessors"])
            doc["accessors"].append(acc)
            data.extend(val.tobytes())
        require(not targets, "missing channels")
    doc["buffers"][0]["byteLength"] = len(data)
    head = json.dumps(doc, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    head += b" " * (-len(head) % 4)
    dest.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(head) + len(data), len(head), b"JSON")
        + head
        + struct.pack("<I4s", len(data), b"BIN\0")
        + data
    )
    return record
