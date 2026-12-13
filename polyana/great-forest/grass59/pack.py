"""Две пары по 4 секунды, исходник всегда слева. Строго кадры 90–149 и 210–269."""

from prepare import work
import subprocess as sp
import json

modes = ["Base", "Nano", "Area"]
for m in modes:
    d = work / ("movie3" + m)
    frames = json.loads((d / "frames.json").read_text())
    for i in [*range(90, 150), *range(210, 270)]:
        assert abs(frames[i][1] - (i + 3) / 30) < 1e-4 and frames[i][-2:] == [1355, 742]
        assert (d / ("%03d.png" % i)).stat().st_size > 50000


def label(text, x):
    return (
        "drawtext=fontfile='C\\:/Windows/Fonts/seguisb.ttf':text='"
        + text
        + "':fontsize=32:fontcolor=0xf6f6ec:x="
        + str(x)
        + ":y=16"
    )


args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-n"]
filters = []
for j, (m, title) in enumerate(
    [("Nano", "Nanite"), ("Area", "Nanite  +  Preserve Area")]
):
    for k, index in enumerate([90, 210]):
        part = 2 * j + k
        for offset, mode in enumerate(("Base", m)):
            ii = part * 2 + offset
            args += [
                "-framerate",
                "30",
                "-start_number",
                str(index),
                "-i",
                str(work / ("movie3" + mode) / "%03d.png"),
            ]
            filters.append(
                f"[{ii}:v]trim=end_frame=60,setpts=PTS-STARTPTS,crop=1312:738:22:2,scale=960:540:flags=lanczos,setsar=1[v{ii}]"
            )
        filters.append(
            f"[v{2 * part}][v{2 * part + 1}]hstack,pad=1920:608:0:68:color=0x142522,"
            + label("Исходная трава", 28)
            + ","
            + label(title, 988)
            + ",drawbox=x=959:y=0:w=2:h=608:color=0x142522:t=fill"
            + f"[p{part}]"
        )
filters.append("[p0][p1][p2][p3]concat=n=4:v=1:a=0,format=yuv420p[out]")
sp.run(
    args
    + [
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[out]",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "15",
        "-movflags",
        "+faststart",
        str(work / "Grass.mp4"),
    ],
    check=True,
)
