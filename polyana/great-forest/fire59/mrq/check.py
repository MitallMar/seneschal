"""Audit comparable takes from lossless frames and PIE records."""

import sys, json
import numpy as np
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent
for name in sys.argv[1:]:
    d = root / name
    assert (d / "done").exists() and not (d / "error.txt").exists()
    s = json.loads((d / "render.json").read_text())
    assert s["cv"] == [1, -1, 1] and s["gm"] == "MoviePipelineGameMode"
    assert s["data"]["GF_WindTrees"][:3] == [200, 200, 200]
    assert s["data"]["GF_StaticTrees"][:3] == [583, 583, 583]
    assert [s["data"]["Far_Forest_" + str(i)][0] for i in range(1, 5)] == [
        1226,
        124915,
        153275,
        156011,
    ]
    rows = list(map(json.loads, (d / "path.jsonl").read_text().splitlines()))
    assert all(
        x["light"] == (name != "Dark")
        and x["fl"]
        and x["hidden"]
        and x["n"][0] == x["n"][1]
        for x in rows
    )
    cameras = set((tuple(x["cam"]), x["rot"], x["fov"]) for x in rows)
    colors = set(tuple(round(v, 3) for v in x["color"]) for x in rows)
    green = []
    white = []
    for i in range(45):
        with Image.open(d / f"Fire.{i:04}.png") as im:
            assert im.size == (1280, 720)
            a = np.asarray(im.convert("RGB"), dtype=np.int16)[300:555, 430:820]
        r, g, b = a.transpose(2, 0, 1)
        green.append(int(((g > 120) & (g > r)).sum()))
        white.append(int((a.min(axis=2) >= 245).sum()))
    print(
        name,
        len(cameras),
        colors,
        "green frames/total/max",
        np.count_nonzero(green),
        sum(green),
        max(green),
        "white mean/max",
        round(np.mean(white)),
        max(white),
    )
    if name in ("Control", "ControlB", "Final", "FinalB"):
        print(cameras)
