import numpy as np, cv2, json, sys
from pathlib import Path

for name in sys.argv[1:]:
    p = Path(name)
    meta = json.loads((p / "render.json").read_text())
    low = meta["seq"].endswith("Wide")
    ims = sorted(p.glob("Water.*.png"))
    a = []
    last = None
    for f in ims:
        y = cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2GRAY)
        wet = y[349:450, 850:1220] if low else y[50:365, 860:1160]
        ref = y[40:280, 370:504] if low else y[90:365, 50:440]
        delta = np.abs(wet.astype(float) - last) if last is not None else wet * 0.0
        a.append(
            [
                y.mean(),
                ref.mean(),
                wet.mean(),
                (wet >= 240).sum(),
                (wet >= 180).sum(),
                wet.max(),
                delta.mean(),
                (delta >= 40).sum(),
            ]
        )
        last = wet
    a = np.array(a)
    print(
        name,
        len(a),
        "median",
        np.round(np.median(a[1:], 0), 2),
        "range",
        np.round(np.ptp(a, 0)[:3], 2),
        "start/end",
        np.round(a[[0, -1], :2].flatten(), 2),
    )
