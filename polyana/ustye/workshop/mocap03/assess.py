"""Separate readout. Recognition observes only generated pixels and calibration.
Scores against the commanded guide quantify adherence, not artistic quality.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.resolve().parent / "mocap02"))
from common02 import np, read, write, arrayfile, norm, quant, rig_at, cameras
from readfilm import read_batch, load
from motionfit import construct, rays
from bundle import bundle
from observations import choose
import cv2

cv2.setNumThreads(1)


def panels(images, crops):
    # The model was trained on square panels with a constant BGR background.
    strip = np.empty((len(images), 3, 384, 384, 3), np.uint8)
    strip[:] = [48, 39, 34]
    col = 0
    for i, (x, y, w, h) in enumerate(crops):
        strip[:, i, y : y + h, x : x + w] = images[:, :, col : col + w]
        col += w
    assert col == images.shape[2]
    return strip


def edges(images):
    return np.stack([cv2.Canny(cv2.GaussianBlur(x, (3, 3), 0.65), 48, 112) for x in images])


def overlap(found, a, b):
    # Count matches to command-specific edges, excluding edges shared by both trials.
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))

    def grow(x):
        return np.stack([cv2.dilate(y, kernel) for y in x]) > 0

    mask = (a > 0) & ~grow(b)
    if not mask.any():
        return None
    return float((grow(found) & mask).sum() / mask.sum())


def paired_edges(rgb, truth, other):
    actual = edges(rgb)
    result = []
    left = 0
    for w in (192, 320, 320):
        sl = np.s_[:, :, left : left + w]
        result.append(
            [overlap(actual[sl], truth[sl], other[sl]), overlap(actual[sl], other[sl], truth[sl])]
        )
        left += w
    return result


def measure(trial, src, tag, name, net, model, sha, rig):
    work = trial / "runs" / tag
    settings = read(work / "metrics.json")
    assert settings["events"][-1]["tag"] == "finished"
    stride = settings["options"]["stride"]
    guide = trial / (
        "guide30x10"
        if settings["options"].get("front")
        else "guide30"
        if settings["options"].get("angle")
        else "guide"
    )
    original = arrayfile(guide / (name + ".npz"))
    alt = arrayfile(guide / (("back" if name == "forward" else "forward") + ".npz"))
    rgb = arrayfile(work / (name + ".npz"))["bgr"]
    valid = paired_edges(rgb, original["edge"][::stride], alt["edge"][::stride])
    movie = panels(rgb, original["crops"])
    u, c = read_batch(net, model, movie, True)
    n = len(u)
    A, b, _ = cameras(384)
    if "A" in original:
        A, b = original["A"], original["b"]
    d = choose(
        rig,
        dict(
            uv=u,
            conf=c,
            valid=np.ones(c.shape[:2], bool),
            A=A,
            b=b,
            views=np.array(["front", "side", "rear"]),
            seconds=np.arange(n) * stride / 16,
            reader=sha,
            size=384,
        ),
        "trio",
        read(src / "network/cut.json")["choice"]["cut"],
    )
    ok = d["seen"]
    error = norm(u[:, :, :56] - original["uv"][::stride])
    target = original["xyz"][::stride]
    # A directly triangulated wrist/forefoot is only counted with at least two
    # confident rays. A single visible panel does not determine depth.
    idx = rig.labels.index("PawF.R")
    assert idx == 18
    xyz = np.full((n, 3), np.nan)
    residual = np.full(n, np.nan)
    for t in range(n):
        visible = ok[t, :, idx]
        if visible.sum() < 2:
            continue
        L = A[visible].reshape(-1, 3)
        v = (u[t, visible, idx] - b[visible]).ravel()
        xyz[t] = np.linalg.lstsq(L, v, rcond=None)[0]
        residual[t] = np.sqrt(np.mean((L @ xyz[t] - v) ** 2))
    good = np.isfinite(residual)
    direct = norm(xyz[good] - target[good, idx]) * 1000
    mid = n // 2
    measured = np.where(ok[:, :, idx, None], u[:, :, idx], np.nan)
    side = measured[:, 1, 0]
    dx = side - side[0]
    actual = original["uv"][::stride, 1, idx, 0]
    goal = actual - actual[0]
    guide_delta = float(goal[mid])
    peak = float(dx[mid]) if np.isfinite(dx[mid]) else None
    # A frozen MoCap02 fit is run as a diagnostic only at this different frame rate.
    X = rays(rig, d, "filtered")
    G, P = construct(rig, X, True)
    G, P = bundle(rig, d, G, P)
    predicted = rig.points(G, P)
    deviation = norm(predicted[:, :31] - target[:, :31]) * 1000
    np.savez_compressed(
        work / (name + "-read.npz"),
        uv=u,
        conf=c,
        seen=ok,
        direct=xyz,
        residual=residual,
        goal=goal,
        dx=dx,
        G=G,
        P=P,
    )
    # List of framewise diagnostics for all three positions. These are deviations
    # from a prescribed action. A departure can also be deliberate motion.
    a = predicted[:, 17] - predicted[:, 16]
    b = predicted[:, 18] - predicted[:, 17]
    a0 = target[:, 17] - target[:, 16]
    b0 = target[:, 18] - target[:, 17]

    def bend(a, b):
        return np.degrees(np.arccos(np.clip((a * b).sum(1) / norm(a) / norm(b), -1, 1)))

    cmd_ok = all(x is not None and x > 0.50 and x - y >= 0.20 for x, y in valid[1:])
    foot_ok = bool(
        good.mean() >= 0.8
        and peak is not None
        and abs(peak - guide_delta) <= 10
        and peak * guide_delta > 0
        and np.percentile(direct, 95) <= 50
    )
    still = [j for j in range(31) if j not in (16, 17, 18)]
    res = dict(
        n=n,
        edge_by_view=valid,
        visible_fraction=ok.mean((0, 2)),
        control_pass=cmd_ok,
        tracking_pass=foot_ok,
        bend_error_deg=quant(abs(bend(a, b) - bend(a0, b0))),
        other_joints_mm=quant(deviation[:, still]),
        marker_px=quant(error[ok]),
        pck5=float(((error < 5) & ok).mean()),
        seen=ok[:, :, idx].sum(0),
        triangulated=int(good.sum()),
        direct_mm=quant(direct),
        ray_px=quant(residual[good]),
        command_dx=guide_delta,
        measured_dx=peak,
        trajectory_3d_mm=quant(deviation),
        foot_fit_mm=quant(deviation[:, idx]),
        max_allocation_MiB=settings["events"][-1]["allocated_MiB"],
        effective_seconds=settings["events"][-1]["sec"],
    )
    print(
        tag,
        name,
        "edge",
        np.round(valid, 2).tolist() if all(None not in x for x in valid) else valid,
        "seen",
        res["seen"].tolist(),
        "px",
        peak,
        "3D",
        quant(direct),
        "fit",
        np.round(quant(deviation), 2),
        flush=True,
    )
    write(work / (name + "-score.json"), res)
    return res


def main(trial, src, tags):
    for label_dir in ("input", "input30", "input30x10"):
        if label_dir not in tags:
            continue
        angle = 30 if "30" in label_dir else 0
        front = 10 if "x10" in label_dir else 0
        folder = trial / "runs" / label_dir
        folder.mkdir(exist_ok=True)
        for label in ("forward", "back"):
            bgr = arrayfile(
                trial / ("guide30x10" if front else "guide30" if angle else "guide") / (label + ".npz")
            )["bgr"]
            np.savez_compressed(folder / (label + ".npz"), bgr=bgr)
        write(
            folder / "metrics.json",
            dict(
                options=dict(cases=["forward", "back"], stride=1, angle=angle, front=front),
                events=[dict(tag="finished", allocated_MiB=0, sec=0)],
            ),
        )
    net, model, sha = load(src)
    rig = rig_at(src)
    for tag in tags:
        settings = read(trial / "runs" / tag / "metrics.json")
        for name in settings["options"]["cases"]:
            measure(trial, src, tag, name, net, model, sha, rig)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:])
