"""Neutral-only pose generator and independent render partitions. No action files."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import SEEDS, Stage, digest, mv, np, rotation, save, write
import time
import cv2
from concurrent.futures import ThreadPoolExecutor

COUNTS = {"smoke": 16, "train": 6400, "valid": 256, "check": 256}


def generate(rig, part):
    count = COUNTS[part]
    rng = np.random.default_rng(SEEDS[part])

    def U(a, b):
        return rng.uniform(a, b, count)

    def N(sd):
        return rng.normal(size=count).clip(-2.2, 2.2) * sd

    def rot(x=0, y=0, z=0):
        return rotation("xyz", np.stack(np.broadcast_arrays(x, y, z), -1))

    G = np.broadcast_to(rig.G, (count, 32, 3, 3)).copy()
    P = np.broadcast_to(rig.P, (count, 32, 3)).copy()
    D = np.broadcast_to(np.eye(3), G.shape).copy()
    off = np.zeros_like(P)
    mult = np.where(U(0, 1) < 0.23, 0.20, 1.0)
    yaw = np.where(U(0, 1) < 0.48, N(3), U(-180, 180))
    base = rot(0, 0, yaw)
    pitch = N(9) * mult
    bank = N(5) * mult
    P[:, 1] += np.stack([N(0.047), N(0.074), N(0.08) + np.where(U(0, 1) < 0.3, U(0.04, 0.40), 0)], 1)
    for j in (1, 2, 3, 4):
        D[:, j] = base @ rot(pitch + N(3) * mult, bank + N(2), N(4) * mult)
        if j > 1:
            off[:, j] = np.stack([N(0.008), N(0.012), N(0.014)], 1) * mult[:, None]
    D[:, 5] = D[:, 4] @ rot(N(12) * mult, N(5), N(10) * mult)
    D[:, 6] = D[:, 5] @ rot(N(10) * mult, N(5), N(11) * mult)
    D[:, 7] = D[:, 6] @ rot(-U(0, 39) * mult)
    for j in (8, 9):
        D[:, j] = D[:, 6] @ rot(N(16) * mult, N(9) * mult, N(7))
    dx, dy = N(13) * mult, N(10) * mult
    for j in range(20, 24):
        D[:, j] = base @ rot(pitch * 0.6 + dx, bank, dy)
        dx = dx + N(9) * mult
        dy = dy + N(9) * mult
    # Swing, flex, twist, spread and toe pitch are sampled independently on each side.
    # Absolute directions in the body's frame avoid exploding distal angles in a random walk.
    for j in (11, 16, 24, 28):
        front = j < 20
        sign = -1 if j in (11, 24) else 1
        swing = U(-59, 61) * mult
        flex = U(-25, 40) * mult
        spread = sign * U(-12, 5) * mult
        if front:
            D[:, j - 1] = D[:, 4] @ rot(swing * 0.22 + N(6) * mult, spread * 0.3, N(4))
        off[:, j] = np.stack([N(0.008), N(0.025), N(0.02)], 1) * mult[:, None]
        first = swing + flex * (1 if front else -1)
        second = swing * 0.87 - flex * (1 if front else -1)
        wrist = second + U(-60, 52) * mult if front else swing * 0.7 + N(22) * mult
        for k, ang in enumerate((first, second, wrist, wrist * 0.50 + N(30) * mult)):
            D[:, j + k] = base @ rot(ang + pitch * 0.4, spread + N(4) * mult, N(7) * mult)
    for j in range(1, 32):
        p = rig.parent[j]
        if j != 1:
            P[:, j] = P[:, p] + mv(D[:, p], rig.P[j] - rig.P[p] + off[:, j])
        G[:, j] = D[:, j] @ rig.G[j]
    return G, P


def encode(stage, g, p, size):
    v = stage.deform(g, p)
    X = stage.rig.points(g[None], p[None])[0]
    rows = []
    for i in range(3):
        img, uv, vis, support = stage.exposure(v, X, size, i)
        ok, png = cv2.imencode(".png", img, [cv2.IMWRITE_PNG_COMPRESSION, 1])
        assert ok
        rows.append((png.tobytes(), uv, vis, support))
    return rows


def create(base, part):
    start = time.perf_counter()
    folder = base / "corpus" / part
    folder.mkdir(exist_ok=True, parents=True)
    stage = Stage(base)
    G, P = generate(stage.rig, part)
    sizes = np.where(np.arange(len(G)) % 4 == 1, 365, 448)
    save(folder / "poses.npz", G=G, P=P, sizes=sizes)
    offsets = [0]
    uv = []
    vis = []
    support = []
    gallery = []
    with ThreadPoolExecutor(5) as pool, (folder / "rgb.pack").open("wb") as file:

        def make(j):
            return encode(stage, G[j], P[j], int(sizes[j]))

        for i, rows in enumerate(pool.map(make, range(len(G)))):
            for buf, u, v, c in rows:
                file.write(buf)
                offsets.append(file.tell())
                uv.append(u)
                vis.append(v)
                support.append(c)
            if i < 6:
                gallery.append(
                    np.hstack(
                        [
                            cv2.resize(cv2.imdecode(np.frombuffer(row[0], np.uint8), 1), (256, 256))
                            for row in rows
                        ]
                    )
                )
            if i % 500 == 499:
                print(part, i + 1, round(time.perf_counter() - start, 1), flush=True)
    save(folder / "labels.npz", uv=uv, visible=vis, support=support, offset=offsets, size=sizes.repeat(3))
    assert cv2.imwrite(str(folder / "preview.png"), np.vstack(gallery))
    info = dict(
        part=part,
        seed=SEEDS[part],
        poses=len(G),
        images=len(vis),
        bgr=True,
        seen=float(np.mean(vis)),
        seconds=time.perf_counter() - start,
        sha={k: digest(folder / k) for k in ("poses.npz", "rgb.pack", "labels.npz")},
    )
    write(folder / "info.json", info)
    print("SYNTH_OK", part, len(vis), round(info["seconds"], 2), round(info["seen"], 3), flush=True)


if __name__ == "__main__":
    for part in sys.argv[2:]:
        create(Path(sys.argv[1]), part)
