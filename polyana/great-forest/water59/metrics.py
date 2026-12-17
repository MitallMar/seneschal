"""Compare synchronized outputs and distinguish changes in color and coverage."""

from clips import root, series
import json
import cv2, numpy as np


def load(tag, i):
    a = cv2.imread(str(root / tag / f"Water.{i:04d}.png"))
    assert a.shape == (720, 1280, 3)
    return a


def intensity(tag):
    a = np.stack(
        [cv2.cvtColor(load(tag, i), cv2.COLOR_BGR2GRAY).mean() for i in range(150)]
    )
    print(
        tag,
        "luma 15-frame medians",
        np.median(a.reshape(-1, 15), 1).round(2),
        "range",
        round(np.ptp(a), 3),
    )
    return a


def patch(img):
    far = img[258:319, 600:854].astype("f")
    near = img[560:644, 676:955].astype("f")
    trunk = img[150:490, 1030:1150].astype("f")
    return [
        int(np.sum((far[:, :, 1] - far[:, :, 2]) > 4)),
        np.median(near[:, :, 1]),
        np.mean(trunk),
    ]


def compare():
    for t in ["Bank", "OliveBank", "Shape", "OliveShape"]:
        p = series(t)
        st = json.loads((root / t / "render.json").read_text())
        ref = series("Bank")
        assert p.shape[1] == ref.shape[1] and np.max(np.abs(p - ref[: len(p)])) < 1e-5
        assert st["seq"].endswith(".LS_GF_RipplesShore") and st["warm"] == 80
        a = np.array([patch(load(t, i)) for i in range(st["count"])])
        print(
            t,
            "median first 5",
            np.median(a[:5], 0).round(2),
            "all",
            np.median(a, 0).round(2),
        )
    for t in ["Low", "WarmLow"]:
        intensity(t)
    old = series("Low")[-150:]
    new = series("WarmLow")[-150:]
    assert np.max(abs(old[:, 1:] - new[:, 1:])) < 1e-4
    print("warm-up time shift", np.median(new[:, 0] - old[:, 0]))


if __name__ == "__main__":
    compare()
