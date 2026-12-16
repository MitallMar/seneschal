"""Centimetres in UE reference axes. Use a single additive morph over Curve T."""

from pathlib import Path
import numpy as np, sys, json
from scipy.spatial import cKDTree


def smooth(v):
    x = np.clip(v, 0, 1)
    return x * x * (3 - 2 * x)


def edit(k, p):
    x, y, z = p.T
    r = abs(x)
    s = np.sign(x)
    q = p.copy()
    if k == "Trousers":
        # Tuck the top inside the overlapping skirt and the cuffs inside the boot tops.
        tuck = smooth((z - 87) / 10)
        q[:, 0] -= x * 0.087 * tuck
        q[:, 1] -= (y - 1.6) * (0.162 + 0.043 * smooth(y / 10)) * tuck
        ankle = smooth((42 - z) / 7)
        q[:, 0] -= (x - 12.5 * s) * 0.21 * ankle
        q[:, 1] -= (y + 1.25) * 0.21 * ankle
        q[:, 2] -= 1.15 * ankle
    if k in ["Tunic", "Clasp"]:
        hem = smooth((108 - z) / 12) * smooth((30 - r) / 6)
        q[:, 0] += x * 0.009 * hem
        q[:, 1] += (y - 2) * 0.047 * hem
        q[:, 2] += 0.30 * hem * smooth(y / 10)
    if k == "Book":
        tab = smooth((z - 89) / 5)
        q[:, 0] += 1.32 - 1.37 * tab
        q[:, 1] += 0.84 - 0.92 * tab
        q[:, 2] -= 2.86
    if k == "Pouches":
        f = smooth((114 - z) / 11)
        q[:, 0] -= 0.15 + 2.10 * f + 0.12 * smooth(y / 7) * f
        q[:, 1] += np.tanh((y - 1) / 5) * (0.12 + 1.41 * f) + smooth(y / 7) * f * 1.03
        # Extra clearance for the inner wall of the forward pouch and its loop.
        front = smooth((y - 5) / 4) * smooth((20 - r) / 4)
        q[:, 1] += front * (0.56 + 0.64 * f)
        q[:, 0] -= 0.24 * front
    if k == "Spectacles":
        q[:, 1] += 1.51 * smooth((z - 126) / 5)
    if k == "Belt & vials":
        q[:, 0] += 0.036 * x
        q[:, 1] += 0.043 * (y - 2)
    return q


def lift(k, p, side):
    x, y, z = p.T
    r = abs(x)
    q = np.zeros_like(p)
    if k in ["Tunic", "Clasp", "Pouches"]:
        influence = (
            smooth((x * side + 6) / 8)
            * smooth((25 - r) / 7)
            * smooth((y - 1) / 10)
            * smooth((105 - z) / 10)
        )
        if k == "Pouches":
            influence = (
                smooth((x * side + 6) / 8) * smooth(y / 6) * smooth((112 - z) / 9)
            )
            q[:, 0] += side * 1.06 * influence
            q[:, 1] += 3.81 * influence
            q[:, 2] += 0.58 * influence
            return q
        q[:, 1] += (2.85 - 0.92 * smooth((r - 5) / 6)) * influence
        q[:, 2] += (1.63 - 1.42 * smooth((r - 5) / 6)) * influence
        q[:, 0] += 0.64 * side * influence
    if k == "Belt & vials":
        step = smooth((x * side + 5) / 10) * smooth((y - 3) / 10)
        q[:, 1] += 0.55 * step
        q[:, 2] += 0.64 * step
    if k == "Trousers":
        strength = (
            smooth((x * side + 8) / 10)
            * smooth((y - 4) / 8)
            * smooth((z - 72) / 10)
            * smooth((104 - z) / 10)
        )
        q[:, 1] -= (2.4 + 1.6 * smooth((10 - r) / 8)) * strength
        q[:, 2] -= 1.38 * strength
    return q


if __name__ == "__main__":
    v = sys.argv[1]
    a = np.load("neutral.npz")
    d = np.load("a4/T.npz")
    keys = [n for n in a.files if not n.endswith("_t") and n not in ("Body", "Face")]
    old = []
    delta = {}
    fitted = {}
    for k in keys:
        src = d[k] * [1, -1, 1]
        q = edit(k, src)
        delta[k] = q - src
        fitted[k] = q * [1, -1, 1]
        old.append(a[k] * [1, -1, 1])
    incoming = json.loads(Path("Coat.json").read_text())
    tree = cKDTree(np.vstack(old))
    dist, i = tree.query(np.array(list(incoming.values())))
    assert dist.max() < 0.001 and len(np.unique(i)) == len(tree.data)
    shift = np.vstack([delta[k] for k in keys])
    print(
        "mapped vertices, moved, max cm",
        len(i),
        np.sum(np.linalg.norm(shift, axis=1) > 0.001),
        np.linalg.norm(shift, axis=1).max(),
    )
    with Path(v + ".json").open("x") as f:
        json.dump({k: [incoming[k], shift[j].tolist()] for k, j in zip(incoming, i)}, f)
    np.savez(v + ".npz", **fitted)
    for side, letter in [(1, "L"), (-1, "R")]:
        vshift = np.vstack([lift(k, d[k] * [1, -1, 1], side) for k in keys])
        with Path(v + letter + ".json").open("x") as f:
            json.dump(
                {k: [incoming[k], vshift[j].tolist()] for k, j in zip(incoming, i)}, f
            )
        np.savez(
            v + letter + ".npz",
            **{k: lift(k, d[k] * [1, -1, 1], side) * [1, -1, 1] for k in keys},
        )
    script, marker, _ = (
        Path("install.py").read_text(encoding="utf-8-sig").partition("\nfor part,")
    )
    if not marker:
        raise ValueError("Check the installation script")
    with Path("apply" + v + ".py").open("x", encoding="utf-8") as f:
        f.write(
            script
            + f"""
for suffix in ('','L','R'):
    lookup=json.loads((w/('{v}'+suffix+'.json')).read_text())
    morph(u.load_asset('/Game/Wardrobe/OutfitC'),'Fit{v}'+suffix)
"""
        )
