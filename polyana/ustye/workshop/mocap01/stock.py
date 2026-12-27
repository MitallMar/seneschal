"""Invoke unmodified Video2Rig fit on a frozen set of calibrated observations."""

import os

for env in ["OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"]:
    os.environ[env] = "1"
import sys
import argparse
import subprocess
from pathlib import Path
import numpy as np
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import Rig, VENDOR, load_obs, panels, cases, synthesize, digest, write, read


def modules(base):
    p = base / "vendor/video2rig"
    if subprocess.check_output(["git", "-C", str(p), "rev-parse", "HEAD"], text=True).strip() != VENDOR:
        raise ValueError("Check Video2Rig revision")
    subprocess.run(
        ["git", "-C", str(p), "diff", "--quiet", "HEAD", "--", "video2rig", "blender"], check=True
    )
    sys.path.insert(0, str(p))
    from video2rig.reader import fit
    import torch

    torch.set_num_threads(1)
    return fit


def record(base):
    f = modules(base)
    from video2rig.reader import keypoints

    pr = f.Project(base / "fixture")
    cr = f.Creature(pr, pr.cfg)
    rig = Rig(base)
    kps = keypoints(cr)
    assert len(kps) == 56 and cr.rig.names == list(rig.alias.values())
    for name, s in cr.hinge.items():
        j = cr.rig.names.index(name)
        assert s == cr.rest_bend(j, cr.rig.index(name, cr.bend_axis(j)))
    assert len(cr.hinge) == 4
    for name, mode in cases(base):
        extra = []
        if mode in ("tagged", "noise3tag"):
            # Diagnostic ceiling: a known point 4 cm off each axis. Perfect virtual tags only.
            extra = [
                (n + ".tag", n, (rig.P[i] + 0.04 * rig.G[i, :, 0] + 0.5 * rig.links[i]).tolist())
                for i, n in enumerate(cr.rig.names)
                if i
            ]
        rig.markers(kps + extra)
        data = synthesize(rig, base, name, mode)
        out = base / "obs" / mode / f"{name}.npz"
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists():
            with np.load(out) as saved:
                if set(saved.files) != set(data) or any(
                    not np.array_equal(data[k], saved[k]) for k in data
                ):
                    raise ValueError(f"Use a fresh folder, observations differ: {out}")
        else:
            np.savez_compressed(out, **data)
    write(base / "obs/cases.json", cases(base))
    print("OBS_OK", len(cases(base)), len(kps), cr.hinge)


def run(base, f, pr, file, target):
    d = load_obs(file)
    obs_id = digest(file)
    views = panels(d)
    cr, narrow = f.creature_for(pr, pr.cfg, d["kps"])
    # Instead of opening a movie, supply the calibrated camera and time endpoints.
    cr.views = lambda _: views
    cr.times = lambda _: d["seconds"]
    par, report = f.fit_clip(
        cr, file.stem, d["uv"], d["conf"], d["kps"], narrow=narrow, log=lambda *_: None
    )
    result = [cr.rig.fk(p) for p in par]
    G = np.stack([r[0] for r in result])
    P = np.stack([r[1] for r in result])
    state = Rig(base).markers(d["kps"])
    assert G.shape == (len(d["seconds"]), 32, 3, 3) and np.isfinite(G).all() and np.isfinite(P).all()
    # Check the pose extracted via numpy.fk against fit_clip's own torch calculation.
    from studio import norm, project

    miss = norm(project(state.points(G, P), d["A"], d["b"]) - d["uv"])
    for j, key in enumerate(d["views"]):
        assert abs(miss[:, j].mean() - report["miss_px"][key]) < 0.006
    target.parent.mkdir(parents=True, exist_ok=True)
    write(target.with_suffix(".json"), dict(stock=VENDOR, obs=obs_id, settings=f.SETTINGS, report=report))
    np.savez_compressed(target, G=G, P=P, obs=obs_id, params=par)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--cases", nargs="*")
    parser.add_argument("--split", type=int, nargs=2, default=(0, 1))
    parser.add_argument("--label", default="stock")
    a = parser.parse_args()
    base = a.base.resolve()
    if a.record:
        return record(base)
    f = modules(base)
    pr = f.Project(base / "fixture")
    i, n = a.split
    series = read(base / "obs/cases.json")[i::n]
    start = perf_counter()
    for name, mode in series:
        if a.cases and f"{mode}/{name}" not in a.cases:
            continue
        file = base / "obs" / mode / f"{name}.npz"
        dest = base / a.label / mode / file.name
        if dest.exists():
            if str(np.load(dest)["obs"]) != digest(file):
                raise ValueError(f"Observation changed for {file}")
            continue
        report = run(base, f, pr, file, dest)
        print(mode, name, report["secs"], report["sure_miss_px"], flush=True)
    print("STOCK_OK", i, n, round(perf_counter() - start, 2), flush=True)


if __name__ == "__main__":
    main()
