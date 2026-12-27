"""Privileged film producer. Write only BGR frames, camera and shutter data to film/.
The moving platform is a separate, optional input to the contact pass.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import (
    CLIPS,
    Rotation,
    SEEDS,
    Stage,
    VIEWS,
    arrayfile,
    cameras,
    digest,
    mv,
    np,
    pose_path,
    project,
    read,
    rig_at,
    rotation,
    save,
    write,
)
import time
from concurrent.futures import ThreadPoolExecutor
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import RotationSpline


def synthetic(base):
    # Independent moving target, sampled without reading the animation vault.
    from synth import generate

    rig = rig_at(base)
    gs, ps = generate(rig, "valid")
    ids = read(base / "corpus/valid/selected.json")
    rng = np.random.default_rng(SEEDS["motion"])
    for tag, n, spin in [("sweep", 43, 0), ("orbit", 61, 295)]:
        keys = np.array(ids)[rng.choice(len(ids), 6, replace=False)]
        t = np.linspace(0, 5, n)
        g, p = gs[keys], ps[keys]
        delta = p[:, 4] - p[:, 1]
        de_yaw = rotation("z", np.rad2deg(np.arctan2(delta[:, 0], delta[:, 1])))
        g = de_yaw[:, None] @ g
        p = mv(de_yaw[:, None], p)
        phase = 3 * (t / 5) ** 2 - 2 * (t / 5) ** 3
        yaw = rotation("z", spin * phase)
        G = np.stack(
            [RotationSpline(np.arange(6), Rotation.from_matrix(g[:, j]))(t).as_matrix() for j in range(32)],
            1,
        )
        G = yaw[:, None] @ G
        G[:, 0] = rig.G[0]
        P = mv(yaw[:, None], CubicSpline(np.arange(6), p, bc_type="clamped")(t))
        for j in range(1, 32):
            h = rig.parent[j]
            if j not in (1, 2, 3, 4, 11, 16, 24, 28):
                P[:, j] = P[:, h] + G[:, h] @ rig.G[h].T @ (rig.P[j] - rig.P[h])
        yield tag, G, P, np.zeros((n, 3))


def originals(base):
    rig = rig_at(base)
    clips = [(v, c) for v in ("v10", "v11") for c in CLIPS]
    rng = np.random.default_rng(SEEDS["blind"])
    rng.shuffle(clips)
    for ver, clip in clips:
        motion = read(base / ver / "motion.json")["clips"][clip]
        d = arrayfile(base / "vault" / ver / (clip + ".npz"))
        G, P = d["G"], d["P"]
        assert d["names"].tolist() == rig.names and len(motion["root"]) == len(G)
        R, T = pose_path(motion, len(G))
        G[:, 1:] = R[:, None] @ G[:, 1:]
        P[:, 1:] = mv(R[:, None], P[:, 1:])
        yield ver + "/" + clip, G, P, T


def create(base, pilot):
    stage = Stage(base)
    bank = "dev" if pilot else "sealed"
    vault = base / "vault" / bank
    public = base / bank
    mapping = {}
    meta = {}
    for i, (name, G, P, T) in enumerate(synthetic(base) if pilot else originals(base)):
        t0 = time.perf_counter()
        tag = f"c{i:02}"
        mapping[tag] = name
        X = stage.rig.points(G, P)
        save(vault / (tag + ".npz"), G=G, P=P, T=T, X=X)
        seconds = np.arange(len(X)) / 60
        save(public / "floor" / (tag + ".npz"), seconds=seconds, delta=np.diff(T, axis=0))
        meta[tag] = {}
        for size in (448, 365):

            def render(j):
                v = stage.deform(G[j], P[j])
                return [stage.exposure(v, X[j], size, l) for l in range(3)]

            with ThreadPoolExecutor(5) as pool:
                rows = list(pool.map(render, range(len(X))))
            bgr, uv, visible, support = [np.array([[v[k] for v in row] for row in rows]) for k in range(4)]
            A, b, _ = cameras(size)
            assert np.allclose(uv, project(X, A, b))
            shutter = np.broadcast_to(seconds[:, None], (len(X), 3))
            stem = tag + "_" + str(size) + ".npz"
            save(vault / stem, uv=uv, visible=visible, support=support)
            file = public / "film" / stem
            save(file, bgr=bgr, A=A, b=b, views=VIEWS, shutter=shutter)
            meta[tag][str(size)] = digest(file)
        meta[tag]["capture_and_store_s"] = time.perf_counter() - t0
        print(tag, len(X), round(meta[tag]["capture_and_store_s"], 3), flush=True)
    write(vault / "map.json", mapping)
    write(public / "films.json", meta)
    print("CAPTURE_OK", len(mapping))


if __name__ == "__main__":
    create(Path(sys.argv[1]), {"dev": True, "sealed": False}[sys.argv[2]])
