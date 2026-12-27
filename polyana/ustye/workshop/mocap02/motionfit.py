"""Observation-only solvers. Stage order: rays, gaps, robust temporal fit, IK, floor.
All yaw remains in the fitted motion. External displacement is never applied to the result here.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import (
    arrayfile,
    cameras,
    digest,
    mv,
    norm,
    np,
    project,
    read,
    rig_at,
    rotation,
    save,
    tr,
    unit,
    write,
)
import reconstruct as ik
import observations as obs
from scipy.linalg import solveh_banded
from time import perf_counter

FLOAT = ("Pelvis", "Lumbar", "Ribs", "Chest", "ArmL", "ArmR", "ThighL", "ThighR")
LEGS = ("FL", "FR", "HL", "HR")
STEPS = ["raw", "rigid", "gap", "filtered", "kin", "lock"]


def yaw_from(X):
    direction = X[:, 3] - X[:, 0]
    return rotation("z", np.rad2deg(np.arctan2(-direction[:, 0], direction[:, 1])))


def block_fit(H, rhs, lam):
    """Solve (A'WA + D2' Lam D2)x=A'Wb banded in time, one marker at a time."""
    if lam is None:
        return np.linalg.solve(H, rhs[..., None])[..., 0]
    T, K = H.shape[:2]
    band = np.zeros((K, 7, 3 * T))
    for delta in range(3):
        band[:, delta].reshape(K, T, 3)[:, :, : 3 - delta] = np.diagonal(
            H, -delta, axis1=-2, axis2=-1
        ).transpose(1, 0, 2)
    for i, wi in enumerate((1, -2, 1)):
        for j, wj in enumerate((1, -2, 1)):
            if i >= j:
                band[:, 3 * (i - j)].reshape(K, T, 3)[:, j : j + T - 2, :] += (wi * wj) * lam.T[:, :, None]
    result = np.stack(
        [
            solveh_banded(b, y.reshape(-1), lower=True, check_finite=False)
            for b, y in zip(band, rhs.swapaxes(0, 1))
        ]
    )
    return result.reshape(K, T, 3).swapaxes(0, 1)


def rays(rig, d, mode):
    A = d["A"]
    scale = norm(A[:, 0])
    A = A / scale[:, None, None]
    y = (d["uv"] - d["b"][:, None]) / scale[None, :, None, None]
    w = d["conf"] ** 2
    normal = tr(A) @ A
    vec = np.einsum("tvki,vij->tvkj", y, A)

    def equations(w):
        return np.einsum("tvk,vij->tkij", w, normal), np.einsum("tvk,tvkj->tkj", w, vec)

    H, b = equations(w)
    # First get the attitude from the longest visible trunk segment. Missing directions
    # initially keep the neutral coordinate, never a previous version's motion.
    rest = rig.P[rig.bone] + rig.offset
    eig, U = np.linalg.eigh(H)
    null = (U * (eig < 1e-8)[..., None, :]) @ tr(U)

    def invert(H, b, null, target):
        return np.linalg.solve(H + null, (b + mv(null, target))[..., None])[..., 0]

    direct = invert(H, b, null, rest)
    base = yaw_from(direct)
    offset = np.median(direct[:, [0, 3, 5]] - mv(base[:, None], rest[[0, 3, 5]]), axis=1)
    prior = mv(base[:, None], rest) + offset[:, None]
    direct = invert(H, b, null, prior)
    if mode == "raw":
        return direct
    # Linear bridge of missing rays in time. Hold weak inferred rays as priors only.
    hs, bs = equations(w * d["seen"])
    e, V = np.linalg.eigh(hs)
    hole = (V * (e < 1e-8)[..., None, :]) @ tr(V)
    # Solve all gaps jointly. In a long gap allow a weak reading to arrest drift.
    reg = 0.00005
    lam = np.full((len(y) - 2, 56), 0.003)
    gap = block_fit(hs + (H - hs) * 0.05 + reg * np.eye(3), bs + (b - bs) * 0.05 + reg * prior, lam)
    X = direct + mv(hole, gap - direct)
    if mode == "gap":
        return X
    # Robust loss for both acceleration and reprojection. Units are metres.
    for scale_m in (0.075, 0.042, 0.026, 0.018):
        residual = norm(np.einsum("tki,vji->tvkj", X, A) - y)
        ww = w / (1 + (residual / scale_m) ** 2)
        H, b = equations(ww)
        acc = norm(np.diff(X, n=2, axis=0))
        lam = 0.34 / np.sqrt(1 + (acc / 0.020) ** 2)
        X = block_fit(H + reg * np.eye(3), b + reg * prior, lam)
    return X


def complete(rig, X, ok):
    """Fill omitted positions from the neutral shape and *only* the admitted anchors."""
    if ok.all():
        return X
    X = X.copy()
    yaw = yaw_from(X)
    at = rig.index

    def pos(k):
        return X[:, at(k) - 1]

    def tip(k):
        return X[:, rig.labels.index(rig.alias[k] + ".tip")]

    def stretch(key, direction):
        return ik.oriented(rig.links[at(key)], direction, yaw)

    def place(i, j, D):
        pos(i)[:] = pos(j) + D @ (rig.P[at(i)] - rig.P[at(j)])

    torso = ik.oriented(rig.P[4] - rig.P[1], pos("Chest") - pos("Pelvis"), yaw)
    for name in ("Lumbar", "Ribs"):
        place(name, "Pelvis", torso)
    for name in ("ScapL", "ScapR", "Neck"):
        place(name, "Chest", torso)
    face = stretch("Head", tip("Head") - pos("Head"))
    for name in ("Jaw", "EarL", "EarR"):
        place(name, "Head", face)
        tip(name)[:] = pos(name) + face @ rig.links[at(name)]
    tail = ik.oriented(np.sum(rig.links[20:24], 0), tip("Tail3") - pos("Tail0"), yaw)
    for name in ("Tail1", "Tail2", "Tail3"):
        place(name, "Tail0", tail)
    for leg in LEGS:
        j, k, w, t = ik.chain_indices(rig, leg)
        r = X[:, j - 1]
        end = X[:, w - 1]
        ray = end - r
        a, b = rig.length[[j, k]]
        d = norm(ray).clip(abs(a - b) + 1e-5, a + b - 1e-5)
        u = unit(ray)
        axis = yaw @ rig.links[j]
        pole = unit(axis - u * (u * axis).sum(1)[:, None])
        h = (a * a - b * b + d * d) / (2 * d)
        X[:, k - 1] = r + h[:, None] * u + np.sqrt(np.maximum(0, a * a - h * h))[:, None] * pole
        name = "Paw" + leg
        D = stretch(name, tip(name) - pos(name))
        ids = np.where((rig.bone == t) & ~ok)[0]
        X[:, ids] = pos(name)[:, None] + mv(D[:, None], rig.offset[ids])
    return X


def construct(rig, X, rigid):
    # Reuse the validated MoCap01 estimate() through a lossless XYZ -> two-axis adapter.
    # No extra pixels are observed. Disallow filtering or side exchange in the adapter.
    A, b, _ = cameras(448)
    shim = dict(A=A[:2], b=b[:2], uv=project(X, A[:2], b[:2]), conf=np.ones((len(X), 2, 56)), world=True)
    G, P, _ = ik.estimate(rig, shim, raw=not rigid, repair=False)
    if not rigid:
        assert np.allclose(P[:, 1:], X[:, :31])
    return G, P


def lock(rig, G, P, delta):
    assert delta.shape == (len(G) - 1, 3)
    T = np.vstack([np.zeros(3), np.cumsum(delta, 0)])
    pos = P.copy()
    pos[:, 1:] += T[:, None]
    out, centres, report = ik.stabilize(rig, G, pos, None)
    centres[:, 1:] -= T[:, None]
    return out, centres, report


def compute(base, bank, mode, tag):
    folder = base / bank
    rig = rig_at(base)
    src = folder / "obs" / mode / (tag + ".npz")
    d = obs.load(src, rig)
    sha = digest(src)
    info = {}
    X = G = P = None
    for method in STEPS:
        t = perf_counter()
        extra = {}
        if method == "lock":
            assert G is not None and P is not None
            delta = arrayfile(folder / "floor" / (tag + ".npz"))["delta"]
            G, P, extra = lock(rig, G, P, delta)
        elif method in ("rigid", "kin"):
            assert X is not None
            G, P = construct(rig, X, True)
        else:
            X = complete(rig, rays(rig, d, method), d["admitted"])
            G, P = construct(rig, X, False)
        elapsed = perf_counter() - t
        assert np.isfinite(P).all() and np.max(abs(np.linalg.det(G) - 1)) < 1e-4
        save(folder / "solve" / mode / tag / (method + ".npz"), G=G, P=P, obs=sha)
        info[method] = dict(seconds=elapsed, extra=extra)
    write(folder / "solve" / mode / tag / "kin.json", info)
    return sum(i["seconds"] for i in info.values())


if __name__ == "__main__":
    root = Path(sys.argv[1])
    bank = sys.argv[2]
    for mode in sys.argv[3:] or obs.MODES:
        t = [compute(root, bank, mode, tag) for tag in read(root / bank / "films.json")]
        print("IK_OK", mode, len(t), round(sum(t), 2), flush=True)
