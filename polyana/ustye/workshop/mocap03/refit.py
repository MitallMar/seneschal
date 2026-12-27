"""Additional, post-selection test. Fit projected skin contours to generated RGB.
No command landmarks or commanded motion curves enter this pass.
"""

from pathlib import Path
import sys, time

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from assess import panels
from common02 import np, Stage, read, write, arrayfile, norm, quant, camera4, rotation
from observations import choose
import edges


def calibrated(size):
    M = camera4(size)
    for i, angle in ((0, -10.0), (1, -30.0)):
        M[i, :, :3] = M[i, :, :3] @ rotation("z", angle)
    return M


def calc(root, src):
    stage = Stage(src)
    edges.camera4 = calibrated
    A = calibrated(384)[:, :2, :3]
    b = calibrated(384)[:, :2, 3]
    cut = read(src / "network/cut.json")
    results = {}
    for tag in ("spread", "repeat"):
        folder = root / "runs" / tag
        cfg = read(folder / "metrics.json")["options"]
        assert cfg["front"] == 10 and cfg["angle"] == 30
        for label in ("forward", "back"):
            p = arrayfile(folder / (label + "-read.npz"))
            frames = panels(
                arrayfile(folder / (label + ".npz"))["bgr"],
                [[96, 48, 192, 288], [32, 48, 320, 288], [32, 48, 320, 288]],
            )
            raw = dict(
                uv=p["uv"],
                conf=p["conf"],
                valid=np.ones((len(frames), 3), bool),
                reader=cut["sha"],
                A=A,
                b=b,
                views=["front", "side", "rear"],
                size=384,
                seconds=np.arange(len(frames)) / 16,
            )
            d = choose(stage.rig, raw, "trio", cut["choice"]["cut"])
            t = time.perf_counter()
            G, P, r = edges.refine(stage, p["G"], p["P"], d, frames, edges.SCHEDULE, workers=3)
            elapsed = time.perf_counter() - t
            truth = arrayfile(root / "guide30x10" / (label + ".npz"))
            assert np.allclose(A, truth["A"]) and np.allclose(b, truth["b"])
            X = truth["xyz"]

            def angle(q):
                v = q[:, 17] - q[:, 16]
                u = q[:, 18] - q[:, 17]
                return np.degrees(np.arccos(np.clip((v * u).sum(1) / norm(v) / norm(u), -1, 1)))

            def metrics(q):
                return dict(
                    foot=quant(norm(q[:, 18] - X[:, 18]) * 1000),
                    bend=quant(abs(angle(X) - angle(q))),
                    all=quant(norm(q[:, :31] - X[:, :31]) * 1000),
                )

            before = metrics(stage.rig.points(p["G"], p["P"]))
            after = metrics(stage.rig.points(G, P))
            np.savez_compressed(folder / (label + "-refit.npz"), G=G, P=P)
            results[tag + "/" + label] = dict(before=before, after=after, sec=elapsed)
            print(
                tag,
                label,
                "before and after p95 mm, degrees",
                [(round(v["foot"][1], 2), round(v["bend"][1], 2)) for v in (before, after)],
                flush=True,
            )
            write(root / "refit.json", results)


if __name__ == "__main__":
    calc(Path(sys.argv[1]), Path(sys.argv[2]))
