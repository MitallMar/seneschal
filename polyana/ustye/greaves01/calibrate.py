"""Pick the least restrictive tested flexion cap for both states of a single cut.
Only the original Climb needs the extra knee-clearance pass. Test actual surfaces.
"""

import argparse
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from base import Body, fresh, read, require, save, sha
from invoke import call
from limits import bake

LEVELS = [134, 120, 110, 103, 97, 92]


def attempt(src, suit, folder, mode, cap):
    pose = fresh(folder)
    shutil.copyfile(src / "bind.json", pose / "bind.json")
    profile = ["EQ14"] + (["E19"] if mode == "boot" else [])
    bake(Body(src), pose / "body.glb", profile, cap, only=["Climb"])
    call(
        "contact.py",
        [pose, suit, pose / "hits.json", 0, 2, 1, "Climb"],
        pose / "check.log",
        "GREAVE_HITS",
    )
    report = read(pose / "hits.json")
    require(report["samples"] == {"Climb": 77}, "missing climb samples")
    hits = [q for key in [mode, mode + "_lod"] for q in report["tests"][key]["fail"]]
    require(
        not any(h["kind"] == "shoe" and h["frame"] == 0 for h in hits),
        "boot overlap at the start of Climb. Check the static cut before changing joint limits.",
    )
    return len(hits)


def search(src, suit, out):
    base = fresh(out)
    trials = []
    for cap in LEVELS:
        errors = {}
        for mode in ("boot", "bare"):
            errors[mode] = attempt(src, suit, base / (mode + str(cap)), mode, cap)
            if errors[mode]:
                break
        trials.append({"cap": cap, "hits": errors})
        if not any(errors.values()):
            call(
                "boot_test.py",
                [
                    suit,
                    base / ("boot" + str(cap)),
                    1,
                    2,
                    base / ("boot" + str(cap) + ".json"),
                    "Climb",
                ],
                base / ("boot" + str(cap) + ".log"),
            )
            rows = read(base / ("boot" + str(cap) + ".json"))
            require(rows["cases"] == 77, "incomplete boot test")
            trials[-1]["shoe"] = {key: len(v) for key, v in rows["fail"].items()}
            if not rows["fail"]:
                break
    else:
        save(base / "failure.json", trials)
        print(src.name, "FAILED", trials, flush=True)
        return
    save(
        base / "selection.json",
        {"source": sha(src / "body.glb"), "selected": cap, "trials": trials},
    )
    print(src.name, "cap", cap, trials, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("gear", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("names", nargs="+")
    p.add_argument("--jobs", default=2, type=int)
    args = p.parse_args()
    with ThreadPoolExecutor(args.jobs) as pool:
        list(
            pool.map(
                lambda name: search(args.inputs / name, args.gear / name, args.out / name),
                args.names,
            )
        )
