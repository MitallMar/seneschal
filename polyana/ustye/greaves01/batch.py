"""Batch driver. Tests only verified Rig01 bodies and a common EQ14 recipe."""

import argparse
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from base import HERE, Body, fresh, read, require, save, sha
from invoke import call
from limits import bake
from symmetry import verify


def correct(src, suit, limits, out):
    b = Body(src)
    choice = read(limits / "selection.json")
    require(choice["source"] == b.g.sha, "wrong calibration")
    ceiling = choice["selected"]
    meta = {
        "source": b.g.sha,
        "recipe": sha(HERE / "design.json"),
        "limits": sha(HERE / "limits.json"),
        "ceiling": ceiling,
        "changes": {},
    }
    fresh(out)
    save(out / "mirror.json", verify(b))
    for kit in ("boot", "bare"):
        d = fresh(out / kit)
        shutil.copyfile(src / "bind.json", d / "bind.json")
        items = ["EQ14"] + (["E19"] if kit == "boot" else [])
        meta["changes"][kit] = bake(b, d / "body.glb", items, ceiling)
    save(out / "applied.json", meta)
    print("posed", b.name, ceiling, flush=True)


def validate(src, suit, out, mode, rate=2):
    folder = fresh(out)
    args = [src, suit, folder / "hits.json", 1, rate, 1]
    if mode != "source":
        args.append(mode)
    call("contact.py", args, folder / "hits.log", "GREAVE_HITS")
    r = read(folder / "hits.json")
    require(sum(r["samples"].values()) == 7 + 616 * rate, "incomplete timeline")
    for key, v in r["tests"].items():
        require(
            v["body"] == 2 * sum(r["samples"].values()) and v["pair"] * 2 == v["body"],
            "incomplete coverage",
        )
        require(v["shoe"] == (v["body"] if key.startswith("boot") else 0), "missing shoe")
        require(min(p["n"] for p in v["controls"]) > 0, "negative controls not detected")
    print(src, mode, {k: len(v["fail"]) for k, v in r["tests"].items()}, flush=True)
    if mode != "bare":
        call("boot_test.py", [suit, src, 1, rate, folder / "shoe.json"], folder / "shoe.log")
        f = read(folder / "shoe.json")
        require(f["cases"] == sum(r["samples"].values()), "boot coverage")
        print(src, "boot controls", {k: len(v) for k, v in f["fail"].items()}, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("task", choices=["correct", "validate", "source"])
    p.add_argument("base", type=Path)
    p.add_argument("--case", default="g08")
    p.add_argument("--fits", default="limits05")
    p.add_argument("--poses", default="poses05")
    p.add_argument("--checks", default="checks05")
    p.add_argument("--jobs", default=2, type=int)
    args = p.parse_args()
    w = args.base

    def job(name):
        src = w / "input" / name
        suit = w / args.case / name
        poses = w / args.poses / name
        checks = w / args.checks / name
        if args.task == "correct":
            correct(src, suit, w / args.fits / name, poses)
        if args.task == "source":
            validate(src, suit, checks / "source", "source")
        if args.task == "validate":
            for k in ("boot", "bare"):
                validate(poses / k, suit, checks / k, k)

    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(job, [p.name for p in sorted((w / "input").glob("*/"))]))


if __name__ == "__main__":
    main()
