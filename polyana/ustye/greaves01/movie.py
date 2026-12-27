"""One side-by-side pass per actor, same phase and camera setting for both sets."""

import json
import subprocess
import sys
from pathlib import Path

from room import TITLES, capture, fresh, require, save, shot


def film(stage, out, file):
    jobs = [
        ("Walk", 0, 82, "Шаг"),
        ("Block", 4, 72, "Блок"),
        ("Climb", 4, 38, "Уступ"),
        ("Walk", 1, 82, "Шаг"),
        ("Block", 4, 72, "Блок"),
        ("Climb", 4, 38, "Уступ"),
    ]
    fresh(out)
    for mode in [0, 1]:
        requests = []
        for i, (clip, v, count, label) in enumerate(jobs):
            for frame in range(count + 1):
                row = shot(i, v, clip, frame, bool(mode))
                row.update(
                    id=f"v{len(requests):04d}",
                    title=list(TITLES.values())[i]
                    + "   /   "
                    + label
                    + "   /   "
                    + ("В сапогах" if mode else "Босиком"),
                )
                requests.append(row)
        capture(stage, out / str(mode), requests)
    cmd = ["ffmpeg", "-v", "error", "-n"]
    for k in ("0", "1"):
        cmd += ["-framerate", "20", "-i", out / k / "v%04d.png"]
    cmd += [
        "-filter_complex",
        "[0:v]crop=892:800:194:0[a];[1:v]crop=892:800:194:0[b];[a][b]hstack=inputs=2,drawbox=x=891:y=0:w=2:h=800:color=0x9F8760:t=fill",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        file,
    ]
    subprocess.run(cmd, check=True)
    stream = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", file]
        )
    )["streams"][0]
    require(int(stream["nb_read_frames"]) == len(requests), "frame loss")
    save(out / "movie.json", stream)
    print("MOVIE_OK", len(requests), stream["duration"])


if __name__ == "__main__":
    film(*map(Path, sys.argv[1:]))
