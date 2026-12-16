from pathlib import Path
import cv2, numpy as np, sys, json

root = Path(__file__).resolve().parent


def analyze(tag, n=112):
    d = root / tag
    rows = list(map(json.loads, (d / "path.jsonl").read_text().splitlines()))
    good = [x for x in rows if abs(x["fov"] - 37.497356) < 0.001]
    assert len(set((tuple(x["cam"]), x["rot"]) for x in good)) == 1
    print(
        tag,
        len(good),
        len(rows),
        good[-1]["t"],
        "fire, sparks, global",
        set((x["rate"], x["spark_rate"], x["world"]) for x in rows),
    )
    a = []
    green = []
    white = []
    base = []
    for j in range(n):
        im = cv2.imread(str(d / f"Fire.{j:04}.png"))
        assert im.shape == (720, 1280, 3)
        base.append(im[215:276, 565:713, 1].mean())
        assert base[-1] > 55, (tag, j, base[-1])
        roi = im[300:555, 430:820].astype(np.int16)
        b, g, r = roi.transpose(2, 0, 1)
        green.append(int(((g > 120) & (g > r)).sum()))
        white.append(int((roi.min(axis=2) >= 245).sum()))
        a.append(roi)
    a = np.asarray(a)
    delta = abs(np.diff(a, axis=0)).mean((1, 2, 3))
    assert np.min(delta) > 0
    print(
        "MAD min,med,p90,max",
        np.percentile(delta, [0, 50, 90, 100]).round(2),
        "G>R",
        sum(green),
        "near white mean",
        round(np.mean(white)),
    )
    print(
        "red area %",
        np.percentile((a[:, :, :, 2] > 200).mean((1, 2)) * 100, [10, 50, 90]).round(2),
    )
    print(
        "lags 1 2 3 4 5 6 8 10",
        np.round([abs(a[k:] - a[:-k]).mean() for k in (1, 2, 3, 4, 5, 6, 8, 10)], 2),
    )
    for k in (0, 28, 56, 84):
        print(k, round(np.median(delta[k : k + 28]), 2))


for tag in sys.argv[1:]:
    analyze(tag)
