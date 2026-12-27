"""Preserve fit02 eight strap controls on the original notched orc cut only."""

import json
import struct

import numpy as np
from scipy.spatial import cKDTree

from .glb import YUP, Glb, vec
from .rig import params, parts

ORDER = [
    "Near_A",
    "Near_Buckle",
    "Near_Return",
    "Near_Bend",
    "Far_A",
    "Far_Buckle",
    "Far_Return",
    "Far_Bend",
]


def belt(key):
    for kind in (
        "Wrap_belt",
        "Hide_tail",
        "Wrap_keeper",
        "Bronze_ring",
        "Iron_axis",
        "Iron_bar",
        "Iron_hole",
    ):
        if key.startswith(kind):
            return int(key[len(kind)])
    return -1


def smooth(x):
    t = np.clip(x, 0, 1)
    return t * t * (3.0 - 2 * t)


def modes(v, labels):
    """+1 unit pulls the local piece inward by up to 1 mm."""
    a, _r, _z = params(v)
    a = a % 360.0
    # Four smooth weights in arc coordinates. The actual hole through the
    # buckle is rigid, so its neighbouring leather translates in the same frame.
    a0 = smooth((a - 70) / 25)
    ab = smooth((a - 95) / 21)
    bc = smooth((a - 144) / 46)
    cd = smooth((a - 190) / 59)
    back = 1.0 - smooth((a - 252) / 36)
    blend = np.stack([a0 - ab, ab - bc, bc - cd, cd * back], axis=1)
    u = 1.0 - np.abs(np.minimum(ab, 1.0 - bc) - 1.0)
    radial = np.deg2rad(a + u * (128 - a))
    direction = np.stack([-np.sin(radial), np.cos(radial), np.zeros_like(radial)], 1)
    index = np.asarray([belt(n) for n in labels])
    fixed = np.asarray([n.startswith(("Bronze_ring", "Iron_axis", "Iron_bar")) for n in labels])
    blend[fixed] = [0.0, 1.0, 0.0, 0.0]
    direction[fixed] = [-np.sin(np.deg2rad(128.0)), np.cos(np.deg2rad(128.0)), 0]
    return (
        np.concatenate([blend * (index == i)[:, None] for i in [0, 1]], axis=1)[:, :, None]
        * direction[:, None, :]
    )


def pieces(path):
    v = []
    names = []
    indices = []
    zones = []
    n = 0
    for k, p, f in parts(path):
        pts, ids = np.unique(p, axis=0, return_inverse=True)
        v.append(pts)
        names.extend([k] * len(pts))
        indices.append(ids.ravel()[f] + n)
        zones.extend([k] * len(f))
        n += len(pts)
    return np.concatenate(v), np.concatenate(indices), np.array(names), np.array(zones)


SCALE = 8.0


def slopes(p, labels):
    return np.stack(
        [(modes(p + a, labels) - modes(p - a, labels)) / 0.04 for a in np.eye(3) * 0.02], axis=-1
    )


def write(src, raw, dst):
    v, f, labels, _groups = pieces(raw)
    g = Glb(src)
    j = g.j
    p, t = g.mesh()
    err, match = cKDTree(v).query(p)
    assert err.max() < 0.0001 and len(np.unique(match)) == len(v)
    # Triangle correspondences prevent an accidental swap between nearby surfaces.
    keys = lambda x: sorted(tuple(sorted(u)) for u in x.tolist())
    assert keys(match[t]) == keys(f)
    controls = modes(v, labels)[match]
    deriv = slopes(v, labels)[match]
    mesh = j["meshes"][0]
    prim = mesh["primitives"][0]
    a = prim["attributes"]
    normal = g.arr(a["NORMAL"]) @ YUP.T
    tangent = g.arr(a["TANGENT"])[:, :3] @ YUP.T
    assert "targets" not in prim and "weights" not in mesh
    mesh["extras"] = {"targetNames": ORDER, "millimetresPerUnit": SCALE}
    mesh["weights"] = [0.0] * len(ORDER)
    targets = prim["targets"] = []
    data = bytearray(g.b)

    def accessor(arr):
        arr = np.ascontiguousarray(arr @ YUP, dtype="<f4")
        assert np.isfinite(arr).all()
        bi = len(j["bufferViews"])
        idx = len(j["accessors"])
        j["bufferViews"].append(
            {"buffer": 0, "byteOffset": len(data), "byteLength": arr.nbytes, "target": 34962}
        )
        j["accessors"].append(
            {
                "bufferView": bi,
                "componentType": 5126,
                "count": len(arr),
                "type": "VEC3",
                "min": arr.min(0).tolist(),
                "max": arr.max(0).tolist(),
            }
        )
        data.extend(arr.tobytes())
        return idx

    for i, k in enumerate(ORDER):
        J = np.eye(3) + SCALE * deriv[:, i]
        assert np.linalg.det(J).min() > 0.3
        n = vec(np.einsum("ijk,ij->ik", np.linalg.inv(J), normal))
        tan = vec(np.einsum("ijk,ik->ij", J, tangent))
        targets.append(
            {
                "POSITION": accessor(SCALE * 0.001 * controls[:, i]),
                "NORMAL": accessor(n - normal),
                "TANGENT": accessor(tan - tangent),
            }
        )
    j["buffers"][0]["byteLength"] = len(data)
    j["asset"]["generator"] = "E18 | Blender 5.2.1 + Bracer02 strap controls"
    head = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode()
    head += b" " * (-len(head) % 4)
    dst.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, len(head) + len(data) + 28, len(head), b"JSON")
        + head
        + struct.pack("<I4s", len(data), b"BIN\x00")
        + data
    )
    g2 = Glb(dst)
    assert np.array_equal(g2.mesh()[0], p)
    assert all(g2.block(im["bufferView"]) == g.block(im["bufferView"]) for im in j["images"])
    return len(targets)
