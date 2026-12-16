from pathlib import Path
import cv2 as cv, numpy as np, json

w = Path(__file__).parent


def read(n):
    return json.loads((w / n / "data.json").read_text())


ref = read("film")
for path in ["green", "cutgreen", "result"]:
    p = read(path)
    assert len(p) == len(ref) == 147
    assert all(
        a["loc"] == b["loc"] == b["follow"]
        and a["cam"] == b["cam"]
        and b["name"] == a["name"]
        and a["elf"] == a["chin"] == b["elf"] == b["chin"] == 1
        and a["hair"] == b["hair"] == 5
        for a, b in zip(ref, p)
    )


def mask(q, n):
    b, g, r = cv.split(cv.imread(str(w / q / (n + ".png"))).astype("int16"))
    return (g > r + 55) & (g > b + 55) & (g > 85)


for tag in ["front", "walk", "rear", "elbow"]:
    data = []
    for r in ref:
        n = r["name"]
        if not n.startswith(tag):
            continue
        a = mask("green", n)
        b = mask("cutgreen", n)
        d = a & ~cv.dilate(b.astype("uint8"), np.ones((5, 5), "uint8")).astype(bool)
        data.append((int(d.sum()), n, int(b.sum())))
    print(tag, len(data), sum(v[0] > 9 for v in data), sorted(data, reverse=True)[:3])
for tag, x, y, X, Y in [
    ("rear007", 540, 150, 567, 199),
    ("elbow022", 618, 280, 650, 330),
    ("elbow050", 490, 470, 555, 550),
]:
    print(tag, [mask(q, tag)[y:Y, x:X].sum() for q in ["green", "cutgreen"]])
