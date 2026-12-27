"""Frozen Hound reader, no model fitting or fine-tuning. Three clean views of each run.
Compare one semantic point bank, the 31 bone heads. Only rest length changes the scale.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve().parent / "mocap02"))
from common02 import np, Stage, arrayfile, cameras, read, write, quant, project, norm
from readfilm import read_batch, load
import cv2


def run(root, prior):
    family = root / "family"
    net, model, sha = load(prior)
    cut = read(prior / "network/cut.json")["choice"]["cut"]
    data = {}
    A, b, _ = cameras(448)
    examples = []
    for name in ("Hound", "Flanker", "Matron"):
        stage = Stage(prior)
        m = arrayfile(family / name / "run.npz")
        assert m["names"].tolist() == stage.rig.names
        assert np.array_equal(m["parent"], stage.rig.parent)
        # Bind the drawing and depth labels to this mesh, without fitting any known animation.
        stage.v = m["rest"]
        stage.tri = np.ascontiguousarray(m["tri"], np.int32)
        stage.part = np.ascontiguousarray(m["part"], np.uint8)
        stage.lookup = np.r_[stage.part, 32]
        assert stage.tri.min() >= 0 and stage.tri.max() < len(stage.v) and stage.part.max() < 32
        assert len(stage.tri) == len(stage.part)
        s = 2.25 / np.ptp(stage.v[:, 1])
        X = m["heads"][:, 1:] * s
        truth = project(X, A, b)
        shots = []
        vis = []
        for i, v in enumerate(m["posed"]):
            # Masks are used only for scoring. We evaluate heads, not Hound-specific toe offsets.
            marks = np.concatenate([X[i], np.zeros((25, 3))])
            row = []
            visible = []
            for j in range(3):
                img, uv, good, _ = stage.exposure(v.astype(float) * s, marks, 448, j)
                assert np.allclose(uv[:31], truth[i, j])
                assert np.all(img[[0, -1]] == [48, 39, 34]) and np.all(img[:, [0, -1]] == [48, 39, 34])
                row.append(img)
                visible.append(good[:31])
            shots.append(row)
            vis.append(visible)
        shots = np.stack(shots)
        vis = np.stack(vis)
        u, c = read_batch(net, model, shots, True)
        guess = u[:, :, :31]
        ok = c[:, :, :31] >= cut
        error = norm(guess - truth)
        tri = np.full_like(X, np.nan)
        for t, k in np.argwhere(ok.sum(1) >= 2):
            ix = ok[t, :, k]
            tri[t, k] = np.linalg.lstsq(
                A[ix].reshape(-1, 3), (guess[t, ix, k] - b[ix]).reshape(-1), rcond=None
            )[0]
        mm = 1000 * norm(tri - X) / s

        def score(ids):
            good = vis[:, :, ids]
            readout = ok[:, :, ids]
            e = error[:, :, ids]
            r = mm[:, ids]
            return dict(
                visible=int(good.sum()),
                hit8=float(((e <= 8) & readout)[good].mean()),
                hidden_false=float(readout[~good].mean()) if (~good).any() else None,
                px=quant(e[good & readout]),
                coverage=float(np.isfinite(r).mean()),
                mm=quant(r[np.isfinite(r)]),
                within50=float((r <= 50).mean()),
            )

        stats = dict(
            total=score(np.arange(31)),
            feet=score([13, 18, 26, 30]),
            limbs=score([10, 11, 12, 13, 15, 16, 17, 18]),
            scale=float(s),
            keys=len(X),
            model=sha,
            individual={n: score([k]) for k, n in enumerate(stage.rig.names[1:])},
        )
        data[name] = stats
        np.savez_compressed(
            family / name / "read.npz", uv=guess, conf=c[:, :, :31], visible=vis, error=error, mm=mm
        )
        np.savez_compressed(family / name / "input.npz", bgr=shots, u=u, c=c)
        peak = round((len(X) - 1) * 0.25)
        examples.append(np.hstack(shots[peak][:, 85:375]))
        print(
            name,
            len(X),
            [
                (
                    k,
                    round(v["hit8"], 3),
                    round(v["coverage"], 3),
                    round(v["mm"][1], 2) if v["mm"] else "-",
                    round(v["within50"], 3),
                )
                for k, v in stats.items()
                if k in ("total", "feet", "limbs")
            ],
            flush=True,
        )
    write(family / "results.json", data)
    assert cv2.imwrite(str(family / "three.png"), np.vstack(examples))
    print("FAMILY_READ_OK")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
