from pathlib import Path
import cv2 as cv, numpy as np, json

w = Path(__file__).parent
rows = json.loads((w / "film/data.json").read_text())
check = json.loads((w / "green/data.json").read_text())
print(len(rows), len(check))
print(
    "pair", max(np.max(abs(np.array(y["loc"]) - x["loc"])) for x, y in zip(rows, check))
)
print("tracking", max(np.max(abs(np.array(x["loc"]) - x["follow"])) for x in rows))
for k in ["elf", "chin", "hair", "lod", "eye", "jaw"]:
    print(k, np.min([x[k] for x in rows], 0), np.max([x[k] for x in rows], 0))
for group in ["walk", "rear", "elbow"]:
    a = np.array([r["loc"] for r in rows if r["name"].startswith(group)])

    def angle(x, y):
        return np.degrees(
            np.arccos(
                np.clip(
                    np.sum(x * y, 1)
                    / (np.linalg.norm(x, axis=1) * np.linalg.norm(y, axis=1)),
                    -1,
                    1,
                )
            )
        )

    for r in [
        angle(a[:, 1] - a[:, 0], a[:, 2] - a[:, 1]),
        angle(a[:, 1] - a[:, 0], a[:, 5] - a[:, 0]),
    ]:
        print(group, r.min(), r.max(), np.argmax(r))
    print("stride", np.ptp(a[:, 3, 1]))
extra = []
ctrl = []
for row in check:
    name = row["name"]
    b, g, r = cv.split(cv.imread(str(w / "green" / (name + ".png"))).astype(float))
    mask = ((g > r + 55) & (g > b + 55) & (g > 85)).astype("uint8")
    n, labels, stat, centres = cv.connectedComponentsWithStats(mask)
    sel = sorted(stat[1:].tolist(), key=lambda x: -x[-1])
    ctrl.append(sum(v[-1] for v in sel))
    if name.startswith("elbow"):
        sel = [v for v in sel if v[-1] < 550]
    else:
        sel = sel[2:]
    if sel:
        extra.append((sum(x[-1] for x in sel), name, sel[:3]))
print(
    "control",
    min(ctrl),
    max(ctrl),
    "extra",
    len(extra),
    sorted(extra, reverse=True)[:12],
)
