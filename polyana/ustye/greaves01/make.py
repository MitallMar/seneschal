"""Rebuild one or all EQ14 fits from a trusted checkout. No writes in DI or the game."""

import argparse
import subprocess
from pathlib import Path

from base import HERE, Body, fresh, read, require, save, sha
from batch import correct, validate
from boot import build_boot
from calibrate import search
from equipment.catalog import Catalog
from equipment.common import FROZEN_SCULTA as SCULTA
from invoke import call
from profile_check import check
from symmetry import verify
from watch import assemble


def make(catalog, person, work, full):
    ref, bind = catalog.rig(person)
    name = bind["body"]
    src = fresh(work / "input" / name)
    for k, file in [("glb", "body.glb"), ("bind", "bind.json")]:
        catalog.copy(ref, k, src / file)
    b = Body(src)
    verify(b)
    d = fresh(work / "g08" / name)
    build_boot(b, d / "boots.glb")
    for mode in ("bare", "boot"):
        out = d / mode
        assemble(b, d / "boots.glb" if mode == "boot" else None, out)
        call("finish.py", ["all", out], d / (mode + ".log"), "EQ14_READY")
    if full:
        limit = work / "limits05" / name
        poses = work / "poses05" / name
        search(src, d, limit)
        correct(src, d, limit, poses)
        for k in ("source", "boot", "bare"):
            report = work / "checks05" / name / k
            validate(src if k == "source" else poses / k, d, report, k)
            if k != "source":
                require(
                    not any(row["fail"] for row in read(report / "hits.json")["tests"].values()),
                    "contact detected",
                )
                if k == "boot":
                    require(not read(report / "shoe.json")["fail"], "boot failed motion check")
    return name


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("bodies", nargs="*", help="DI body IDs or aliases, defaults to all Rig01")
    p.add_argument(
        "--full", action="store_true", help="also calibrate movement and run contact tests"
    )
    p.add_argument("--repo", type=Path)
    args = p.parse_args()
    require(
        subprocess.check_output([SCULTA, "--version"], timeout=30).decode().strip()
        == "sculta 0.5.1",
        "expected Sculta 0.5.1",
    )
    c = Catalog(args.repo)
    work = fresh(args.out.resolve())
    names = [
        make(c, k, work, args.full)
        for k in args.bodies or [f"DI-{i:04d}@rig01" for i in range(43, 49)]
    ]
    save(work / "input/donors.json", c.inputs)
    save(work / "straight.json", check(work / "g08"))
    call("clearance.py", [work, work / "g08", work / "gaps.json"], work / "gaps.log", "GAPS_OK")
    print("EQ14_BUILT", names, sha(HERE / "design.json"))
