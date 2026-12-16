from pathlib import Path
import cv2, numpy as np, sys, csv

base = Path("C:/Polyana/_work/Skin59_1612")
w = Path(__file__).parent
for t in sys.argv[1:]:
    f = w / t
    print(t)
    for i, file in enumerate(sorted(f.glob("Profile*.csv"))[:4]):
        rows = list(csv.DictReader(open(file, encoding="utf-8-sig")))[:96]
        val = [
            np.median([float(x[k]) for x in rows])
            for k in ("GPUTime", "RHI/DrawCalls", "RHI/PrimitivesDrawn")
        ]
        dif = []
        for j in (170, 180, 190, 200):

            def read(k):
                im = cv2.imread(str(base / k / "pie" / f"v{i}_{j}.png"))
                assert im.shape == (1280, 2046, 3)
                return cv2.resize(im, (256, 160), interpolation=cv2.INTER_AREA)

            dif.append(cv2.absdiff(read("A"), read(t)).mean())
        print(i, np.round(val, 2), round(np.median(dif), 2))
