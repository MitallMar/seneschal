"""Numerics and file boundaries. No archive or motion file required by the reader."""

import os

for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[key] = "1"
os.environ.update(HF_HUB_OFFLINE="1", USE_HUB_KERNELS="NO", HF_HUB_DISABLE_TELEMETRY="1")
import sys
import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path.extend([str(HERE.parent / "mocap01"), str(HERE.parent / "kinematics/pilot")])
from studio import read, write, digest, Rig, norm, mv, tr, C, project, pose_path

VIEWS = ["front", "side", "rear"]
FOV = 3.20
MID = np.array([0.0, 0.0, 0.78])
MESH = "2281e14adfcaa538bf78fc3e0cfc3c28d25629f9bc8656dc06fcf119f8c4a6a6"
DINO = "ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1"
SEEDS = {
    "smoke": 60103,
    "train": 2478103,
    "valid": 714411,
    "check": 594121,
    "optim": 128192,
    "motion": 21813,
    "blind": 90821764,
    "augment": 1295,
    "stress": 37218,
}
CLIPS = ("run", "alert", "strike", "leapLeft90", "leapLeft360")
# RGB for the rest mesh. L cool, R warm. Never paint heatmaps or labelled points.
PALETTE = (
    "555555 7A9C88 A8BE95 BED1AB E5DDBA AF90CB F6E6CE DE758D 76CCED E69555 "
    "4C9CD1 3269B9 27CAB5 9ACCFB 4569F0 DB8C55 DB4839 FFA235 F76DA1 F5DA53 "
    "8DB497 73A68C 65937B BAE395 7953BC 8E8BE8 40889F 72F9F3 "
    "C84B82 F98470 C47543 FFAF8C"
).split()
BGR = np.array([list(bytes.fromhex(c))[::-1] for c in PALETTE], np.uint8)
assert len(BGR) == 32


def unit(v):
    return v / np.maximum(norm(v)[..., None], 1e-12)


def rotation(axis, deg):
    if len(axis) == 1 and np.ndim(deg) == 1:
        deg = deg[:, None]
    return Rotation.from_euler(axis, deg, degrees=True).as_matrix()


def cameras(size):
    eyes = unit(np.array([[0, 1, 0], [1, 0, 0], [-0.83, -0.44, 0.36]]))
    right = unit(np.cross([0, 0, 1], eyes))
    down = np.cross(right, eyes)
    A = np.stack([right, down], 1) * (size / FOV)
    b = size / 2 - A @ MID
    return A, b, eyes * (size / FOV)


def camera4(size):
    A, b, z = cameras(size)
    return np.concatenate(
        [np.concatenate([A, z[:, None]], 1), np.column_stack([b, np.zeros(len(z))])[:, :, None]], -1
    )


def rig_at(base):
    return Rig(base).markers(read(base / "fixture/keypoints.json"))


def pair_map(rig):
    mirror = np.array(
        [
            rig.index(n[:-1] + ("L" if n.endswith("R") else "R")) if n.endswith(("L", "R")) else i
            for i, n in enumerate(rig.names)
        ]
    )
    assert np.array_equal(mirror[mirror], np.arange(32))
    assert np.allclose(rig.P[mirror], rig.P * [-1, 1, 1], atol=2e-6)
    return mirror


def arrayfile(p):
    with np.load(p, allow_pickle=False) as d:
        return {k: d[k] for k in d.files}


def quant(x):
    return np.percentile(x, [50, 95, 100]).tolist() if np.size(x) else None


def save(p, **vals):
    p.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(p, **vals)


def skin_weights(mesh):
    W = np.zeros((len(mesh["idx"]), 32))
    np.add.at(W, (np.arange(len(W))[:, None], mesh["idx"]), mesh["wts"])
    assert np.allclose(W.sum(1), 1) and np.min(W) >= 0
    return W


def skin_matrix(G, P, rig):
    linear = G @ tr(rig.G)
    return np.concatenate([linear, (P - mv(linear, rig.P))[..., None]], -1)


class Stage:
    def __init__(self, base):
        import ctypes as ct
        import cv2

        cv2.setNumThreads(1)
        self.rig = rig_at(base)
        file = base / "fixture/rig/mesh.npz"
        assert digest(file) == MESH
        mesh = arrayfile(file)
        self.v = mesh["verts"]
        self.tri = mesh["tris"].astype(np.int32)
        assert self.tri.min() >= 0 and self.tri.max() < len(self.v)
        W = self.W = skin_weights(mesh)
        from scipy.sparse import csr_matrix

        self.linear = csr_matrix(
            (W[:, :, None] * np.column_stack([self.v, np.ones(len(W))])[:, None]).reshape(len(W), -1)
        )
        self.part = np.argmax(W[self.tri].sum(1), 1).astype("uint8")
        self.allowed = np.zeros((56, 33), bool)
        for k, j in enumerate(self.rig.bone):
            self.allowed[k, [j, self.rig.parent[j]] + self.rig.child[j]] = True
        self.lookup = np.r_[self.part, 32]
        self.fn = ct.CDLL(str(base / "bin/raster.dll")).draw
        self.fn.argtypes = [ct.c_int] * 3 + [ct.c_void_p] * 7
        self.fn.restype = None
        assert BGR.flags.c_contiguous and self.part.flags.c_contiguous

    def deform(self, G, P):
        return self.linear @ tr(skin_matrix(G, P, self.rig)).reshape(128, 3)

    def draw(self, v, cam, s):
        v = np.ascontiguousarray(v, float)
        cam = np.ascontiguousarray(cam, float)
        assert v.shape == self.v.shape and cam.shape == (3, 4) and np.isfinite(v).all() and 8 <= s <= 4096
        rgb = np.empty((s, s, 3), np.uint8)
        ids = np.empty((s, s), np.int32)
        self.fn(
            len(v), len(self.tri), s, *(a.ctypes.data for a in (v, self.tri, cam, self.part, BGR, rgb, ids))
        )
        return rgb, ids

    def exposure(self, v, X, size, view, ss=2):
        import cv2

        m = camera4(size)[view]
        uv = X @ m[:2, :3].T + m[:2, 3]
        hi = m * ss
        img, ids = self.draw(v, hi, size * ss)
        # Disk of radius 20 mm. Parent, self or immediate child must reach the front surface.
        r = int(np.ceil(0.020 * size * ss / FOV))
        y, x = np.mgrid[-r : r + 1, -r : r + 1]
        disk = x * x + y * y <= r * r
        p = np.floor(uv * ss).astype(int)[:, None, :] + np.stack([x[disk], y[disk]], -1)
        inside = ((p >= 0) & (p < size * ss)).all(-1)
        q = p.clip(0, size * ss - 1)
        parts = self.lookup[ids[q[:, :, 1], q[:, :, 0]]]
        support = (self.allowed[np.arange(56)[:, None], parts] & inside).mean(1)
        visible = (support >= 0.06) & ((uv >= 0) & (uv < size)).all(-1)
        return cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA), uv, visible, support
