"""Две синхронные записи 30 кадров/с и повтор в половинном темпе."""

import subprocess, sys
from pathlib import Path

src, dst = sys.argv[1:3]
output = Path(sys.argv[3])
assert not output.exists()
cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-n"]
fx = []


def label(s, x, y, size=23):
    return f"drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='{s}':fontsize={size}:fontcolor=0xE6EBDA:x={x}:y={y}"


for i, name in enumerate(("Трава", "Берег", "Стоянка")):
    for j, d in enumerate((src, dst)):
        assert len(list(Path(d).glob(f"v{i}_*.png"))) == 60
        cmd += ["-threads", "2", "-framerate", "30", "-i", f"{d}/v{i}_%03d.png"]
        fx.append(f"[{2 * i + j}:v]scale=960:600:flags=lanczos,setsar=1[v{i}{j}]")
    title = (
        label("Все тени", 32, 20)
        + ","
        + label("Радиус теней " + str(int(dst[1:4])) + " м", 992, 20)
    )
    fx.append(
        f"[v{i}0][v{i}1]hstack=inputs=2,pad=1920:720:0:60:color=0x131B17,{title},"
        + label(name, 32, 678)
        + f"[s{i}]"
    )
fx.append("[s0][s1][s2]concat=n=3:v=1:a=0,split=2[fast][slow]")
fx.append("[slow]setpts=2*PTS,fps=30," + label("Повтор × 0,5", 1700, 678) + "[half]")
fx.append("[fast][half]concat=n=2:v=1:a=0,format=yuv420p[out]")
cmd += [
    "-filter_complex_threads",
    "3",
    "-filter_complex",
    ";".join(fx),
    "-map",
    "[out]",
    "-c:v",
    "libx264",
    "-threads",
    "4",
    "-crf",
    "15",
    "-preset",
    "veryfast",
    "-movflags",
    "+faststart",
    str(output),
]
subprocess.run(cmd, check=True)
