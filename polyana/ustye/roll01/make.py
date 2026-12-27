"""Rebuild one isolated candidate, then reopen it in both consumers."""

import argparse
import time
from pathlib import Path

from audit import check, validate_crossings
from bake import export
from morph import HERE, WORK, Body, read, require, write
from motion import Motion
from show import publish_data
from transfer import blender, godot


def build(dest, kind="Hound", verify=True):
    require(
        not dest.exists() and dest.resolve().is_relative_to(WORK.resolve()),
        "choose a new path in Roll01 work",
    )
    before = time.perf_counter()
    b = Body(kind)
    score = read(HERE / "over.json")
    motion = Motion(b, score).solve()
    solved = time.perf_counter()
    receipt = export(dest, b, [motion])
    exported = time.perf_counter()
    print(receipt, flush=True)
    stats = {"solve_s": solved - before, "export_s": exported - solved}
    if verify:
        audit = check(b, dest)
        validate_crossings(audit)
        checked = time.perf_counter()
        clips = ["fall", "recover"]
        blender(dest, b, dest / "blender", clips)
        imported = time.perf_counter()
        godot(dest, b, dest / "godot", clips)
        sampled = time.perf_counter()
        publish_data(dest, dest / "studio", b)
        stats.update(
            audit_s=checked - exported,
            dcc_s=imported - checked,
            godot_s=sampled - imported,
            pack_s=time.perf_counter() - sampled,
        )
    write(dest / "timing.json", stats)
    print("ROLL_CHECKED" if verify else "ROLL_DRAFT", kind, stats, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("dest", type=Path)
    cli.add_argument("--form", default="Hound")
    cli.add_argument("--draft", action="store_true")
    args = cli.parse_args()
    build(args.dest.resolve(), args.form, not args.draft)
