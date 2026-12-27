"""Local coordinate frames on Rig01. Millimetres, Z from wrist to elbow for E18."""

from pathlib import Path

import numpy as np

from .common import read
from .glb import Glb

TAGS = (".R", ".L")


def points(T, p):
    return p @ T[:3, :3].T + T[:3, 3]


def polar(a, r, z):
    a = np.deg2rad(a)
    return np.stack(np.broadcast_arrays(np.sin(a) * r, -np.cos(a) * r, z), axis=-1)


def params(x):
    return (
        np.rad2deg(np.arctan2(x[..., 0], -x[..., 1])),
        np.linalg.norm(x[..., :2], axis=-1),
        x[..., 2],
    )


def parts(path):
    g = Glb(path)
    pose = g.pose()[0]
    for i, rec in enumerate(g.nodes):
        if "mesh" in rec:
            p, f = g.mesh(rec["mesh"])
            yield rec["name"], points(pose[i], p), f.astype(np.int32)


def joined(path):
    a = []
    b = []
    names = []
    first = 0
    for name, p, f in parts(path):
        a.append(p)
        b.append(f + first)
        names.extend([name] * len(f))
        first += len(p)
    return np.concatenate(a), np.concatenate(b), np.array(names)


def groups(ids, w):
    out = []
    for i in np.unique(ids[w > 0]):
        index, j = np.where((ids == i) & (w > 0))
        out.append((int(i), index, w[index, j]))
    return out


class Body:
    def __init__(self, src):
        self.src = Path(src)
        self.g = g = Glb(self.src / "body.glb")
        self.spec = d = read(self.src / "bind.json")
        self.name = d["body"]
        self.v, self.f, self.ids, self.weights, self.ibm = g.skin()
        self.f = self.f.astype(np.int32)
        self.maps = groups(self.ids, self.weights)
        self.rig = {}
        self.length = np.linalg.norm(np.array(d["joints"]["elbow.R"]) - d["joints"]["wrist.R"])
        assert len(g.clips) == 6
        for tag in TAGS:
            T = np.array(d["mounts_m"][tag])
            T[:3, 3] *= 1000
            idx = g.names["Sleeve" + tag]
            self.rig[tag] = (idx, T)
        q = g.pose()[0] @ self.ibm
        residual = np.abs(self.skin(q) - self.v).max()
        assert residual < 0.01, residual

    def poses(self, rate=1, only=(), skip=1):
        for k in self.g.clips:
            if only and k not in only:
                continue
            end = round(self.g.duration(k) * 60)
            seq = np.unique(np.r_[np.arange(0, end * rate + 1, skip) / rate, end])
            state = self.g.pose(k, seq / 60) @ self.ibm
            for index, P in zip(seq, state):
                yield k, float(index), P

    def skin(self, P):
        p = np.zeros_like(self.v)
        for i, j, w in self.maps:
            p[j] += (self.v[j] @ P[i, :3, :3].T + P[i, :3, 3]) * w[:, None]
        return p

    def frame(self, tag, P=None):
        idx, T = self.rig[tag]
        return T if P is None else P[idx] @ T

    def local(self, tag, p, P=None):
        T = self.frame(tag, P)
        return (p - T[:3, 3]) @ T[:3, :3]

    def limb(self, tag):
        # Forearm owner's arm only. The final collision test retains the entire body.
        names = self.g.names
        ix = [
            i
            for k, i in names.items()
            if k.endswith(tag)
            and k.split(".")[0] not in ("Toe", "Shin", "Foot", "Thigh", "Clavicle")
        ]
        weight = (np.isin(self.ids, ix) * self.weights).sum(1)
        local = self.local(tag, self.v)
        ok = (
            (weight > 0.2) & (local[:, 2] > -0.66 * self.length) & (local[:, 2] < 1.6 * self.length)
        )
        tri = self.f[ok[self.f].any(1)]
        if np.linalg.det(self.frame(tag)[:3, :3]) < 0:
            tri = tri[:, ::-1]
        ids, f = np.unique(tri.ravel(), return_inverse=True)
        return ids, f.reshape(-1, 3)
