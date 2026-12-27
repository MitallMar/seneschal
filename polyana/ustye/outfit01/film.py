"""Same-camera review of the final kit, climb variants and the hand in a dedicated clip."""

import subprocess
import sys
from pathlib import Path

import numpy as np
from base import fresh, read, require
from shoot import capture, stage

ORDER = ("orc_m", "human_m", "human_f", "orc_f", "saive_m", "saive_f")


def encode(folders, path):
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-n"]
    for folder in folders:
        cmd += ["-framerate", "30", "-i", str(folder / "v%04d.png")]
    if len(folders) > 1:
        cmd += ["-filter_complex", f"hstack=inputs={len(folders)}"]
    cmd += [
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        path,
    ]
    subprocess.run(cmd, check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", path, "-f", "null", "-"], check=True)
    n = int(
        subprocess.check_output(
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
                path,
            ]
        )
    )
    require(all(n == len(read(d / "requests.json")) for d in folders), "lost movie frames")
    print("MOVIE_OK", path.name, n, flush=True)


def showcase(room, output):
    requests = []

    def add(clip, frames, az0, az1, el, size, title, **extra):
        for i, f in enumerate(frames):
            a = az0 + (az1 - az0) * i / (len(frames) - 1)
            requests.append(
                dict(
                    id=f"v{len(requests):04d}",
                    title=title,
                    clip=clip,
                    frame=float(f),
                    angle=a,
                    elevation=el,
                    size=size,
                    **extra,
                )
            )

    add("Watch", np.linspace(0, 160, 161), -54, 18, 8, 2.52, "ДОЗОРНЫЙ ПЕРЕВАЛА    /    «Свод» C")
    add("Grasp", np.linspace(0, 120, 145), -26, -8, 6, 0.46, "ХВАТ    /    смыкание и раскрытие")
    add("Walk", np.arange(82), -34, -78, 9, 2.60, "ПОХОД    /    руки свободны")
    add("Walk", np.arange(83), 121, 163, 10, 2.60, "ПОХОД    /    щит и молот на ранце")
    add(
        "Turn",
        np.arange(0, 145, 1.5),
        -15,
        33,
        12,
        2.60,
        "ПОВОРОТ    /    без плаща",
        hide=["EQ18"],
    )
    add(
        "Bend",
        np.arange(0, 121, 1.5),
        -48,
        -27,
        8,
        2.54,
        "СГИБ    /    без ранца и плаща",
        hide=["EQ18", "E21", "Harness", "E11", "E31"],
    )
    add("Block", np.linspace(0, 72, 83), 26, -19, 10, 2.86, "БЛОК    /    проверка подвижности")
    add("Climb", np.linspace(0, 38, 116), -72, -72, 13, 3.54, "УСТУП    /    сохранённое движение")
    add(
        "ClimbGear",
        np.linspace(0, 38, 116),
        -72,
        -72,
        13,
        3.54,
        "УСТУП    /    проба с нагрудником",
    )
    capture(room, output / "reel", requests, "1440x900")
    encode([output / "reel"], output / "motion.mp4")


def compare(room, output):
    reports = []
    for clip, label in [("Climb", "СОХРАНЁННЫЙ ПОДЪЁМ"), ("ClimbGear", "ПРОБА С ДОСПЕХОМ")]:
        rows = []
        for az, el, size, low, frames, context in [
            (-64, 13, 3.28, False, np.linspace(0, 38, 132), "профиль"),
            (
                43,
                18,
                2.93,
                False,
                np.r_[np.linspace(5, 17, 75), [17] * 28, np.linspace(17, 26, 54)],
                "опора",
            ),
            (-42, 49, 18.36, True, np.linspace(0, 38, 122), "около 100 пикселей"),
        ]:
            for f in frames:
                rows.append(
                    dict(
                        id=f"v{len(rows):04d}",
                        clip=clip,
                        angle=az,
                        elevation=el,
                        low=low,
                        size=size,
                        frame=float(f),
                        title=label
                        + "   /   "
                        + context
                        + "   ·   "
                        + str(round(float(f), 1)).replace(".", ","),
                    )
                )
        capture(room, output / clip, rows, "992x900")
        reports.append(read(output / clip / "observations.json"))
    for k, row in reports[0].items():
        other = reports[1][k]
        require(
            row["size"] == other["size"]
            and row["time"] == other["time"]
            and row["view"] == other["view"],
            "camera mismatch",
        )
    encode([output / "Climb", output / "ClimbGear"], output / "climb.mp4")


def shots(room, output):
    rows = []
    for i, name in enumerate(ORDER):
        for low in (False, True):
            for key, clip, f, az, sz in [
                ("watch", "Watch", 17, -21, 2.48),
                ("walk", "Walk", 21, 137, 2.59),
                ("climb", "Climb", 17, -67, 3.2),
                ("hand", "Grasp", 52, -24, 0.49),
            ]:
                rows.append(
                    dict(
                        id=name + "_" + key + ("_low" if low else ""),
                        person=i,
                        low=low,
                        angle=az,
                        size=sz,
                        clip=clip,
                        frame=f,
                    )
                )
    for k, clip, f, v in [
        ("grip", "Grasp", 60, 0),
        ("open", "Grasp", 0, 0),
        ("arm", "Climb", 17, 3),
        ("stance", "Watch", 44, 0),
        ("over", "ClimbGear", 17, 0),
        ("side", "Climb", 17, 0),
        ("back", "Walk", 12, 1),
        ("bend", "Bend", 60, 0),
        ("block", "Block", 29, 0),
        ("turn", "Turn", 64, 0),
    ]:
        row = dict(
            id=k,
            clip=clip,
            frame=f,
            view=v,
            bake=k in ["grip", "open", "arm", "stance", "over", "turn"],
        )
        if k in ["over", "side"]:
            row.update(angle=-65, elevation=15)
        rows.append(row)
    for k, clip in enumerate(["Climb", "ClimbGear"]):
        for f in [12, 17, 21]:
            for hide in ([], ["EQ18"]):
                rows.append(
                    dict(
                        id=f"field{k}_{f}_{len(hide)}",
                        clip=clip,
                        low=True,
                        frame=f,
                        view=5,
                        size=18.36,
                        hide=hide,
                    )
                )
    capture(room, output / "frames", rows, "1440x900")


if __name__ == "__main__":
    w = Path(sys.argv[1])
    output = fresh(Path(sys.argv[2]))
    room = fresh(output / "room")
    stage(room, [w / (name + "19") for name in ORDER])
    for key in sys.argv[3:]:
        {"show": showcase, "pair": compare, "shots": shots}[key](room, output)
