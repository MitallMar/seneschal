"""Frozen GLB tracks. Distances in m, +Y up, -Z forward, root motion external."""

import os
import sys
from dataclasses import dataclass
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
HERE = Path(__file__).resolve().parent
USTYE = HERE.parents[2]
sys.path.insert(0, str(USTYE / "creatures01"))
from forge.actions import B2G, act, apply, rotate
from forge.gltf import GLB, digest, homogeneous, np, skin
from forge.io_core import ART, inside, key, read, require, sha, sources, write
from scipy.spatial.transform import Rotation

__all__ = [
    "ART",
    "B2G",
    "GAITS",
    "GLB",
    "HERE",
    "KEYS",
    "LEGS",
    "LOCKS",
    "MOCAP",
    "OUT",
    "USTYE",
    "Pose",
    "Rig",
    "Rotation",
    "act",
    "angle",
    "apply",
    "capture",
    "coordinates",
    "digest",
    "homogeneous",
    "key",
    "loaded",
    "norm",
    "np",
    "parent_delta",
    "read",
    "require",
    "rotate",
    "rotation_delta",
    "rv",
    "sagittal",
    "sha",
    "skin",
    "sources",
    "spans",
    "tr",
    "write",
]

KEYS = {"Hound": "DI-0001@v11", "Matron": "DI-0002@v09", "Flanker": "DI-0003@v03"}
GAITS = ("walk", "trot", "run")
LEGS = ("FL", "FR", "HL", "HR")
LOCKS = read(HERE / "inputs.json")
MOCAP = ART.parent / "qa/MoCap03/family"
OUT = ART.parent / "research/BorzyeKinematics20"


def loaded(history=False):
    versions = LOCKS["catalog"]
    if not history:
        versions = {k: versions[k] for k in [*KEYS.values(), "DI-0001@v10"]}
    files = sources(versions)
    items = {k: (files[k + "/glb"], files[k + "/motion"]) for k in versions}
    if history:
        for name, pair in LOCKS["lab"].items():
            data = []
            for rel, expected in pair:
                p = inside(ART, rel)
                require(sha(p) == expected, rel)
                data.append(p)
            items[name] = tuple(data)
    return items


def capture(kind, label):
    path = MOCAP / kind / (label + ".npz")
    require(sha(path) == LOCKS["mocap"][kind][label], "MoCap03 " + str(path.name))
    return np.load(path, allow_pickle=False)


def norm(p):
    return np.linalg.norm(p, axis=-1)


def tr(m):
    return m.swapaxes(-1, -2)


def rv(matrix):
    shape = matrix.shape[:-2]
    return Rotation.from_matrix(matrix.reshape(-1, 3, 3)).as_rotvec(degrees=True).reshape(*shape, 3)


def angle(u, v):
    return np.degrees(np.arctan2(norm(np.cross(u, v)), np.sum(u * v, axis=-1)))


def spans(mask):
    return np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)


def sagittal(v):
    """Elevation of a downward segment, positive pointing forward."""
    return np.degrees(np.unwrap(np.arctan2(-v[..., 2], -v[..., 1]), axis=0))


def rotation_delta(absolute, neutral):
    """Remove rest orientation in a common frame. No Euler order or bone-roll bias."""
    return absolute @ tr(neutral)


def parent_delta(deform, parent):
    return tr(deform[:, parent]) @ deform


def coordinates(p, d, rest, parents):
    """Local deformation relative to parent frame and neutral armature."""
    parent = d[:, parents]
    offset = act(tr(parent), p - p[:, parents]) - (rest - rest[parents])
    return parent_delta(d, parents), offset


@dataclass
class Pose:
    rig: object
    clip: str
    time: np.ndarray
    pos: np.ndarray
    rot: np.ndarray
    path: np.ndarray
    hold: np.ndarray
    pad: np.ndarray
    local: np.ndarray
    slide: np.ndarray

    def pick(self, name):
        return self.pos[:, self.rig.ix[name]]

    def tip(self, name):
        j = self.rig.ix[name]
        return self.pos[:, j] + act(self.rot[:, j], self.rig.vector[j])

    def chain(self, leg):
        side = leg[1]
        parts = (
            ("Arm", "Radius", "Carpus", "PawF") if leg[0] == "F" else ("Thigh", "Shin", "Tarsus", "PawH")
        )
        points = [self.pick(k + side) for k in parts] + [self.tip(parts[-1] + side)]
        return np.stack(points, axis=1)

    def supports(self, k):
        windows = self.rig.book["clips"][self.clip]["contacts"][LEGS[k]]
        return [(round(a * 240), round(b * 240) + 1) for a, b in windows]


class Rig:
    def __init__(self, pair, kind):
        self.kind = kind
        self.g, self.book = GLB(pair[0]), read(pair[1])
        g = self.g
        require(set(g.clips) == set(self.book["clips"]) and self.book["fps"] == 60, "clip book")
        self.names = g.names
        self.ix = {k: i for i, k in enumerate(self.names)}
        require(
            len(self.ix) == 32 and g.parent.count(-1) == 1 and g.parent[self.ix["Root"]] == -1, "M2 tree"
        )
        require(all(p < j for j, p in enumerate(g.parent)), "topology")
        self.parents = np.maximum(0, g.parent)
        require(self.names[0] == "Root", "root")
        self.neutral = g.forward()[0]
        self.rest = self.neutral[:, :3, 3]
        require(np.abs(self.neutral @ g.bind - np.eye(4)).max() < 1e-5, "rest bind")
        with capture(kind, "neutral") as z:
            self.order = [z["names"].tolist().index(k) for k in self.names]
            b = self.order
            require(
                [z["names"][j] if j >= 0 else None for j in z["parent"][b]]
                == [self.names[j] if j >= 0 else None for j in g.parent],
                "parent mismatch",
            )
            require(
                np.abs(self.rest @ B2G - z["P"][b]).max() < 2e-6
                and np.abs(B2G.T @ self.neutral[:, :3, :3] - z["G"][b]).max() < 4e-6,
                "neutral mismatch",
            )
            self.vector = self.neutral[:, :3, 1] * z["length"][b, None]
        self.clips = {k: self.sample(k) for k in self.book["clips"]}

    def sample(self, name):
        doc, g = self.book["clips"][name], self.g
        t = np.arange(round(doc["duration"] * 240) + 1) / 240
        keys = np.asarray(doc["root"])
        require(len(keys) == len(t[::4]) and abs(t[::4] - keys[:, 0]).max() < 1e-6, name)
        route = np.stack([np.interp(t, keys[:, 0], v) for v in keys[:, 1:].T], axis=1)
        world = rotate([0.0, 1.0, 0.0], route[:, 2])
        move = np.stack([route[:, 0], np.zeros(len(t)), route[:, 1]], axis=1)
        sk = g.forward(name, t)
        p = sk[..., :3, 3]
        # GLB has tiny export scale noise. Rigid rotation projection is for angle analysis only.
        a = sk[..., :3, :3]
        require(np.abs(tr(a) @ a - np.eye(3)).max() < 0.00004 and np.linalg.det(a).min() > 0.9999, name)
        d = rotation_delta(a, self.neutral[:, :3, :3])
        d = Rotation.from_matrix(d.reshape(-1, 3, 3)).as_matrix().reshape(d.shape)
        require(
            np.abs(p[:, 0]).max() < 1e-5 and np.abs(d[:, 0] - np.eye(3)).max() < 1e-5, "internal travel"
        )
        local, slide = coordinates(p, d, self.rest, self.parents)
        pads = []
        hold = np.zeros((len(t), 4), dtype=bool)
        for k, leg in enumerate(LEGS):
            joint = self.ix["Paw" + leg]
            mark = apply(sk[:, joint] @ g.bind[joint], self.book["paw_rest"][leg])
            pads.append(act(world, mark) + move)
            for x, y in doc["contacts"][leg]:
                i, j = round(x * 240), round(y * 240) + 1
                require(0 <= i < j <= len(t) and not hold[i:j, k].any(), f"contact {name} {leg}")
                hold[i:j, k] = True
        return Pose(self, name, t, p, d, route, hold, np.stack(pads, axis=1), local, slide)

    def check(self):
        drift, floor, ref, duplicate, segments, frames = [], [], [], [], 0, 0
        for c, p in self.clips.items():
            frames += len(p.time)
            for k, leg in enumerate(LEGS):
                proof = np.array(self.book["clips"][c]["paws"][leg])
                require(np.max(abs(proof[:, 0] - p.time[::4])) < 1e-6, c + " key times")
                ref.append(norm(proof[:, 1:] - p.pad[::4, k]).max() * 1000)
                for i, j in p.supports(k):
                    a = p.pad[i:j, k]
                    drift.append([float(norm(a - a[0]).max() * 1000), c, leg, i / 4, (j - 1) / 4])
                    floor.append(float(np.abs(a[:, 1]).max() * 1000))
                    segments += 1
                    if c == "run":
                        r = p.path[i:j]
                        b = act(rotate([0.0, 1.0, 0.0], r[:, 2]), a)
                        b[:, [0, 2]] += r[:, :2]
                        duplicate.append(float(norm(b - b[0]).max() * 1000))
        require(max(ref) < 0.03, f"{self.kind} paw targets {max(ref)}")
        require(max(drift)[0] < 5 and max(floor) < 5 and max(duplicate) > 50, "stance control")
        return {
            "clips": len(self.clips),
            "samples": frames,
            "keys": sum(len(p.time[::4]) for p in self.clips.values()),
            "windows": segments,
            "max_key_mm": float(max(ref)),
            "drift_mm": max(drift),
            "height_mm": max(floor),
            "double_route_mm": max(duplicate),
        }
