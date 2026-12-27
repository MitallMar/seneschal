"""Make animation tracks in Godot parent space. No file contains solver truth as input."""

import argparse
import sys
import os
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import read, write, digest, Rig, mv, tr, C

METHODS = ["stock", "raw", "filtered", "kin", "lock", "plate"]


def tracks(rig, G, P):
    parent = rig.parent[1:]
    R = np.empty_like(G)
    L = np.empty_like(P)
    R[:, 0] = C @ G[:, 0]
    L[:, 0] = mv(C, P[:, 0])
    R[:, 1:] = tr(G[:, parent]) @ G[:, 1:]
    L[:, 1:] = mv(tr(G[:, parent]), P[:, 1:] - P[:, parent])
    Q = Rotation.from_matrix(R).as_quat()
    Q[1:] *= np.cumprod(np.where((Q[1:] * Q[:-1]).sum(2, keepdims=True) < 0, -1.0, 1.0), axis=0)
    return np.concatenate([L, Q], axis=-1).astype("<f4")


def pack(root, small=False):
    rig = Rig(root)
    out = root / "Stand/data"
    out.mkdir(exist_ok=True, parents=True)
    data = {"bones": rig.names, "methods": METHODS, "cases": {}, "version": "DI-0001@v10"}
    # Bind order of the single imported skin is distinct from Blender bone order.
    for name, mode in read(root / "obs/cases.json"):
        if small and (mode != "clean" or name not in ("alert", "strike", "run", "trot", "leapLeft90")):
            continue
        src = root / "obs" / mode / f"{name}.npz"
        meta = {"id": digest(src), "offset": {}, "world": mode == "world"}
        with np.load(src) as inputs:
            meta["keys"] = len(inputs["seconds"])
            meta["views"] = inputs["views"].tolist()
        folder = out / mode
        folder.mkdir(exist_ok=True)
        with (folder / f"{name}.bin").open("wb") as stream:
            for label in METHODS:
                with np.load(root / label / mode / f"{name}.npz") as solution:
                    if meta["id"] != str(solution["obs"]):
                        raise ValueError(f"Wrong observations for {name} {label}")
                    buf = tracks(rig, solution["G"], solution["P"])
                    assert buf.shape == (meta["keys"], 32, 7) and np.isfinite(buf).all()
                    meta["offset"][label] = stream.tell()
                    stream.write(buf.tobytes())
        data["cases"].setdefault(mode, {})[name] = meta
    write(out / "index.json", data)
    print("PACK_OK", sum(map(len, data["cases"].values())), len(METHODS))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("base", type=Path)
    ap.add_argument("--small", action="store_true")
    a = ap.parse_args()
    pack(a.base, a.small)
