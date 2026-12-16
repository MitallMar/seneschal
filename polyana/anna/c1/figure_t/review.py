"""Assemble the unretouched comparison from the 4 target views and the Gaze_Anim run."""

import subprocess as sp
from pathlib import Path

w = Path("C:/Polyana/_work/Anna_T01/target")
base = Path("C:/Polyana/00/03_Codex")
dest = base / "Anna_C1/FigureT"
ff = ["ffmpeg", "-v", "error", "-n"]
args = []
filters = ""
for i, tag in enumerate(["front", "three", "profile", "rear"]):
    args += ["-i", w / "studio" / (tag + ".png")]
    filters += f"[{i}:v]crop=320:550:347:0[c{i}];"
sp.run(
    ff
    + args
    + [
        "-filter_complex",
        filters + "[c0][c1][c2][c3]hstack=inputs=4",
        "-frames:v",
        "1",
        dest / "T.png",
    ],
    check=True,
)
sp.run(
    ff
    + [
        "-framerate",
        "30",
        "-i",
        w / "final/gaze%03d.png",
        "-i",
        base / "Anna_Lips/02/Voice.wav",
        "-c:v",
        "libx264",
        "-crf",
        "14",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        dest / "Gaze.mp4",
    ],
    check=True,
)
sp.run(
    ["ffmpeg", "-v", "error", "-xerror", "-i", dest / "Gaze.mp4", "-f", "null", "-"],
    check=True,
)
sp.run(
    [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "stream=width,height,duration,nb_frames",
        dest / "Gaze.mp4",
    ],
    check=True,
)
