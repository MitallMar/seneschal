import sys, json, csv, datetime
from pathlib import Path
import cv2 as cv, numpy as np

w = Path(__file__).parent
read = lambda p: json.loads(p.read_text())
mem = []
for line in (w / "gpu.csv").read_text().splitlines():
    try:
        stamp, mb, gpu = line.split(",")
        mem.append(
            (
                datetime.datetime.strptime(stamp, "%Y/%m/%d %H:%M:%S.%f").timestamp(),
                int(mb.split()[0]),
            )
        )
    except ValueError:
        pass


def memory(a, b):
    v = [n for t, n in mem if a <= t <= b]
    return (len(v), np.median(v), max(v)) if v else None


def flight(t):
    rows = [
        json.loads(line)
        for line in (w / t / "film/path.jsonl").read_text().splitlines()
    ]
    data = list({r[1]: r for r in rows}.values())
    return data


for t in sys.argv[1:]:
    f = w / t
    shots = Path("C:/Polyana/_work/Skin59_1612") / t
    print(t)
    if (f / "film/done").exists():
        r = flight(t)
        a = flight("A")
        print(
            "flight",
            len(r),
            memory(r[-1366][0], r[-3][0]),
            np.max(
                np.abs(
                    np.array([x[2] for x in r[-1366:-2]])
                    - np.array([x[2] for x in a[-1366:-2]])
                ),
                axis=0,
            ),
        )
    if (f / "pie/rows.json").exists():
        r = read(f / "pie/rows.json")
        print("pie", len(r), set(tuple(x[3]) for x in r), memory(r[66][1], r[-1][1]))
        a = read(w / "A/pie/rows.json")
        print(
            "route max error",
            np.max(
                np.abs(
                    np.array([x[2] for x in r[65:]]) - np.array([x[2] for x in a[65:]])
                ),
                axis=0,
            ),
        )
        for file in sorted(f.glob("Profile*.csv")):
            v = [
                float(x["GPUTime"])
                for x in csv.DictReader(open(file, encoding="utf-8-sig"))
                if (x.get("GPUTime") or "").replace(".", "").isdigit()
            ]
            print(file.name, len(v), np.round(np.percentile(v, [50, 95]), 2))
    if (f / "pose/rows.json").exists():
        r = read(f / "pose/rows.json")
        print(
            "jump",
            np.ptp([x[3] for x in r]),
            np.round(
                np.linalg.norm(np.array([x[4:] for x in r]) - r[60][4:], axis=2).max(
                    axis=0
                ),
                2,
            ),
        )

        def gray(i):
            return cv.imread(str(shots / f"pose/p{i}.png"), 0)

        im = gray(186)
        for x, y, X, Y in [
            (145, 300, 450, 890),
            (1640, 190, 1980, 750),
            (925, 480, 1005, 1150),
        ]:
            src = im[y:Y, x:X]
            pts = cv.goodFeaturesToTrack(src, 150, 0.02, 8)
            out = []
            for i in range(192, 289, 6):
                dst = gray(i)[y:Y, x:X]
                p, s, err = cv.calcOpticalFlowPyrLK(
                    src, dst, pts, None, winSize=(25, 25), maxLevel=2
                )
                v = np.linalg.norm(p - pts, axis=2)[(s == 1) & (err < 24)]
                if len(v):
                    out.append(np.percentile(v, 90))
            print(x, len(pts), len(out), np.round(np.median(out), 3))
