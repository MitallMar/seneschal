"""Numerical glTF 2.0 sample of the packed assets used here. NumPy, host Python."""

import hashlib
import json
import struct
from pathlib import Path

import numpy as np

# glTF m -> authoring mm in Blender (x,-z,y)
YUP = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])


def vec(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def quats(q):
    x, y, z, w = vec(q).T
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    ).transpose(2, 0, 1)


def matrix(R, t):
    v = np.broadcast_to(np.eye(4), (*R.shape[:-2], 4, 4)).copy()
    v[..., :3, :3] = R
    v[..., :3, 3] = t
    return v


def sample(t, keys, val, rot):
    if len(keys) == 1:
        return np.repeat(val, len(t), axis=0)
    i = np.clip(np.searchsorted(keys, t, "right") - 1, 0, len(keys) - 2)
    a, b = val[i].astype(float), val[i + 1].astype(float)
    frac = np.clip((t - keys[i]) / (keys[i + 1] - keys[i]), 0, 1)[:, None]
    if not rot:
        return (1 - frac) * a + frac * b
    dot = (a * b).sum(1, keepdims=True)
    b = np.where(dot < 0, -b, b)
    phi = np.arccos(np.clip(abs(dot), 0, 1 - 1.0e-10))
    return vec(np.sin((1 - frac) * phi) * a + np.sin(frac * phi) * b)


class Glb:
    def __init__(self, path):
        self.path = Path(path)
        a = self.path.read_bytes()
        assert a[:4] == b"glTF" and struct.unpack_from("<I", a, 8)[0] == len(a)
        n = struct.unpack_from("<I", a, 12)[0]
        self.sha = hashlib.sha256(a).hexdigest()
        self.j = j = json.loads(a[20 : 20 + n])
        self.b = a[28 + n :]
        if "EXT_meshopt_compression" in j.get("extensionsUsed", []):
            raise ValueError("Use decode.py for compressed donors")
        assert all("uri" not in e for k in ("buffers", "images") for e in j.get(k, []))
        self.nodes = j["nodes"]
        self.names = {a.get("name", str(i)): i for i, a in enumerate(self.nodes)}
        self.parent = {k: i for i, a in enumerate(self.nodes) for k in a.get("children", [])}
        self.clips = {c["name"]: c for c in j.get("animations", [])}

    def block(self, index):
        v = self.j["bufferViews"][index]
        start = v.get("byteOffset", 0)
        return self.b[start : start + v["byteLength"]]

    def arr(self, i):
        acc = self.j["accessors"][i]
        v = self.j["bufferViews"][acc["bufferView"]]
        w = {"VEC2": 2, "VEC3": 3, "VEC4": 4, "SCALAR": 1, "MAT4": 16}[acc["type"]]
        typ = np.dtype(
            {5126: "<f4", 5125: "<u4", 5123: "<u2", 5122: "<i2", 5120: "i1", 5121: "u1"}[
                acc["componentType"]
            ]
        )
        offset = v.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = v.get("byteStride", typ.itemsize * w)
        assert "sparse" not in acc
        data = np.ndarray(
            (acc["count"], w), typ, self.b, offset=offset, strides=(stride, typ.itemsize)
        ).copy()
        if acc.get("normalized"):
            data = np.maximum(data.astype(float) / np.iinfo(typ).max, -1)
        return data

    def duration(self, key):
        return max(float(self.arr(s["input"])[-1, 0]) for s in self.clips[key]["samplers"])

    def world(self, key=None, times=None):
        t = np.array([0.0] if times is None else times)
        tracks = {}
        if key:
            c = self.clips[key]
            for ch in c["channels"]:
                s = c["samplers"][ch["sampler"]]
                u = ch["target"]
                if s.get("interpolation") == "STEP":
                    ix = np.searchsorted(self.arr(s["input"])[:, 0], t, "right") - 1
                    tracks[u["node"], u["path"]] = self.arr(s["output"])[np.maximum(ix, 0)]
                    continue
                assert s.get("interpolation", "LINEAR") == "LINEAR"
                tracks[u["node"], u["path"]] = sample(
                    t, self.arr(s["input"])[:, 0], self.arr(s["output"]), u["path"] == "rotation"
                )
        cache = {}

        def solve(i):
            if i in cache:
                return cache[i]
            n = self.nodes[i]

            def values(k, default):
                return tracks.get(
                    (i, k), np.broadcast_to(n.get(k, default), (len(t), len(default)))
                )

            if "matrix" in n:
                m = np.array(n["matrix"]).reshape(4, 4).T
                m = np.broadcast_to(m, (len(t), 4, 4))
            else:
                r = quats(values("rotation", [0, 0, 0, 1]))
                m = matrix(
                    r * values("scale", [1, 1, 1])[:, None, :], values("translation", [0, 0, 0])
                )
            if i in self.parent:
                m = solve(self.parent[i]) @ m
            cache[i] = m
            return m

        return np.stack([solve(i) for i in range(len(self.nodes))], axis=1)

    def pose(self, key=None, times=None):
        g = self.world(key, times)
        return matrix(YUP @ g[..., :3, :3] @ YUP.T, (g[..., :3, 3] @ YUP.T) * 1000)

    def mesh(self, idx=0):
        (p,) = self.j["meshes"][idx]["primitives"]
        a = p["attributes"]
        return self.arr(a["POSITION"]) @ YUP.T * 1000, self.arr(p["indices"]).reshape(-1, 3)

    def skin(self):
        (p,) = self.j["meshes"][0]["primitives"]
        u = self.j["skins"][0]
        a = p["attributes"]
        v, f = self.mesh()
        weights = self.arr(a["WEIGHTS_0"])
        assert np.allclose(weights.sum(1), 1.0, atol=2e-6) and "WEIGHTS_1" not in a
        ids = np.asarray(u["joints"])[self.arr(a["JOINTS_0"])]
        inv = self.arr(u["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
        ibm = np.broadcast_to(np.eye(4), (len(self.nodes), 4, 4)).copy()
        ibm[u["joints"]] = matrix(YUP @ inv[:, :3, :3] @ YUP.T, (inv[:, :3, 3] @ YUP.T) * 1000)
        return v, f, ids, weights, ibm
