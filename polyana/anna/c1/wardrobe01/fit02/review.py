"""Run in the Fit01 lab. The comparison uses the original UE frames."""

from pathlib import Path
import hashlib
import json
import shutil
import subprocess as sp
import sys
import numpy as np
from PIL import Image

out = Path(sys.argv[1])
a, b = [Path(p) for p in ("v10", "weave02")]
rows = json.loads((a / "data.json").read_text())
assert len(rows) == 301 and rows == json.loads((b / "data.json").read_text())
for row in rows:
    with Image.open(b / (row["name"] + ".png")) as im:
        assert im.size == (1014, 550)
        im.load()

qa = Path("Copy/Saved/ChinQA")
bins = sorted(qa.glob("weave02_*.bin"))
assert len(bins) in (0, 297)
for p in bins:
    other = qa / p.name.replace("weave02_", "v10_")
    assert (
        hashlib.sha256(p.read_bytes()).digest()
        == hashlib.sha256(other.read_bytes()).digest()
    )
print("Matched 301 frames and", len(bins), "geometry files")
for i, (x, y) in enumerate(
    [(430, 457), (434, 430), (430, 412), (422, 412), (412, 421)], 20
):
    values = []
    for root in (a, b):
        with Image.open(root / f"hand{i:03}.png") as im:
            area = np.asarray(im)[y - 3 : y + 4, x - 3 : x + 4, :3].astype(int)
            values.append(
                [int(area[:, :, 0].max()), int((area[:, :, 0] - area[:, :, 1]).max())]
            )
    assert values[1][0] < values[0][0]
    print(i, values)
for name in ("Run.png", "Compare.mp4", "Motion.mp4"):
    assert not (out / name).exists()
shutil.copyfile(b / "hand022.png", out / "Run.png")
ff = ["ffmpeg", "-v", "error", "-n"]
codec = [
    "-c:v",
    "libx264",
    "-preset",
    "fast",
    "-crf",
    "13",
    "-pix_fmt",
    "yuv420p",
    "-movflags",
    "+faststart",
]
args = []
for r in (a, b):
    args += ["-framerate", "30", "-i", str(r / "hand%03d.png")]
compare = (
    "[0:v]crop=342:250:282:284[left];[1:v]crop=342:250:282:284[right];"
    "[left][right]hstack,scale=1368:500:flags=lanczos,"
    "loop=loop=2:size=53:start=0,setpts=N/(15*TB),fps=30,trim=end_frame=318[v]"
)
sp.run(
    ff
    + args
    + ["-filter_complex", compare, "-map", "[v]"]
    + codec
    + [out / "Compare.mp4"],
    check=True,
)
args = []
graph = ""
for i, tag in enumerate(["walk", "run", "rear", "jog", "hand"]):
    args += ["-framerate", "30", "-i", str(b / (tag + "%03d.png"))]
    count = 45 if tag in ("walk", "rear") else 53
    graph += f"[{i}:v]loop=loop=1:size={count}:start=0,setpts=N/(30*TB)[v{i}];"
graph += "[v0][v1][v2][v3][v4]concat=n=5:v=1:a=0[v]"
sp.run(
    ff
    + args
    + ["-filter_complex", graph, "-map", "[v]"]
    + codec
    + [out / "Motion.mp4"],
    check=True,
)
for name in ("Compare", "Motion"):
    movie = out / (name + ".mp4")
    sp.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", movie, "-f", "null", "-"], check=True
    )
    print(
        name,
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=width,height,nb_frames,duration",
                movie,
            ]
        ).decode(),
    )
