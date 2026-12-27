"""One-factor follow-up to the quarter-frame outlier. Stock solve at 60 Hz only."""

from pathlib import Path
import sys
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stock
from studio import read, write, norm, pose_path, load_obs, project, Rig, mv


def main(base):
    name = "leapLeft360"
    sub = base / "trials/spin"
    sub.mkdir(parents=True, exist_ok=True)
    fit = stock.modules(base)
    pr = fit.Project(base / "fixture")
    rig = Rig(base)
    a = load_obs(base / "obs/world" / f"{name}.npz")
    rig.markers(a["kps"])
    G, P = rig.truth(base, name)
    xyz = rig.points(G, P)
    R, T = pose_path(read(base / "original/motion.json")["clips"][name], len(G))
    # Keep panel scale, origin, labels, confidence and frame rate constant.
    results = {}
    for spin, move in [(False, False), (False, True), (True, False), (True, True)]:
        key = ("yaw" if spin else "fixed") + ("-travel" if move else "-stationary")
        target = mv(R[:, None], xyz) if spin else xyz.copy()
        if move:
            target += T[:, None]
        uv = project(target, a["A"], a["b"])
        assert uv.min() > 0 and np.all(uv < [960, 720])
        if spin and move:
            path = base / "stock/world" / f"{name}.npz"
            np.testing.assert_allclose(uv, a["uv"], atol=0.000001)
        else:
            obs = sub / f"{key}.npz"
            path = sub / f"{key}-fit.npz"
            with np.load(base / "obs/world" / f"{name}.npz") as original:
                values = dict(original)
            values["uv"] = uv
            np.savez_compressed(obs, **values)
            stock.run(base, fit, pr, obs, path)
        with np.load(path) as s:
            err = 1000 * norm(rig.points(s["G"], s["P"]) - target)
            vel = np.degrees(
                (Rotation.from_matrix(s["G"][:-1]).inv() * Rotation.from_matrix(s["G"][1:])).magnitude()
            )
        results[key] = dict(
            marker_max=float(err.max()),
            last_peak=float(err[-1].max()),
            max_step=float(vel.max()),
            step_bone=rig.names[vel.max(0).argmax()],
        )
        print(key, results[key], flush=True)
    write(sub / "results.json", results)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
