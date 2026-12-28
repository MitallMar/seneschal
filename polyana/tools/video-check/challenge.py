"""Replay both pixel checks on the same small decoded windows. No media written."""

import argparse
import ast
import sys
from itertools import islice
from pathlib import Path

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench
import video


def legacy_functions(script, lab):
    # Only use the two original functions from this repository's frozen baseline.
    tree = ast.parse(bench.frozen(script, lab))
    tree.body = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in ("panels", "check")
    ]
    bench.need(len(tree.body) == 2, "baseline changed")
    env = {"cv": cv, "np": np}
    exec(compile(tree, str(script), "exec"), env)  # noqa: S102 - pinned reference functions only
    return env


def run_old(env, frames, refs, seq):
    # In the original check width 1920 bypasses JPEG loading and uses the supplied cache.
    env.update(frames=frames, decode=lambda _: iter(seq))
    try:
        env["check"](None, 1920, refs)
    except AssertionError as error:
        return int(error.args[0][0]) if error.args else len(refs)
    except StopIteration:
        return len(seq)
    return None


def run_new(label, width, refs, seq):
    state = video.Check(width, video.regions(label), iter(seq))
    try:
        for ref in refs:
            state.step(ref)
        state.finish()
    except video.Failure as failure:
        return failure.index, failure.reason
    return None, None


def samples(refs, images, panels, cut):
    # Choose pairs from the source alone, without looking at either verdict.
    yield "control", None, images
    yield "drop", cut, images[:cut] + images[cut + 1 :]
    yield "append", len(images), images + [images[-1]]
    pair = max(
        range(cut + 1, cut + 35),
        key=lambda i: cv.norm(refs[i], refs[i + 1], cv.NORM_L1),
    )
    for name, i in [
        ("cut_swap", cut - 1),
        ("motion_swap", pair),
        ("near_swap", cut + 16),
    ]:
        seq = images.copy()
        seq[i], seq[i + 1] = seq[i + 1], seq[i]
        yield name, i, seq
    seq = images.copy()
    seq[pair + 1] = seq[pair]
    yield "repeat", pair + 1, seq
    seq = images.copy()
    seq[cut] = seq[cut].copy()
    seq[cut][panels[-1]] = 0
    yield "empty_panel", cut, seq


def challenge(label):
    root = bench.COPY / label
    script = root / "source/check_video.py"
    lab, title, _ = bench.RUNS[label]
    bench.need(
        bench.digest(script)
        == bench.digest(
            bench.PROJECT / "polyana/ustye" / lab.lower() / "source/check_video.py"
        ),
        "unexpected baseline",
    )
    env = legacy_functions(script, lab)
    panels = video.regions(label)
    grid = np.arange(video.SIZE).reshape(144, 256, 3)
    for ours, old in zip(panels, env["panels"](grid), strict=True):
        bench.need(np.array_equal(grid[ours], old), "different panel")
    shots = bench.read(root / "50-trials" / label / "shots.json")
    cut = shots["shots"][1][1]
    paths = video.inputs(root, label)[: cut + 40]
    refs = [video.source(f) for f in paths]
    output = []
    for width, suffix in [(3840, " 4К"), (1920, "")]:
        with video.decode(root / (title + suffix + ".mp4")) as stream:
            images = list(islice(stream, len(refs)))
        bench.need(len(images) == len(refs), "short control")
        for name, index, seq in samples(refs, images, panels, cut):
            old = run_old(env, paths, refs, seq)
            new, reason = run_new(label, width, refs, seq)
            row = {
                "width": width,
                "case": name,
                "at": index,
                "old": old,
                "new": new,
                "reason": reason,
            }
            if name == "control":
                bench.need(old is None and new is None, row)
            if name.endswith("_swap"):
                i = index
                row["mae"] = [
                    float(cv.absdiff(seq[j], refs[j]).mean()) for j in (i, i + 1)
                ]
                row["restored"] = [
                    float(cv.absdiff(seq[j], refs[2 * i + 1 - j]).mean())
                    for j in (i, i + 1)
                ]
            output.append(row)
        print(
            label,
            width,
            " ".join(
                f"{r['case']}={r['at']}/{r['old']}/{r['new']}"
                for r in output
                if r["width"] == width
            ),
            flush=True,
        )
    bench.write(
        bench.RESULTS / (label + "-challenge-final.json"),
        {"method": bench.digest(Path(video.__file__)), "rows": output},
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("labels", nargs="+", choices=bench.RUNS)
    args = cli.parse_args()
    bench.need(__debug__, "legacy checker requires assertions")
    cv.setNumThreads(2)
    for tag in args.labels:
        challenge(tag)
