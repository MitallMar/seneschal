"""Centimetres in the T pose. Work only on the torso, preserve the neck and hips."""

from pathlib import Path
import json
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree

w = Path(__file__).parent
base = w.parent / "Anna_T01"


def mesh(path):
    raw = Path(path).read_bytes()
    n = int.from_bytes(raw[:4], "little")
    p = np.frombuffer(raw, "<f4", 12 * n, 4).reshape(4, n, 3)
    tri = np.frombuffer(raw, "<u4", offset=4 + 48 * n).reshape(-1, 3)
    return p[0].astype(float), p[3].astype(float), tri


def smooth(x):
    a = x.clip(0, 1)
    return a * a * (3 - 2 * a)


def g(x):
    return np.exp(-x * x)


def curve(z, h, values):
    return CubicSpline(h, values, bc_type="clamped")(z.clip(h[0], h[-1]))


def adjust(p, full):
    x, y, z = p.T
    r = abs(x)
    central = smooth((20 - r) / 3.2) * smooth((146 - z) / 6)
    # Corrections to the measured half-width of T. Keep a single shallow minimum.
    h = [
        96,
        99,
        102,
        105,
        108,
        110,
        112,
        113,
        114,
        116,
        118,
        119,
        120,
        121,
        122,
        123,
        124,
        125,
        126,
        127,
        128,
        129,
        130,
        132,
        135,
        139,
    ]
    ref = np.array(
        [
            37,
            34.8,
            32.4,
            30,
            27.9,
            26.8,
            25.9,
            25.4,
            24.9,
            23.9,
            23.2,
            23.1,
            23.2,
            23.5,
            24.2,
            25.2,
            26.5,
            27.6,
            28.4,
            29.3,
            30.5,
            31.8,
            33.1,
            35.1,
            36,
            36,
        ]
    )
    target = np.array(
        [
            37,
            34.8,
            32.20,
            28.92,
            25.88,
            24.40,
            23.71,
            23.69,
            23.80,
            24.23,
            24.83,
            25.16,
            25.51,
            25.89,
            26.28,
            26.69,
            27.12,
            27.65,
            28.4,
            29.3,
            30.5,
            31.8,
            33.1,
            35.1,
            36,
            36,
        ]
    )
    dx = curve(z, h, (target - ref) / ref) * x * smooth((126 - z) / 1.5)
    # Taper the abdomen into the ribs on the side view without sharpening the navel.
    fy = smooth((y - 1.0) / 10)
    by = smooth((1 - y) / 7)
    dy = fy * curve(
        z,
        [97, 103, 108, 112, 115, 119, 121, 123, 126, 129, 133, 140],
        [0, -0.08, -0.41, -0.68, -0.31, 0.33, 0.60, 0.47, 0, 0, 0, 0],
    )
    dy -= by * curve(
        z,
        [98, 106, 111, 114, 118, 121, 125, 130, 136],
        [0, -0.2, -0.27, -0.11, 0.15, 0.22, 0, 0, 0],
    )
    # Round each lower arc separately. Reduce high projection and keep a soft centre.
    dist = g((r - 7.15) / 5.7)
    front = (
        smooth((y - 6.8) / 6.7)
        * smooth((16.4 - r) / 3.3)
        * smooth((z - 122.8) / 4.0)
        * smooth((141.8 - z) / 3.6)
    )
    side = dist * (0.7 + 0.3 * smooth(r / 3))
    amount = 1.0 if full else 0.64
    dy += (
        front
        * amount
        * (
            side * (1.62 * g((z - 129.8) / 4.60) - 0.54 * g((z - 137.4) / 4.3))
            - 0.70 * g(r / 3.2) * g((z - 128.8) / 5.5)
            - 0.32 * g((r - 13) / 3.5) * g((z - 136) / 4.9)
        )
    )
    dz = -front * amount * (0.45 + 0.55 * dist) * 1.72 * g((z - 132.0) / 7.6)
    dx += np.sign(x) * front * amount * 0.51 * g((r - 10.5) / 4.2) * g((z - 130) / 5.2)
    # Broaden the curved front locally in height without moving the rib cage.
    # Work in the lowered coordinates so the rounded underside stays below the apex.
    q = z + dz
    soft = np.exp(-(((r - 7.5) / 6.7) ** 4))
    dy += (
        front
        * amount
        * (
            soft * (0.54 * g((q - 133.05) / 2.45) - 0.40 * g((q - 129.05) / 1.53))
            + 0.29 * g((r - 10.2) / 3.3) * g((q - 130.1) / 3.8)
            + 0.24 * g(r / 3.3) * g((q - 130) / 4.3)
            - 0.30 * g((r - 4.2) / 3.8) * g((q - 125.6) / 1.8)
        )
    )
    dz -= front * amount * 0.36 * g((r - 7.15) / 5.8) * g((q - 127.25) / 2.75)
    result = np.stack((dx, dy, dz), axis=1) * central[:, None]
    result[(z >= 141.8) | (z <= 96)] = 0
    return result


def make():
    for lod in range(4):
        r, p, t = mesh(base / f"Copy/Saved/ChinQA/saved_lod{2 * lod}b.bin")
        tab = json.loads((base / f"ref{lod}.json").read_text())
        ref = np.array([tab[str(i)] for i in range(len(tab))])
        d, idx = cKDTree(r).query(ref)
        print("LOD", lod, len(r), len(ref), d.max())
        assert d.max() < 0.001
        for tag in "VW":
            delta = adjust(p[idx], tag == "W")
            data = {
                i: [ref[i].tolist(), q.tolist()]
                for i, q in enumerate(delta)
                if np.linalg.norm(q) > 0.001
            }
            print(tag, len(data), delta.min(0).round(2), delta.max(0).round(2))
            with (w / f"S{tag}{lod}.json").open("x") as f:
                json.dump(data, f)


if __name__ == "__main__":
    make()
