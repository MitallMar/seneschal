"""Синхронно слева до, справа после. Один проход без зацикливания."""

from backup import work
import subprocess as sp
import sys

a, b, name = sys.argv[1:]


def label(title, x):
    return (
        "drawtext=fontfile='C\\:/Windows/Fonts/seguisb.ttf':text='"
        + title
        + "':fontsize=36:fontcolor=0xf5f2e7:x="
        + str(x)
        + ":y=18"
    )


filters = []
args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-n"]
for j, tag in enumerate([a, b]):
    args += ["-threads", "2", "-framerate", "30", "-i", str(work / tag / "%03d.png")]
    filters.append(
        f"[{j}:v]crop=2016:1112:8:0,scale=1280:706:flags=lanczos,setsar=1[v{j}]"
    )
filters.append(
    "[v0][v1]hstack,pad=2560:784:0:78:color=0x142522,"
    + label("Великий Лес   /   До", 36)
    + ","
    + label("После   /   Nanite  +  Preserve Area", 1316)
    + ",drawbox=x=1279:y=0:w=2:h=784:color=0x142522:t=fill,format=yuv420p[out]"
)
sp.run(
    args
    + [
        "-filter_complex_threads",
        "2",
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[out]",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "fast",
        "-crf",
        "15",
        "-frames:v",
        "135",
        "-movflags",
        "+faststart",
        str(work / (name + ".mp4")),
    ],
    check=True,
)
