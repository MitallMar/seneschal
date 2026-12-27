"""Synchronize, hold the diagnostic poses and validate the decoded MP4."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

from show import HERE, fresh, read, require, save, sha, verify


def encode(src, dest):
    rows = read(src / "plan.json")
    verify(src, rows)
    fresh(dest)
    times = []
    holds = {
        ("full", 0): 12,
        ("full", 38): 15,
        ("pelvis", 21): 48,
        ("pelvis", 34): 12,
        ("wrist", 17): 54,
        ("wrist", 21.5): 36,
        ("wrist", 25): 12,
    }
    annotations = {}
    keys = {
        ("full", 0): "Весь подъём",
        ("pelvis", 3): "Траектория таза",
        ("pelvis", 21): "Таз · 21",
        ("wrist", 8): "Левая кисть",
        ("wrist", 17): "Опора · 17",
        ("wrist", 21.5): "Отрыв · 21,5",
    }
    for r in rows:
        k = r["mode"], r["frame"]
        if k in keys:
            annotations[keys[k]] = len(times)
        times.extend([r["id"]] * (1 + holds.get(k, 0)))
    # Packet copies for holds. Both input streams get exactly the same timeline.
    input_dir = fresh(src.parent / "sequence")
    for frame, idx in enumerate(times):
        for side in [0, 1]:
            f = src / f"{side}_{idx:04d}.png"
            require(f.stat().st_size > 10000, "missing image")
            ref = input_dir / f"{side}_{frame:04d}.png"
            shutil.copyfile(f, ref)
            require(sha(f) == sha(ref), "different frame")
    movie = dest / "climb.mp4"
    cmd = ["ffmpeg", "-v", "error", "-n"]
    for side in [0, 1]:
        cmd += ["-framerate", "30", "-i", input_dir / f"{side}_%04d.png"]
    cmd += [
        "-filter_complex",
        "[0:v][1:v]hstack=inputs=2",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-threads",
        "5",
        "-crf",
        "15",
        "-g",
        "15",
        "-movflags",
        "+faststart",
        movie,
    ]
    subprocess.run(cmd, check=True)
    data = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", movie]
        )
    )["streams"][0]
    require(
        int(data["nb_read_frames"]) == len(times)
        and data["width"] == 1920
        and data["height"] == 1080,
        "decode failed",
    )
    for name, key in [
        ("pelvis", ("pelvis", 21)),
        ("hand", ("wrist", 17)),
        ("release", ("wrist", 21.5)),
    ]:
        idx = times[annotations[keys[key]]]
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-n",
                "-i",
                src / f"0_{idx:04d}.png",
                "-i",
                src / f"1_{idx:04d}.png",
                "-filter_complex",
                "hstack",
                "-frames:v",
                "1",
                dest / (name + ".png"),
            ],
            check=True,
        )
    summary = {
        "frames": len(times),
        "seconds": len(times) / 30,
        "peaks": annotations,
        "sha256": sha(movie),
    }
    save(dest / "cuts.json", summary)
    (dest / "cuts.js").write_text(
        "const frames=" + json.dumps(times) + ",points=" + json.dumps(annotations) + ";",
        encoding="utf-8",
    )
    (dest / "index.html").write_bytes((HERE / "index.html").read_bytes())
    print(summary)


if __name__ == "__main__":
    encode(Path(sys.argv[1]), Path(sys.argv[2]))
