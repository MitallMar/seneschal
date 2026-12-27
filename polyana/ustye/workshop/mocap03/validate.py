"""Check the experiment without generating or installing models."""

from pathlib import Path
import sys
import json
import numpy as np
import cv2

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from runtime import sha
from present import read, visual_control
from guide import poses
from common02 import cameras, rig_at, rotation, project


def validate(root, prior):
    data = read(root / "results.json")
    original = read(root / "views.json")
    rig = rig_at(prior)
    for angle, front in [(0, 0), (30, 0), (30, 10)]:
        folder = root / ("guide30x10" if front else "guide30" if angle else "guide")
        a = np.load(folder / "forward.npz")
        b = np.load(folder / "back.npz")
        assert np.array_equal(a["bgr"][[0, -1]], b["bgr"][[0, -1]])
        assert np.array_equal(a["bgr"][0], cv2.imread(str(folder / "reference.png")))
        assert np.array_equal(a["edge"][0], b["edge"][0])
        assert (a["edge"][16] != b["edge"][16]).sum() > 150
        for sign, d in [(1, a), (-1, b)]:
            G, P = poses(rig, sign)
            assert np.allclose(d["xyz"], rig.points(G, P))
            A, c, _ = cameras(384)
            A[0] = A[0] @ rotation("z", -float(front))
            A[1] = A[1] @ rotation("z", -float(angle))
            assert np.allclose(d["uv"], project(d["xyz"], A, c))
            assert np.array_equal(d["bgr"][0], d["bgr"][-1])
            assert sign * (d["uv"][16, 1, 18, 0] - d["uv"][0, 1, 18, 0]) > 30
            for kind, idx in [("keys", [0, 16, 32]), ("five", [0, 8, 16, 24, 32])]:
                x = visual_control(d, kind)
                assert np.array_equal(x[idx], d["bgr"][idx])
                assert (np.delete(x, idx, axis=0) == 128).all()
        a.close()
        b.close()
    pairs = 0
    controls = 0
    for tag, rec in data["trials"].items():
        folder = root / "runs" / tag
        events = read(folder / "metrics.json")
        assert events["events"][-1]["tag"] == "finished"
        opt = events["options"]
        if "seed" in opt:
            assert (
                opt["seed"] == (301278 if tag == "repeat" else 301277)
                and opt["steps"] == 22
                and opt["stride"] == 1
            )
            if not opt["codec"]:
                pairs += 1
                assert opt["cfg"] == 5 and opt["shift"] == 8
                controls += int(rec["forward"]["control_pass"] and rec["back"]["control_pass"])
        for name in ("forward", "back"):
            guide = (
                root
                / ("guide30x10" if opt.get("front") else "guide30" if opt.get("angle") else "guide")
                / (name + ".npz")
            )
            if "files" in events:
                assert events["files"][name] == sha(guide)
            output = np.load(folder / (name + ".npz"))["bgr"]
            assert output.shape == (33, 288, 832, 3) and np.isfinite(output).all()
            assert np.std(output) > 5
            assert np.mean(np.abs(output[0].astype(float) - output[16])) > 0
            assert rec[name]["triangulated"] <= 33 and rec[name]["n"] == 33
            assert original[tag + "/" + name]["total"] == (28 if opt.get("control") == "five" else 30)
            for i, frame in enumerate(output):
                assert np.array_equal(frame, cv2.imread(str(root / "frames" / tag / name / f"{i}.png")))
    assert read(root / "video.json")["peak_mae"] < 4
    stats = dict(
        pairs=pairs,
        control_both=controls,
        files={k: sha(root / k) for k in ("results.json", "Сравнение.mp4", "views.json", "index.html")},
    )
    (root / "verified.json").write_text(json.dumps(stats))
    print("VERIFIED", pairs, controls, len(data["trials"]) * 66)


if __name__ == "__main__":
    validate(Path(sys.argv[1]), Path(sys.argv[2]))
