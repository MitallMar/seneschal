"""Optional RGB refinement, after fitting the reader. Inputs are ordinary 8-bit frames.
At every iteration re-render the neutral mesh in the current pose. Only the candidate
has triangle IDs. Fit its projected boundaries to image residuals, coarse to fine.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import Stage, arrayfile, camera4, digest, norm, np, read, save, unit, write
from bundle import Model, Equations, obs, SIZE
from motionfit import lock
import cv2
import time
from concurrent.futures import ThreadPoolExecutor


def lowpass(img, sigma):
    if sigma <= 0.01:
        return img
    return cv2.GaussianBlur(img, (0, 0), sigma)


def edges(stage, v, cam, ids, ss):
    # Discontinuities between broad-colour patches. Choose the front face,
    # including at a self-occlusion. Return at most one sample per native pixel.
    labels = stage.lookup[ids]
    h, w = labels.shape
    dy, dx = np.nonzero(labels[1:] != labels[:-1])
    hy, hx = np.nonzero(labels[:, 1:] != labels[:, :-1])
    y = np.r_[dy, hy]
    x = np.r_[dx, hx]
    a = ids[y, x]
    b = np.r_[ids[dy + 1, dx], ids[hy, hx + 1]]
    z = v @ cam[2, :3]
    front = (b < 0) | ((a >= 0) & (z[stage.tri[a]].sum(1) >= z[stage.tri[b]].sum(1)))
    faces = np.where(front, a, b)
    delta = np.arange(len(y)) < len(dy)
    x = x + ((~front) & ~delta)
    y = y + ((~front) & delta)
    y, x = y // ss, x // ss
    idx = np.unique(y * (w // ss) + x, return_index=True)[1]
    return y[idx], x[idx], faces[idx]


def align_image(stage, v, jac, cam, target, sigma, ss):
    size = len(target)
    raw, ids = stage.draw(v, cam * ss, size * ss)
    img = cv2.resize(raw, (size, size), interpolation=cv2.INTER_AREA) if ss > 1 else raw
    y, x, f = edges(stage, v, cam, ids, ss)
    # Subsample uniformly by position, never by closeness to the reference.
    if len(f) < 3:
        return np.zeros((SIZE, SIZE)), np.zeros(SIZE), 0, 0
    source = lowpass(img, sigma)
    gx = cv2.Sobel(source, cv2.CV_32F, 1, 0, scale=0.125)[y, x]
    gy = cv2.Sobel(source, cv2.CV_32F, 0, 1, scale=0.125)[y, x]
    diff = source[y, x].astype(np.float32) - target[y, x]
    # Project the colour residual onto the dominant RGB edge. Tangential motion
    # should cost nothing on a straight, uniform boundary.
    g = np.where((norm(gx) > norm(gy))[:, None], gx, gy)
    g = unit(g)
    n = np.stack([(gx * g).sum(1), (gy * g).sum(1)], 1)
    contrast = norm(n)
    r = (diff * g).sum(1) / np.maximum(contrast, 2.0)
    pix = norm(cam[0, :3])
    weight = np.clip(contrast * (sigma + 0.6) / 30, 0, 1) ** 2 / (1 + (r / (1.6 + sigma)) ** 2)
    normals = unit(n) @ cam[:2, :3] / pix
    # Local linearization on the predicted skin. Interpolate the differential
    # at each boundary triangle. Area changes are re-evaluated in the next pass.
    jac3 = jac.reshape(-1, 3 * SIZE)
    delta = stage.face_rows[f] @ jac3
    J = np.einsum("ni,nij->nj", normals, delta.reshape(-1, 3, SIZE))
    jt = (weight[:, None] * J).T
    return jt @ J, jt @ (r / pix), float((r * r * weight).sum()), float(weight.sum())


def refine(stage, G, P, d, bgr, schedule, workers=3):
    model = Model(stage.rig, G, P)
    n = len(G)
    assert bgr.shape == (n, len(d["views"]), int(d["size"]), int(d["size"]), 3)
    cameras = camera4(int(d["size"]))[: len(d["views"])]
    # One row per triangle, derived entirely from the neutral skin.
    if not hasattr(stage, "face_rows"):
        stage.face_rows = sum(stage.linear[stage.tri[:, k]] for k in range(3)) * (1 / 3)
    report = []
    with ThreadPoolExecutor(workers) as pool:
        for sigma, ss, steps, weight in schedule:
            target = [[lowpass(img, sigma) for img in row] for row in bgr]
            for i in range(steps):
                t = time.perf_counter()
                eq = Equations(model)
                eq.landmarks(d, 0.014, 1.0)
                eq.regularize(1.0)
                jac = model.skin_jac()

                def linearize(k):
                    v = stage.deform(model.D[k] @ stage.rig.G, model.P[k])
                    result = [
                        align_image(stage, v, jac[k], cam, img, sigma, ss)
                        for cam, img in zip(cameras, target[k])
                    ]
                    return tuple(map(sum, zip(*result)))

                sq = div = 0
                for k, (H, b, res, wsum) in enumerate(pool.map(linearize, range(n))):
                    eq.H[k] += H * weight
                    eq.b[k] += b * weight
                    sq += res
                    div += wsum
                step = eq.solve(0.014, 1)
                model.update(step, 0.74 if sigma >= 0.6 else 0.55)
                report.append(
                    dict(
                        sigma=sigma,
                        ss=ss,
                        px=float(np.sqrt(sq / max(div, 1))),
                        seconds=time.perf_counter() - t,
                    )
                )
    return *model.state(), report


SCHEDULE = [
    (3.0, 1, 4, 0.06),
    (1.6, 1, 5, 0.11),
    (0.9, 2, 5, 0.20),
    (0.5, 2, 6, 0.35),
    (0.55, 2, 6, 0.65),
    (0.35, 2, 6, 1.3),
]


def solve(base, bank, mode, tag, schedule=SCHEDULE):
    stage = Stage(base)
    folder = base / bank
    src = folder / "obs" / mode / (tag + ".npz")
    sha = digest(src)
    d = obs.load(src, stage.rig)
    if str(d["reader"]) == "ORACLE":
        raise ValueError("RGB refinement requires predictions")
    dest = folder / "solve" / mode / tag
    init = arrayfile(dest / "joint.npz")
    assert str(init["obs"]) == sha
    name = tag + "_" + str(int(d["size"])) + ".npz"
    source = folder / "film" / name
    assert digest(source) == str(arrayfile(folder / "sync" / name)["film"])
    frames = arrayfile(source)["bgr"][:, : len(d["views"])]
    t = time.perf_counter()
    G, P, log = refine(stage, init["G"], init["P"], d, frames, schedule)
    duration = time.perf_counter() - t
    save(dest / "edge.npz", G=G, P=P, obs=sha)
    t = time.perf_counter()
    delta = arrayfile(folder / "floor" / (tag + ".npz"))["delta"]
    G, P, report = lock(stage.rig, G, P, delta)
    locktime = time.perf_counter() - t
    save(dest / "plant.npz", G=G, P=P, obs=sha)
    write(
        dest / "edge.json",
        dict(seconds=duration, iterations=log, schedule=schedule, lock=report, lock_s=locktime),
    )
    return duration, log[0]["px"], log[-1]["px"]


if __name__ == "__main__":
    root = Path(sys.argv[1])
    bank = sys.argv[2]
    modes = sys.argv[3:] or ["pair", "trio", "budget"]
    for mode in modes:
        for tag in read(root / bank / "films.json"):
            print("EDGE_OK", mode, tag, np.round(solve(root, bank, mode, tag), 3), flush=True)
