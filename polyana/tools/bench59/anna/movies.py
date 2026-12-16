from pathlib import Path
import subprocess as sp
import sys

w = Path(__file__).resolve().parent


def label(text, x, y, size, when=None, color="white", bold=False):
    font = "arialbd" if bold else "arial"
    return (
        f"drawtext=fontfile='C\\:/Windows/Fonts/{font}.ttf':text='{text}':x={x}:y={y}:fontsize={size}:fontcolor={color}"
        + (f":enable='between(n,{when[0]},{when[1]})'" if when else "")
    )


def render(walk):
    folders = ["stride/final"] if walk else ["test/side", "test/front"]
    args = ["ffmpeg", "-v", "error", "-n"]
    for folder in folders:
        args += ["-framerate", "30", "-i", folder + "/f%04d.png"]
    graph = (
        "[0:v]scale=1600:1000"
        if walk
        else "[0:v]crop=1024:1280[a];[1:v]crop=1024:1280[b];[a][b]hstack,scale=1600:1000"
    )
    layers = [
        graph,
        "pad=1600:1100:0:100:0x101c25",
        "drawbox=x=40:y=28:w=5:h=44:color=0x75dfcd:t=fill",
        label("АННА    /    04", 68, 34, 32, color="0x75dfcd", bold=True),
        label(
            "Шаг вдоль дорожки    ·    разметка через 1 м"
            if walk
            else "Переходы на месте    ·    исходные клипы",
            350,
            35,
            30,
            color="0xdfe9ee",
        ),
    ]
    cues = (
        [
            (0, 29, "Покой"),
            (30, 43, "Начало движения"),
            (44, 134, "3,24 км/ч"),
            (135, 148, "Ускорение"),
            (149, 311, "4,32 км/ч"),
            (312, 330, "Замедление"),
            (331, 356, "Покой"),
        ]
        if walk
        else [
            (i * 60, i * 60 + 59, v)
            for i, v in enumerate(["Покой", "Ходьба", "Лёгкий бег", "Ходьба", "Покой"])
        ]
    )
    for start, end, title in cues:
        layers.append(label(title, "w-tw-48", 32, 36, (start, end), bold=True))
    out = "Anna_walk_432.mp4" if walk else "Anna_states.mp4"
    sp.run(
        args
        + [
            "-filter_complex",
            ",".join(layers),
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "6",
            "-crf",
            "16",
            "-preset",
            "fast",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            out,
        ],
        cwd=w,
        check=True,
    )
    count = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=nb_frames",
            "-of",
            "csv=p=0",
            out,
        ],
        cwd=w,
    )
    assert int(count) == cues[-1][1] + 1


if __name__ == "__main__":
    for key in sys.argv[1:] or ["states", "walk"]:
        assert key in ("states", "walk")
        render(key == "walk")
