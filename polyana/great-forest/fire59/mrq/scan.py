import numpy as np, cv2, sys, json
from pathlib import Path

root = Path(__file__).resolve().parent
for tag in sys.argv[1:]:
    d = root / tag
    rows = list(map(json.loads, (d / "path.jsonl").read_text().splitlines()))
    print(
        tag,
        len(rows),
        rows[-1]["t"],
        rows[-1]["color"],
        sum(x["n"][0] != x["n"][1] for x in rows),
        max(abs(v[3]) for x in rows for v in x["sparks"]),
    )
    stats = []
    frames = []
    for p in sorted(d.glob("Fire.*.png")):
        im = cv2.imdecode(np.frombuffer(p.read_bytes(), np.uint8), 1)
        assert im.shape == (720, 1280, 3)
        a = im[300:555, 430:820].astype(np.int16)
        frames.append(a)
        b, g, r = a.transpose(2, 0, 1)
        green = (g > r) & (g > 120)
        stats.append(
            [
                green.sum(),
                ((g > 220) & (g > r + 4)).sum(),
                ((g > 220) & (g > r - 5)).sum(),
                (g > 210).sum(),
                (r > 200).sum(),
                (g - r)[g > 120].max(initial=-255),
                np.mean(g),
                im[215:276, 565:713, 1].mean(),
                im[370:530, 870:1080, 1].mean(),
            ]
        )
    if not stats:
        continue
    a = np.array(stats)
    print("green, strong, near, yellow, red, maxdiff, G, pot, bg")
    for f in (np.min, np.median, np.max, np.argmax):
        print(f(a, axis=0).round(2))
    print("green by frame", a[:, 0].astype(int).tolist())
    print(
        "motion",
        np.percentile(
            np.abs(np.diff(np.array(frames), axis=0)).mean((1, 2, 3)), [0, 50, 100]
        ),
    )
    np.savetxt(root / (tag + ".csv"), a, delimiter=",", fmt="%.4f")
