"""Validate the neutral fixture and calibration without inspecting held-out trajectories."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import (
    BGR,
    HERE,
    MESH,
    SEEDS,
    Stage,
    cameras,
    digest,
    norm,
    np,
    pair_map,
    project,
    rig_at,
    tr,
    unit,
    write,
)


def validate(base):
    import stock

    f = stock.modules(base)
    from video2rig.reader import keypoints
    from video2rig.reader.net import normalise, gaussians, decode
    import torch

    pr = f.Project(base / "fixture")
    cr = f.Creature(pr, pr.cfg)
    kps = keypoints(cr)
    assert len(kps) == len(set(k[0] for k in kps)) == 56
    write(base / "fixture/keypoints.json", kps)
    rig = rig_at(base)
    assert list(rig.alias.values()) == cr.rig.names
    for p in ["rig/mesh.npz", "rig/rig.json", "aliases.json", "creature.json"]:
        assert digest(base / "fixture" / p) == digest(base / "vault/neutral11" / p)
    mirror = pair_map(rig)
    assert (mirror != np.arange(32)).sum() == 20
    S = np.diag([-1, 1, 1])
    assert np.max(abs(rig.G[mirror] - S @ rig.G @ S)) < 1e-5
    stage = Stage(base)
    v = stage.deform(rig.G, rig.P)
    assert norm(v - stage.v).max() < 2e-6
    marks = rig.points(rig.G[None], rig.P[None])[0]
    A, b, z = cameras(448)
    assert np.allclose(A @ tr(A), np.eye(2) * 140**2)
    assert np.allclose(A @ z[..., None], 0)
    assert np.allclose(np.cross(A[:, 0], A[:, 1]), -140 * z)
    shots = []
    vis = []
    for j in range(3):
        img, uv, visible, support = stage.exposure(v, marks, 448, j)
        assert np.allclose(uv, project(marks[None], A, b)[0, j])
        assert visible.any() and (~visible).any()
        assert np.all(img[0, 0] == [48, 39, 34])
        shots.append(img)
        vis.append(int(visible.sum()))
    # The two distinctive forepaw colours are on opposite sides in front view.
    for j in (14, 19):
        uv = A[0] @ rig.P[j] + b[0]
        x, y = np.floor(uv).astype(int)
        col = shots[0][y, x].astype(float)
        assert np.dot(unit(col), unit(BGR[j].astype(float))) > 0.99
    assert visible.shape == (56,)
    assert marks[17, 0] > 0 and (A[0] @ marks[17] + b[0])[0] < 224
    import cv2

    assert cv2.imwrite(str(base / "logs/neutral.png"), np.hstack(shots))
    from video2rig.reader.net import MEAN, STD

    x = normalise(torch.tensor(np.stack(shots)))
    expected = (shots[1][:, :, ::-1] / 255.0 - MEAN) / STD
    assert np.allclose(x[1].permute(1, 2, 0).numpy(), expected, atol=2e-6)
    u = project(marks[None], A, b)[0]
    pix, conf = decode(gaussians(torch.tensor(u), torch.ones((3, 56)), sigma=1.5))
    err = norm(pix.numpy() - u).max()
    assert err < 0.2 and conf.min() > 0.85
    print("CALIBRATION OK", len(kps), vis, "decode max px", round(err, 4))
    write(
        base / "logs/protocol.json",
        dict(
            protocol=digest(HERE / "PROTOCOL.md"),
            visible=vis,
            keypoints=digest(base / "fixture/keypoints.json"),
            mesh=MESH,
            decode_max=err,
            pairs={rig.names[i]: rig.names[j] for i, j in enumerate(mirror) if j > i},
            seeds=SEEDS,
        ),
    )


if __name__ == "__main__":
    validate(Path(sys.argv[1]))
