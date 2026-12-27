"""Adapter only. The unmodified upstream fit_clip sees the same NPZ as motionfit."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import arrayfile, digest, norm, np, project, quant, read, rig_at, save, write
import stock
import observations as obs
from studio import panels
from time import perf_counter
import argparse


def run(base, bank, mode, tag, f, pr):
    src = base / bank / "obs" / mode / (tag + ".npz")
    folder = base / bank / "solve" / mode / tag
    rig = rig_at(base)
    d = obs.load(src, rig)
    dest = folder / "stock.npz"
    sha = digest(src)
    if dest.exists():
        if str(arrayfile(dest)["obs"]) != sha:
            raise ValueError("Different input. Use a fresh bank.")
        return "cached"
    V = panels(d)
    for view in V:
        view["cam"].h = view["cam"].w = int(d["size"])
    cr, narrow = f.creature_for(pr, pr.cfg, d["kps"])
    cr.views = lambda _: V
    cr.times = lambda _: d["seconds"]
    t = perf_counter()
    par, report = f.fit_clip(cr, "film", d["uv"], d["conf"], d["kps"], narrow=narrow, log=lambda *_: None)
    seconds = perf_counter() - t
    G, P = [np.stack(rows) for rows in zip(*[cr.rig.fk(p)[:2] for p in par])]
    assert G.shape == (len(d["seconds"]), 32, 3, 3) and np.isfinite(P).all()
    miss = norm(project(rig.points(G, P), d["A"], d["b"]) - d["uv"])
    for j, key in enumerate(d["views"]):
        assert abs(miss[:, j].mean() - report["miss_px"][key]) < 0.006
    # In reduced cases the upstream report includes zeros for absent observations.
    # Measure only the actual admitted readings separately.
    write(
        folder / "stock.json",
        dict(seconds=seconds, settings=f.SETTINGS, report=report, obs=sha, read_px=quant(miss[d["seen"]])),
    )
    save(dest, G=G, P=P, obs=sha, params=par)
    return round(seconds, 3)


def worker(base, bank, modes, index, count, tags=None):
    f = stock.modules(base)
    pr = f.Project(base / "fixture")
    jobs = [(m, k) for m in modes for k in (tags or read(base / bank / "films.json"))]
    for mode, tag in jobs[index::count]:
        print(mode, tag, run(base, bank, mode, tag, f, pr), flush=True)
    print("STOCK_OK", index, len(jobs[index::count]), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    parser.add_argument("bank")
    parser.add_argument("modes", nargs="*")
    parser.add_argument("--tags", nargs="+")
    parser.add_argument("--split", nargs=2, type=int, default=[0, 1])
    a = parser.parse_args()
    worker(a.base, a.bank, a.modes or obs.MODES, *a.split, tags=a.tags)
