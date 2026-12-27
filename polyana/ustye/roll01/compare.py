"""Ablate adaptation and verify the reversed order against the published pair. No content writes."""

import argparse
import time
from pathlib import Path

from audit import validate_crossings
from bake import keyframes, metadata
from fit import resolve
from kinetic import norm
from morph import HERE, LEGS, PROFILE, Body, np, read, require, sha, write
from motion import Motion


def measurements(m):
    b = m.b
    v = b.mesh(m.p, m.q)
    frame = (m.t > 0) & (m.t < 14)
    excluded = np.isin(b.parts, PROFILE["forbidden"])
    cap = v[:, b.parts == "Chest", 1].min(1)
    gap = v[:, excluded, 1].min(1)
    tip = frame & (gap < 0.005)
    base = np.array([b.r[b.id[x]] for x in ["ArmL", "ThighL"]])
    return {
        "front_above_tip_mm": float(cap[tip].max(initial=0) * 1.0e3),
        "release_ticks": int(tip.sum()),
        "tilt": float(m.measure["pitch"].max()),
        "rest": base.tolist(),
        "tangent_residual_mm": float(abs(m.measure["tangent_residual"]).max() * 1000),
        "protected_min_mm": float(gap.min() * 1000),
        "min_height_mm": float(v[:, :, 1].min() * 1000),
    }


def compare(dest, kind):
    b = Body(kind)
    before = time.perf_counter()
    score = resolve(b)
    m = Motion(b, score).solve()
    elapsed = time.perf_counter() - before
    rev = Motion(b, score, LEGS[::-1]).solve()
    require(
        np.array_equal(keyframes(rev), keyframes(m)) and metadata(m) == metadata(rev), "leg dependence"
    )
    for leg in LEGS:
        require(norm(m.measure["debt"][leg]) < 1.0e-6, "unreachable limb")
    selection = dest / kind
    out = read(selection / "export.json")
    for name, value in out["sha256"].items():
        require(sha(selection / name) == value, "output digest")
    require(
        metadata(m) == read(selection / "motion.json")["clips"]["recover"], "published motion mismatch"
    )
    neutral = validate_crossings(read(selection / "audit.json"))
    raw = Motion(b, read(HERE / "over.json")).solve()
    return {
        "solve_s": round(elapsed, 4),
        "adapted": measurements(m),
        "without_fit": measurements(raw),
        "neutral": neutral,
        "actions": len(b.g.clips),
        "order": True,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("dest", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    require(not args.output.exists(), "choose a new report")
    result = {k: compare(args.dest, k) for k in PROFILE["forms"]}
    write(args.output, result)
    for k, item in result.items():
        print(
            k,
            item["solve_s"],
            item["without_fit"]["front_above_tip_mm"],
            item["adapted"]["front_above_tip_mm"],
            item["neutral"],
        )
