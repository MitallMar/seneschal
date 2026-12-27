"""Adapt the HoundRun01 mirror test to real Rig01 matrices, joints and skin weights."""

import numpy as np
from base import legs, require
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from sections import rings

S = np.diag([-1.0, 1.0, 1.0])
M = np.diag([-1.0, 1.0, 1.0, 1.0])
TESTS = [(0.15, 0, 0), (0, 0.15, 0), (0, 0, 0.15), (0.15, 0.16, -0.17)]


def verify(b):
    right, left = legs(b)
    rest = b.g.pose()[0]
    # Remove tiny export scale and shear before treating the basis as a rotation.
    u, scale, v = np.linalg.svd(rest[:, :3, :3])
    require(np.max(abs(scale - 1)) < 0.001, "non-unit skeleton scale")
    rest[:, :3, :3] = u @ v
    names = [q["name"] for q in b.g.nodes]
    pairs = dict(zip(left.bones, right.bones))
    stations = np.linspace(0.09, 0.985, 64) * left.L
    result = {}
    for i, j in pairs.items():
        a = rest[i, :3, :3]
        r = rest[j, :3, :3]
        local = r.T @ S @ a
        par = b.g.parent[i]
        require(pairs.get(par, par) == b.g.parent[j], "non-mirror parent")
        result[names[i]] = {
            "partner": names[j],
            "head_mm": float(np.linalg.norm(S @ rest[i, :3, 3] - rest[j, :3, 3])),
            "axis_error": float(np.max(abs(local - S))),
        }
    peak = 0.0
    wrong = 0.0
    for test in TESTS:
        posed = {b.g.parent[left.bones[0]]: rest[b.g.parent[left.bones[0]]]}
        for i, j in pairs.items():
            local = rest[j, :3, :3].T @ S @ rest[i, :3, :3]
            R = Rotation.from_rotvec(test).as_matrix()
            for node, delta in [(i, R), (j, local @ R @ local.T)]:
                parent = b.g.parent[node]
                mat = np.eye(4)
                mat[:3, :3] = delta
                posed[node] = posed[parent] @ np.linalg.inv(rest[parent]) @ rest[node] @ mat
            motion_left = posed[i][:3, :3] @ rest[i, :3, :3].T
            motion_right = posed[j][:3, :3] @ rest[j, :3, :3].T
            peak = max(peak, float(np.max(abs(motion_right - S @ motion_left @ S))))
            wrong = max(wrong, float(np.max(abs(local @ R @ local.T - R.T))))
    # Shared skin weights must be proven, including the side swap of each joint.
    maps = []
    for src, dst in [(left, right), (right, left)]:

        def weights(side):
            return np.stack(
                [((b.ids[side.mask] == n) * b.weights[side.mask]).sum(1) for n in side.bones], 1
            )

        dist, idx = cKDTree(b.v[dst.mask]).query(b.v[src.mask] @ S)
        same = dist < 0.01
        err = np.abs(weights(src)[same] - weights(dst)[idx[same]])
        maps.append(
            {
                "tag": src.tag,
                "vertices": len(dist),
                "coincident": int(same.sum()),
                "max_vertex_mm": float(dist.max()),
                "weight_max": float(err.max()),
            }
        )
    hull = [rings(o.wedges(o.mount), stations) for o in (left, right)]
    error = float(np.max(abs(hull[0] - hull[1])))
    reflected = M @ left.mount
    require(peak < 1e-7 and wrong > 0.2, f"orientation mirror failed {peak} {wrong}")
    require(
        max(x["head_mm"] for x in result.values()) < 0.01
        and max(x["axis_error"] for x in result.values()) < 0.001,
        "recalibrate axes",
    )
    require(np.max(abs(reflected - right.mount)) < 0.001, "asymmetric leg anchors")
    return {
        "pairs": result,
        "tests": len(pairs) * len(TESTS),
        "peak": peak,
        "wrong_sign": wrong,
        "sampled_sections_max_mm": error,
        "weights": maps,
        "mounts_mm": {".L": left.mount.tolist(), ".R": reflected.tolist()},
    }
