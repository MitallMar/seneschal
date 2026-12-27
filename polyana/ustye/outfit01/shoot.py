"""Portable offline fitting room. Run only on a fresh output directory."""

import argparse
import shutil
import subprocess
from pathlib import Path

from base import HERE, fresh, read, require, save
from equipment.review import GODOT

TITLES = {
    "orc_m": "Орк · мужчина",
    "orc_f": "Орк · женщина",
    "human_m": "Человек · мужчина",
    "human_f": "Человек · женщина",
    "saive_m": "Сайвэ · мужчина",
    "saive_f": "Сайвэ · женщина",
}


def stage(root, folders, relative=False):
    for f in ("stage.gd", "project.godot"):
        shutil.copyfile(HERE / f, root / f)
    cast = []
    for folder in folders:
        record = read(folder / "fit.json")
        paths = {
            k: (
                "res://" + (folder.relative_to(root) / (k + ".glb")).as_posix()
                if relative
                else (folder / (k + ".glb")).absolute().as_posix()
            )
            for k in ("detail", "lod")
        }
        cast.append(dict(name=TITLES[record["key"]], **paths))
    save(root / "cast.json", cast)


def capture(room, out, rows, size="1440x900"):
    require(
        (GODOT.parent / "_sc_").is_file() and len(set(row["id"] for row in rows)) == len(rows),
        "capture setup",
    )
    save(fresh(out) / "requests.json", rows)
    cmd = [
        GODOT,
        "--audio-driver",
        "Dummy",
        "--windowed",
        "--resolution",
        size,
        "--position",
        "-32000,-32000",
        "--disable-vsync",
        "--path",
        room.resolve(),
        "--script",
        "res://stage.gd",
        "--quit-after",
        "20000",
        "--",
        out.resolve(),
    ]
    with (out / "godot.log").open("xb") as file:
        p = subprocess.run(
            cmd,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=1200,
            stdout=file,
            stderr=subprocess.STDOUT,
        )
    log = (out / "godot.log").read_text("utf8", errors="replace")
    require(
        p.returncode == 0 and "OUTFIT_OK " + str(len(rows)) in log and "ERROR:" not in log,
        log[-1100:],
    )
    require(set(read(out / "observations.json")) == {r["id"] for r in rows}, "incomplete output")
    print("CAPTURE", len(rows), out)


def preview():
    return [
        dict(id="front", clip="Bend", angle=0),
        dict(id="hero", frame=9),
        dict(id="back", clip="Walk", view=1),
        dict(id="head", view=2, clip="Bend", angle=38),
        dict(id="walk", clip="Walk", frame=18, angle=52),
        dict(id="climb", clip="Climb", frame=17, angle=99),
        dict(id="attack", frame=48, angle=19),
        dict(id="side", clip="Bend", angle=90),
        dict(id="cape", clip="Walk", frame=10, hide=["E11", "E31", "Harness", "E21"], angle=174),
        dict(id="block", clip="Block", frame=26, angle=38),
        dict(id="low", clip="Walk", angle=-36, low=True),
        dict(id="game", clip="Climb", frame=17, view=5, low=True),
    ]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    stage(fresh(a.out), [a.folder])
    capture(a.out, a.out / "images", preview())
