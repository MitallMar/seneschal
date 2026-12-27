"""Cross-form study. The reader is frozen. Only the neutral rig and skin are replaced.
The fitter receives generated 2D detections and RGB. Truth is opened separately for scoring.
"""

import sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve().parent / "mocap02"))
from common02 import np, Stage, arrayfile, cameras, read, write, norm, quant, mv, tr
from bundle import bundle
from motionfit import construct, rays
from edges import refine, SCHEDULE
from observations import choose
from evaluate import angle
from scipy.sparse import csr_matrix


def calibrated(prior, src):
    stage = Stage(prior)
    rig = stage.rig
    neutral = arrayfile(src / "neutral.npz")
    assert rig.names == neutral["names"].tolist() and np.array_equal(neutral["parent"], rig.parent)
    s = 2.25 / np.ptp(neutral["verts"][:, 1])
    old = rig.length.copy()
    # Blender's nearly backward tail basis is stored as float32 and is not
    # quite orthogonal. Project each rest basis to its closest proper rotation.
    raw = neutral["G"].astype(float)
    assert np.max(abs(raw @ tr(raw) - np.eye(3))) < 3.0e-5
    u, _, vt = np.linalg.svd(raw)
    rig.G = u @ vt
    assert np.min(np.linalg.det(rig.G)) > 0.999999
    rig.P = neutral["P"] * s
    rig.length = neutral["length"] * s
    rig.links = rig.G[:, :, 1] * rig.length[:, None]
    # The 25 free ends and lateral paw points use the original proportions
    # within each bone's own rest frame. No animated anchors enter the fit.
    rig.u = rig.u * (rig.length[rig.bone] / old[rig.bone])[:, None]
    rig.offset = mv(rig.G[rig.bone], rig.u)
    stage.v = neutral["verts"] * s
    stage.tri = np.ascontiguousarray(neutral["tri"], np.int32)
    stage.part = np.ascontiguousarray(neutral["part"], np.uint8)
    stage.W = neutral["weights"]
    stage.lookup = np.r_[stage.part, 32]
    v4 = np.column_stack([stage.v, np.ones(len(stage.v))])
    stage.linear = csr_matrix((stage.W[:, :, None] * v4[:, None]).reshape(len(v4), 128))
    assert norm(stage.deform(rig.G, rig.P) - stage.v).max() < 2.0e-6
    return stage, s


def solve(prior, src):
    stage, s = calibrated(prior, src)
    cut = read(prior / "network/cut.json")
    data = arrayfile(src / "input.npz")
    n = len(data["bgr"])
    A, b, _ = cameras(448)
    d = choose(
        stage.rig,
        dict(
            uv=data["u"],
            conf=data["c"],
            valid=np.ones((n, 3), bool),
            reader=cut["sha"],
            A=A,
            b=b,
            views=["front", "side", "rear"],
            size=448,
            seconds=np.arange(n) / 60,
        ),
        "trio",
        cut["choice"]["cut"],
    )
    t = time.perf_counter()
    G, P = construct(stage.rig, rays(stage.rig, d, "filtered"), True)
    G, P = bundle(stage.rig, d, G, P)
    np.savez_compressed(src / "joint.npz", G=G, P=P / s)
    t1 = time.perf_counter()
    G, P, _ = refine(stage, G, P, d, data["bgr"], SCHEDULE)
    np.savez_compressed(src / "edge.npz", G=G, P=P / s)
    return dict(joint=t1 - t, edge=time.perf_counter() - t1)


def audit(prior, src):
    stage, s = calibrated(prior, src)
    m = arrayfile(src / "run.npz")
    ref = arrayfile(src / "rotation.npz")["G"]
    render_error = max(
        norm(stage.deform(g, p * s) / s - v).max() * 1000 for g, p, v in zip(ref, m["heads"], m["posed"])
    )
    assert render_error < 0.1, render_error
    out = dict(agreement_mm=float(render_error))
    for label in ("joint", "edge"):
        d = arrayfile(src / (label + ".npz"))
        err = norm(d["P"] - m["heads"]) * 1000
        deg = angle(d["G"], ref)
        i, j = np.unravel_index(err[:, 1:].argmax(), err[:, 1:].shape)
        out[label] = dict(
            centres=quant(err[:, 1:]),
            degrees=quant(deg[:, 1:]),
            feet=quant(err[:, [14, 19, 27, 31]]),
            worst=[int(i), stage.rig.names[j + 1]],
            misaligned_deg=quant(deg[:, [13, 14, 18, 19]]),
        )
    return out


if __name__ == "__main__":
    root = Path(sys.argv[1]) / "family"
    prior = Path(sys.argv[2])
    stats = {}
    for name in ("Hound", "Flanker", "Matron"):
        src = root / name
        if "--check" in sys.argv:
            stage, s = calibrated(prior, src)
            m = arrayfile(src / "run.npz")
            ref = arrayfile(src / "rotation.npz")["G"]
            print(
                name,
                s,
                max(
                    norm(stage.deform(ref[i], m["heads"][i] * s) / s - m["posed"][i]).max() * 1000
                    for i in [0, len(ref) // 2, -1]
                ),
            )
            continue
        elapsed = solve(prior, src)
        stats[name] = dict(**audit(prior, src), seconds=elapsed)
        print(name, stats[name]["joint"]["centres"], stats[name]["edge"], flush=True)
        write(root / "fit.json", stats)
