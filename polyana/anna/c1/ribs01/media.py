"""Matched UE turntable views with labels, using FFmpeg."""

from pathlib import Path
import subprocess as sp

w = Path("C:/Polyana/_work/Anna_Ribs01")
out = Path("C:/Polyana/00/03_Codex/Anna_C1/Ribs01")


def comparison(file, tags, width):
    args = []
    graphs = []
    for i, (tag, view) in enumerate(tags):
        src = w / ("target/final" if tag == "W" else "look2") / (tag + view + ".png")
        args.extend(["-i", src])
        colour = {"T": "b9c9d6", "V": "f0cc92", "W": "95e2ce"}[tag]
        graphs.append(
            f"[{i}:v]crop={width}:550:{507 - width // 2}:0,pad={width}:594:0:44:color=0x14202b,drawtext=fontfile=segoeuib.ttf:text={tag}:fontsize=23:x=(w-text_w)/2:y=11:fontcolor=0x{colour}[p{i}]"
        )
    labels = "".join(f"[p{i}]" for i in range(len(tags)))
    graphs.append(labels + f"hstack=inputs={len(tags)}")
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-n",
            *args,
            "-filter_complex",
            ";".join(graphs),
            "-frames:v",
            "1",
            out / (file + ".png"),
        ],
        check=True,
        cwd="C:/Windows/Fonts",
    )


for view, width in [
    ("front", 326),
    ("three", 320),
    ("side", 292),
    ("torso", 424),
    ("angle", 408),
    ("line", 360),
    ("back", 396),
    ("rear", 326),
]:
    comparison(view, [(tag, view) for tag in "TVW"], width)
comparison("Compare", [(tag, view) for view in ("front", "three") for tag in "TW"], 322)
