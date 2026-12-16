import sys
from pathlib import Path
import cv2 as cv, numpy as np

for t in sys.argv[1:]:
    folder = Path("C:/Polyana/_work/Skin59_1612") / t / "hazel"
    for j in (65, 220, 375):
        paths = [folder / f"h{i}.png" for i in range(j, j + 90, 10)]
        ims = [cv.imread(str(path), 0) for path in paths]
        gray = ims[0]
        h, w = gray.shape
        gray = gray[h // 4 : h * 3 // 4, w // 4 : w * 3 // 4]
        pts = cv.goodFeaturesToTrack(gray, 600, 0.02, 10)
        flow = []
        for im in ims[1:]:
            b = im[h // 4 : h * 3 // 4, w // 4 : w * 3 // 4]
            p, s, err = cv.calcOpticalFlowPyrLK(
                gray, b, pts, None, winSize=(25, 25), maxLevel=3
            )
            back, ok, _ = cv.calcOpticalFlowPyrLK(
                b, gray, p, None, winSize=(25, 25), maxLevel=3
            )
            v = np.linalg.norm(p - pts, axis=2)[
                (s == 1) & (ok == 1) & (np.linalg.norm(back - pts, axis=2) < 1)
            ]
            flow.append([len(v), *np.percentile(v, [50, 90, 95])])
        print(t, j, np.round(np.median(flow, axis=0), 3))
