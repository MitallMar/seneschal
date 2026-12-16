from pathlib import Path
import subprocess as sp
import sys

d = Path(__file__).resolve().parent


def render(name, sources, filters):
    path = d / (name + ".mp4")
    args = ["ffmpeg", "-loglevel", "error", "-n"]
    for src in sources:
        args += ["-framerate", "30", "-i", str(d / src / "Fire.%04d.png")]
    args += [
        "-filter_complex",
        filters + "scale=out_color_matrix=bt709,format=yuv420p[out]",
        "-map",
        "[out]",
        "-frames:v",
        "112",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "14",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
        str(path),
    ]
    sp.run(args, cwd="C:/Windows/Fonts", check=True)
    stats = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-select_streams",
            "v",
            "-show_entries",
            "stream=nb_read_frames,r_frame_rate",
            "-of",
            "csv=p=0",
            str(path),
        ]
    ).strip()
    print(name, stats)
    assert stats == b"30/1,112"


if sys.argv[1:] == ["Calm"]:
    render("Calm", ["Calm"], "[0:v]")
    render(
        "Compare",
        [d.parent / "Slow", "Calm"],
        "[0:v]crop=800:720:240:0[a];[1:v]crop=800:720:240:0[b];[a][b]hstack=inputs=2,pad=1600:784:0:64:color=0x1B1917,"
        "drawtext=fontfile=segoeuib.ttf:fontsize=26:fontcolor=0xF5E9D4:x=26:y=20:text='Предыдущая проба    × 0,625',"
        "drawtext=fontfile=segoeuib.ttf:fontsize=26:fontcolor=0xF5E9D4:x=826:y=20:text='Новая проба    × 0,55',",
    )
else:
    for name in ["Normal", "Slow"]:
        render(name, [name], "[0:v]")
    render(
        "Compare",
        ["Normal", "Slow"],
        "[0:v]crop=800:720:240:0[a];[1:v]crop=800:720:240:0[b];[a][b]hstack=inputs=2,pad=1600:784:0:64:color=0x1B1917,"
        "drawtext=fontfile=segoeuib.ttf:fontsize=26:fontcolor=0xF5E9D4:x=26:y=20:text='Сейчас    × 1,0',"
        "drawtext=fontfile=segoeuib.ttf:fontsize=26:fontcolor=0xF5E9D4:x=826:y=20:text='Медленнее    × 0,625',",
    )
