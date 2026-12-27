"""Make a self-contained offline Godot fitting room and reproducible shooting lists."""

import argparse
import shutil
import subprocess
from pathlib import Path

import numpy as np
from base import HERE, Body, fresh, legs, read, require, save, sha
from equipment.review import GODOT

TITLES = {
    "human_m": "Человек · мужчина",
    "human_f": "Человек · женщина",
    "orc_m": "Орк · мужчина",
    "orc_f": "Орк · женщина",
    "saive_m": "Сайвэ · мужчина",
    "saive_f": "Сайвэ · женщина",
}


def copy(src, dest):
    require(not dest.exists(), "already exists")
    shutil.copyfile(src, dest)
    require(sha(src) == sha(dest), "copy differed")


def install(w, root, suits, poses):
    fresh(root)
    cast = []
    for name, title in TITLES.items():
        src = w / "input" / name
        model = suits / name
        posed = poses / name
        d = fresh(root / name)
        b = Body(src)
        copy(src / "body.glb", d / "body.glb")
        copy(src / "bind.json", d / "bind.json")
        copy(model / "boots.glb", d / "boots.glb")
        for kit in ["bare", "boot"]:
            copy(posed / kit / "body.glb", d / (kit + "_motion.glb"))
            fresh(d / kit)
            for k in ("steel.glb", "steel_lod.glb"):
                copy(model / kit / "coat" / k, d / kit / k)
            copy(model / kit / "recipe.json", d / kit / "recipe.json")
        centres = {}
        for clip in b.g.clips:
            t = np.arange(2 * round(b.g.duration(clip) * 60) + 1) / 120
            pts = b.g.pose(clip, t)[:, b.g.names["Pelvis"], :3, 3]
            centres[clip] = (pts[:, [0, 2, 1]] * [0.001, 0.001, -0.001]).round(6).tolist()
        cast.append(
            {
                "key": name,
                "title": title,
                "length": legs(b)[0].L,
                "source": b.g.sha,
                "centres": centres,
                "mounts_mm": read(posed / "mirror.json")["mounts_mm"],
                "cap": read(posed / "applied.json")["ceiling"],
            }
        )
    save(root / "cast.json", cast)
    for k in ("project.godot", "stage.gd"):
        copy(HERE / k, root / k)


def shot(
    person,
    view,
    clip="Watch",
    frame=0,
    shoes=True,
    source=False,
    neutral=False,
    worn=True,
    low=False,
    human=True,
    bake=False,
):
    key = f"{person}_{view}_{clip}_{frame}_" + "".join(
        str(int(x)) for x in [shoes, source, neutral, worn, low, human]
    )
    return {
        "id": key,
        "person": person,
        "view": view,
        "clip": clip,
        "frame": frame,
        "shoes": shoes,
        "source": source,
        "neutral": neutral,
        "worn": worn,
        "low": low,
        "human": human,
        "bake": bake,
    }


def series(kind):
    if kind == "test":
        for v in (0, 1, 7, 8, 9):
            yield shot(0, v)
        for c, t in [("Climb", 21), ("Walk", 20.5), ("Block", 19)]:
            yield shot(2, 4, c, t, bake=True)
            yield shot(2, 4, c, t, source=True)
        return
    for i in range(6):
        for shoe in [True, False]:
            for v in [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]:
                yield shot(i, v, shoes=shoe, low=v in (5, 6))
            for v in [0, 1, 2, 3, 5, 6]:
                yield shot(i, v, shoes=shoe, low=v in (5, 6), worn=False)
            yield shot(i, 0, shoes=shoe, neutral=True)
            yield shot(i, 0, shoes=shoe, low=True)
            yield shot(i, 0, shoes=shoe, human=False)
            for clip, t in [
                ("Walk", 25),
                ("Bend", 60),
                ("Turn", 72),
                ("Watch", 80),
                ("Block", 22),
                ("Climb", 21.5),
            ]:
                yield shot(i, 4, clip, t, shoe, bake=shoe)
            for clip, t in [("Block", 22), ("Climb", 12), ("Climb", 21.5), ("Climb", 25)]:
                for original in (False, True):
                    for mode in [2, 4] if clip == "Block" else [3, 4]:
                        if not original and mode == 4 and (clip == "Block" or t == 21.5):
                            continue
                        yield shot(i, mode, clip, t, shoe, source=original)
        # Repeated shoe toggles use the same camera in the rest pose.
        yield shot(i, 7, neutral=True)
        yield shot(i, 8, neutral=True)
        yield shot(i, 7, low=True)


def capture(room, out, rows):
    require((GODOT.parent / "_sc_").is_file(), "portable Godot required")
    require(len({x["id"] for x in rows}) == len(rows), "duplicate views")
    save(fresh(out) / "requests.json", rows)
    cmd = [
        GODOT,
        "--audio-driver",
        "Dummy",
        "--windowed",
        "--resolution",
        "1280x800",
        "--position",
        "-32000,-32000",
        "--disable-vsync",
        "--path",
        room,
        "--script",
        "res://stage.gd",
        "--quit-after",
        "5000",
        "--",
        out.resolve(),
    ]
    log = out / "godot.log"
    with log.open("xb") as file:
        p = subprocess.run(
            cmd,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=600,
            stdout=file,
            stderr=subprocess.STDOUT,
        )
    result = log.read_text("utf8", errors="replace")
    require(
        not p.returncode
        and f"EQ14_ROOM {len(rows)}" in result
        and "ERROR:" not in result
        and "v4.8." in result,
        result[:800] + result[-300:],
    )
    print("GODOT", len(rows), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("room", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--full", action="store_true")
    p.add_argument("--poses", default="poses05")
    p.add_argument("--case", default="g08")
    args = p.parse_args()
    install(args.work, args.room, args.work / args.case, args.work / args.poses)
    capture(args.room, args.out, list(series("full" if args.full else "test")))
