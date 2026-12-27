"""An independent action using the same body, solver, checks and playback."""

import argparse
import itertools
import time
from pathlib import Path

from audit import crossings, trace, validate_crossings
from bake import export, immutable, world
from fit import resolve
from kinetic import norm
from launch import Suffix, spring
from morph import GLB, LEGS, PROFILE, WORK, Body, np, read, require, write
from motion import Motion
from show import publish_data
from transfer import blender, godot


def validate(b, dest, score):
    g = GLB(dest / (b.kind + ".glb"))
    book = read(dest / "motion.json")
    immutable(b, g, book, ["recover", "spring", "launch"])
    d = trace(b, g, book, "spring")
    v = d["v"]
    bridge = score["connect"]
    key = bridge["key"]
    launch = world(g, book, "launch")
    start = world(g, book, bridge["clip"])
    run = world(g, book, bridge["follow"])
    # Subframes use float32 timestamps with a different origin, so also
    # compare the actual source values referenced by every output sampler.
    require(abs(launch - start[key * 4 :]).max() < 0.00002, "suffix poses")
    old, new = g.clips[bridge["clip"]], g.clips["launch"]
    require(old["channels"] == new["channels"], "changed suffix targets")
    for a, c in zip(old["samplers"], new["samplers"], strict=True):
        require(np.array_equal(g.array(a["output"])[key:], g.array(c["output"])), "suffix keys")
    seq = [world(g, book, "fall"), d["sk"], launch, run, run]
    matrix = []
    origin = np.linalg.inv(b.rest[0])
    for incoming, outgoing in itertools.pairwise(seq):
        matrix.append(float(abs(incoming[-1] - incoming[-1, 0] @ origin @ outgoing[0]).max()))
    require(max(matrix) < 0.00001, "path ownership")
    require(d["protected"].min() > 5 and abs(d["floor"]).max() < 5, "floor")
    require(
        d["bank"].min() > -10 and d["bank"].max() < 105 and abs(d["bank"][-1]).max() < 3, "direct rise"
    )
    locked = max((row["peak"], k, row["tick"]) for k, w in d["windows"].items() for row in w)
    require(locked[0] < 5 and len(d["windows"]) == 4, "hold")
    source = start[(key - 1) * 4 : (key + 1) * 4 + 1 : 4]
    target = d["sk"][-5::4]
    parent = target[-1, 0] @ origin
    gap = float(abs(parent @ source[:2] - target).max())
    require(gap < 0.00001, "velocity matching")
    spans = {}
    for leg in LEGS:
        j = b.chain[leg]
        m = abs(norm(np.diff(d["p"][:, j], axis=1)) - b.length[leg]).max()
        require(m < 0.00002, leg + " length")
        for i, k in enumerate(["bend_limits", "heel_limits"]):
            a, c = PROFILE["chains"][leg[0]][k]
            require(
                d["angles"][leg][:, i].min() >= a and d["angles"][leg][:, i].max() <= c, leg + " angles"
            )
        spans[leg] = d["angles"][leg].max(0).tolist()
    result = {
        "form": b.kind,
        "triangles": len(b.f),
        "vertices": len(b.v),
        "samples": len(v),
        "locks": locked,
        "windows": d["windows"],
        "entry_exit": matrix,
        "velocity_join": gap,
        "low_tick": int(d["floor"].argmin()),
        "high_tick": int(d["floor"].argmax()),
        "ground_min_mm": float(d["floor"].min()),
        "ground_max_mm": float(d["floor"].max()),
        "max_bends": spans,
        "bank_range": [float(d["bank"].min()), float(d["bank"].max())],
        "com_accel_down": float(np.diff(d["cm"][::4], axis=0, n=2)[:, 1].min() * 3600),
        "suffix_compare": float(abs(launch - start[key * 4 :]).max()),
        "cross": crossings(b, v),
    }
    write(dest / "spring.json", result)
    validate_crossings(result)
    return result


def pack(b, dest, score):
    spec = score["connect"]
    order = ["fall", "spring", "launch"] + [spec["follow"]] * spec["cycles"]
    publish_data(dest, dest / "studio", b, order)


def build(dest):
    require(
        not dest.exists() and dest.resolve().is_relative_to(WORK.resolve()),
        "choose new directory in Roll01",
    )
    start = time.perf_counter()
    b = Body()
    clip = spring(b)
    score = clip.s
    original = Motion(b, resolve(b)).solve()
    solved = time.perf_counter()
    export(dest, b, [original, clip], [Suffix(score)])
    checked = validate(b, dest, score)
    verified = time.perf_counter()
    names = ["fall", "spring", "launch", "run", "recover"]
    blender(dest, b, dest / "blender", names)
    godot(dest, b, dest / "godot", names)
    pack(b, dest, score)
    write(
        dest / "timing.json",
        {
            "solve_s": solved - start,
            "export_and_test_s": verified - solved,
            "import_and_pack_s": time.perf_counter() - verified,
        },
    )
    print("SPRING_CHECKED", checked["samples"], checked["locks"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("dest", type=Path)
    build(cli.parse_args().dest.resolve())
