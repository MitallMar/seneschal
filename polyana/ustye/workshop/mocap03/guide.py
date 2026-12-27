"""One neutral rig, two counterfactual guides. No GLB Actions are opened.
Only a few angles define the mechanical test, not a finished production animation.
"""

from pathlib import Path
import sys
import numpy as np
import cv2

HERE = Path(__file__).parent.resolve()
sys.path.insert(0, str(HERE.parent / "mocap02"))
from common02 import Stage, rotation, cameras, project, write, digest

cv2.setNumThreads(1)
FRAMES = 33
SIZE = 384
HEIGHT = 288
WIDTHS = (192, 320, 320)
FPS = 16


def poses(rig, sign):
    t = np.arange(FRAMES) / float(FRAMES - 1)
    amount = 0.5 - 0.5 * np.cos(np.clip((0.46 - abs(t - 0.5)) / 0.36, 0, 1) * np.pi)
    R = np.broadcast_to(np.eye(3), (FRAMES, 32, 3, 3)).copy()
    P = np.broadcast_to(rig.P, (FRAMES, 32, 3)).copy()
    # Broad hand-specified movement at the right shoulder and forearm.
    angles = (43.0, 43.0, 32.0, -9.0) if sign > 0 else (-39.0, -24.0, -48.0, -45.0)
    for j, angle in zip(range(16, 20), angles):
        R[:, j] = rotation("x", amount * angle)
        if j > 16:
            P[:, j] = P[:, j - 1] + R[:, j - 1] @ (rig.P[j] - rig.P[j - 1])
    return R @ rig.G, P


def produce(src, out, angle=0, front=0):
    stage = Stage(src)
    rig = stage.rig
    assert rig.names[16:20] == ["ArmR", "RadiusR", "CarpusR", "PawFR"]
    A, b, _ = cameras(SIZE)
    Q = rotation("z", -float(angle))
    F = rotation("z", -float(front))
    A[0] = A[0] @ F
    A[1] = A[1] @ Q
    coords = []
    for j, width in enumerate(WIDTHS):
        coords.append([(SIZE - width) // 2, (SIZE - HEIGHT) // 2, width, HEIGHT])
    for sign, label in [(1, "forward"), (-1, "back")]:
        G, P = poses(rig, sign)
        X = rig.points(G, P)
        rows = []
        for i in range(len(P)):
            v = stage.deform(G[i], P[i])
            photos = []
            for j, (x, y, w, h) in enumerate(coords):
                verts, points = (v @ Q.T, X[i] @ Q.T) if angle and j == 1 else (v, X[i])
                if front and j == 0:
                    verts, points = v @ F.T, X[i] @ F.T
                im = stage.exposure(verts, points, SIZE, j)[0]
                cut = im[y : y + h, x : x + w]
                assert np.all(cut[[0, -1]] == [48, 39, 34]) and np.all(cut[:, [0, -1]] == [48, 39, 34])
                photos.append(cut)
            rows.append(np.hstack(photos))
        frame = np.stack(rows)
        if sign > 0:
            still = frame[0].copy()
            cv2.imwrite(str(out / "reference.png"), still)
        assert np.array_equal(still, frame[0]) and np.array_equal(still, frame[-1])
        edge = np.stack([cv2.Canny(cv2.GaussianBlur(x, (3, 3), 0.65), 48, 112) for x in frame])
        assert edge.max() == 255 and edge.min() == 0
        cv2.imwrite(
            str(out / (label + ".png")), np.vstack([frame[16], cv2.cvtColor(edge[16], cv2.COLOR_GRAY2BGR)])
        )
        uv = project(X, A, b)
        assert np.allclose(
            uv[:, 1, 18, 0] - uv[:1, 1, 18, 0], (P[:, 19, 1] - P[:1, 19, 1]) * 120 * Q[1, 1], atol=1.0e-4
        )
        np.savez_compressed(
            out / (label + ".npz"),
            bgr=frame,
            edge=edge,
            uv=uv,
            xyz=X,
            crops=coords,
            seconds=ticks(),
            A=A,
            b=b,
        )
        print(label, frame.shape, "FR movement px", np.round(uv[16, :, 18] - uv[0, :, 18], 1).tolist())
    write(
        out / "input.json",
        dict(
            views=["front", "side", "rear"],
            fps=FPS,
            angle=angle,
            front=front,
            crops=coords,
            size=SIZE,
            frames=FRAMES,
            source=digest(src / "fixture/rig/mesh.npz"),
            reference=digest(out / "reference.png"),
        ),
    )


def ticks():
    return np.arange(FRAMES) / FPS


if __name__ == "__main__":
    angle = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    out = Path(sys.argv[1]) / ("guide" if angle == 0 else f"guide{angle}")
    out.mkdir(exist_ok=True)
    front = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    if front:
        assert angle == 30 and front == 10
        out = Path(sys.argv[1]) / "guide30x10"
        out.mkdir(exist_ok=True)
    produce(Path(sys.argv[2]), out, angle, front)
