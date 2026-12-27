"""Rerun one anonymous clip with the third panel physically absent.
Check batch/order independence and warm-start costs after a fresh network load.
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import np, Stage, arrayfile, norm, quant, read, write
from motionfit import construct, rays
from bundle import bundle
from readfilm import read_batch, load
from observations import choose
from edges import refine, SCHEDULE
import torch


def bench(root, case):
    begin = time.perf_counter()
    stage = Stage(root)
    base = root / "sealed"
    net, model, sha = load(root)
    cut = read(root / "network/cut.json")["choice"]["cut"]
    data = arrayfile(base / "film" / (case + "_448.npz"))
    rgb = np.ascontiguousarray(data["bgr"][:, :2])
    meta = dict(
        A=data["A"][:2],
        b=data["b"][:2],
        views=data["views"][:2],
        size=448,
        reader=sha,
        seconds=data["shutter"][:, 0],
        valid=np.ones(rgb.shape[:2], bool),
    )
    ref = arrayfile(base / "sync" / (case + "_448.npz"))
    setup = time.perf_counter() - begin
    trials = []
    for seed in (None, 918323, 6849):
        order = np.arange(len(rgb)) if seed is None else np.random.default_rng(seed).permutation(len(rgb))
        t = time.perf_counter()
        uv, c = read_batch(net, model, rgb[order], True)
        eye = time.perf_counter() - t
        u, w = uv[order.argsort()], c[order.argsort()]
        diff = norm(u - ref["uv"][:, :2])
        conf = abs(w - ref["conf"][:, :2])
        d = choose(stage.rig, dict(**meta, uv=u, conf=w), "pair", cut)
        t = time.perf_counter()
        G, P = construct(stage.rig, rays(stage.rig, d, "filtered"), True)
        ik = time.perf_counter() - t
        G, P = bundle(stage.rig, d, G, P)
        geo = time.perf_counter() - t - ik
        baseline = arrayfile(base / "solve/pair" / case / "joint.npz")
        delta = 1000 * norm(P - baseline["P"])
        rec = dict(seed=seed, uv=quant(diff), conf=quant(conf), mm=quant(delta), eye=eye, ik=ik, joint=geo)
        if seed == 6849:
            t = time.perf_counter()
            G, P, _ = refine(stage, G, P, d, rgb, SCHEDULE)
            rec["edge"] = time.perf_counter() - t
            baseline = arrayfile(base / "solve/pair" / case / "edge.npz")
            rec["refined_mm"] = quant(1000 * norm(P - baseline["P"]))
        print("BENCH", rec, flush=True)
        trials.append(rec)
    write(
        root / "trials/bench.json",
        dict(
            case=case,
            reader=sha,
            load_s=setup,
            tests=trials,
            keys=len(rgb),
            reserved_MiB=torch.cuda.max_memory_reserved() // 2**20,
        ),
    )


if __name__ == "__main__":
    bench(Path(sys.argv[1]), sys.argv[2])
