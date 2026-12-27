"""Audit what Godot actually played, not just the predicted marker coordinates."""

import os

for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[var] = "1"
from pathlib import Path
import sys
import argparse
import time
from concurrent.futures import ProcessPoolExecutor
import numpy as np

HERE = Path(__file__).parent.resolve()
sys.path[:0] = [str(HERE), str(HERE.parent / "kinematics/pilot")]
from studio import read, write, digest, Rig, norm, mv, tr, C, pose_path, load_obs, project
from motion import Archive, measure
from limits import reach
from episodes import intervals, samples
from geometry import groups, detect
from pack import METHODS

PAWS = ["FL", "FR", "HL", "HR"]
MASKS = {"toe": 1, "wrist": 2, "bend": 4}


def xyz(mat, index, rest):
    return np.r_[rest, 1.0] @ mat[:, index]


def apply(mat, indices, pts):
    return np.einsum("tbij,bi->tbj", mat[:, indices, :3], pts) + mat[:, indices, 3]


def angle(a, b):
    # atan2 handles sub-degree roundoff in imported matrices better than acos(trace).
    d = a @ tr(b)
    v = d - tr(d)
    s = np.sqrt(0.5 * (v * v).sum(axis=(-1, -2)))
    c = np.trace(d, axis1=-2, axis2=-1) - 1
    return np.degrees(np.arctan2(s, c))


def quant(x):
    return [float(z) for z in np.percentile(x, [50, 95, 100])]


def mask_report(f, ref):
    def counts(v):
        return dict(
            total=int((v != 0).sum()),
            bend=int(((v & 4) != 0).sum()),
            cross=int(((v & 3) != 0).sum()),
            both=int((((v & 3) != 0) & ((v & 4) != 0)).sum()),
            toe=int(((v & 1) != 0).sum()),
            wrist=int(((v & 2) != 0).sum()),
        )

    return dict(present=counts(f), kept=counts(f & ref), new=counts(f & ~ref), gone=counts(ref & ~f))


def contact_runs(anchors):
    speed = norm(np.diff(anchors, axis=0)) * 240
    grounded = (abs(anchors[:, :, 1]) <= 0.008) & (
        np.minimum(np.vstack([speed[:1], speed]), np.vstack([speed, speed[-1:]])) < 0.25
    )
    result = []
    for i, leg in enumerate(PAWS):
        for a, b, _ in intervals(grounded[:, i]):
            if b - a >= 3:
                result.append((int(a), leg, int(b)))
    return sorted(result)


class Audit:
    def __init__(self, root, archive, game):
        self.base = root
        self.archive = Archive(archive)
        self.rig = Rig(root)
        self.header = read(game / "skin.json")
        self.names = self.header["names"]
        assert self.names == self.archive.bones
        self.ix = [self.names.index(n) for n in self.rig.names]
        self.H = np.memmap(game / "skin.bin", dtype="<f4", mode="r").reshape(-1, 32, 4, 3)
        end = 0
        for offset, n in self.header["clips"].values():
            assert offset == end
            end += n
        assert end == len(self.H)
        self.raw = samples(self.archive)
        self.faces = []
        self.feet = []
        A = self.archive
        for side in "LR":
            ids, faces, orig = A.patch(side)
            low = A.vertices[orig, 1].min(axis=1) < 0.1185
            self.faces.append((A.weights[ids], faces, groups(A.vertices[ids], faces), low))
        for paw in PAWS:
            c = np.asarray(A.book["paw_rest"][paw])
            subset = (norm(A.vertices - c) < 0.215) & (A.vertices[:, 1] < 0.107 * abs(c[2] / 0.438))
            assert int(subset.sum()) > 3
            self.feet.append(A.weights[subset])
        self.lengths = norm(
            np.diff([A.rest[k] for k in ("shoulder", "elbow", "wrist", "fball", "ftoe")], axis=0)
        )
        self.kin_cache = {}

    def matrices(self, key):
        offset, n = self.header["clips"][key]
        return self.H[offset : offset + n]

    def patch(self, mat, side):
        w, f, block, low = self.faces[side]
        # Cache only identical matrices for the entire dependency closure of this patch.
        used = np.nonzero(np.any(w != 0, axis=0))[0]
        flat = mat.reshape(len(mat), 128, 3)
        import hashlib

        code = (side, hashlib.sha256(flat[:, used].tobytes()).digest())
        if code in self.kin_cache:
            return self.kin_cache[code]
        flags = np.zeros(len(mat), dtype=np.int32)
        count = np.zeros_like(flags)
        positions = w @ flat
        for t, i, j in detect(positions, f, block):
            flags[t] |= 1 if low[i] or low[j] else 2
            count[t] += 1
        self.kin_cache[code] = (flags, count)
        return flags, count

    def audit(self, clip, mode, method):
        root = self.base
        a = self.archive
        path = root / "obs" / mode / f"{clip}.npz"
        d = load_obs(path)
        rig = self.rig.markers(d["kps"])
        source = "clean/" + clip + "/ref"
        ref = self.matrices(source)
        m = self.matrices(mode + "/" + clip + "/" + method)
        sl, n = a.clips[clip]
        assert len(m) == len(ref) == n and np.isfinite(m).all()
        delta_ref = np.max(abs(a.mat[sl : sl + n].reshape(n, 32, 4, 3) - ref))
        assert delta_ref < 0.00001, (clip, delta_ref)
        c = a.book["clips"][clip]
        R, T = pose_path(c, n)
        bind = np.array(self.ix)
        heads = apply(m, bind, rig.P @ C.T)
        actual = apply(ref, bind, rig.P @ C.T)
        # Exclude the artificial Root. In world mode it is static by design.
        idx = bind[1:]
        error = norm(heads[:, 1:] - actual[:, 1:]) * 1000
        degrees = angle(m[:, idx, :3].astype(float), ref[:, idx, :3].astype(float))
        axes = tr(m[:, bind, :3]) @ C @ rig.G
        # Independently cross-check all submitted keys in their original coordinate space.
        if method == "ref":
            G, P = rig.truth(root, clip)
        else:
            with np.load(root / method / mode / f"{clip}.npz") as solution:
                assert str(solution["obs"]) == digest(path)
                G, P = solution["G"], solution["P"]
        if not bool(d["world"]):
            P = mv(R[::4, None], P) + T[::4, None]
            G = R[::4, None] @ G
        key_mm = float(norm(heads[::4, 1:] - P[:, 1:] @ C.T).max() * 1000)
        key_deg = float(angle(axes[::4, 1:], C @ G[:, 1:]).max())
        assert key_mm < 0.05 and key_deg < 0.01, (mode, clip, method, key_mm, key_deg)
        markers = (rig.P[rig.bone] + rig.offset) @ C.T
        pts = apply(m, bind[rig.bone], markers)
        true = apply(ref, bind[rig.bone], markers)
        marker_err = norm(pts[:, :56] - true[:, :56]) * 1000
        # Third angle is independent of the two or three orthographic input planes.
        view = np.array([[0.8, -0.6, 0.0], [0.3, 0.4, -np.sqrt(0.75)]])
        corner = norm((pts[:, :56] - true[:, :56]) @ C @ view.T) * 280
        movie = pts[::4] @ C
        if not bool(d["world"]):
            movie = mv(tr(R[::4, None]), movie - T[::4, None])
        screen = norm(project(movie, d["A"], d["b"]) - d["uv"])
        obs_px = quant(screen[d["conf"] > 0.5])
        feet = np.stack([xyz(m, self.names.index("Paw" + leg), a.book["paw_rest"][leg]) for leg in PAWS], 1)
        ref_feet = np.stack(
            [xyz(ref, self.names.index("Paw" + leg), a.book["paw_rest"][leg]) for leg in PAWS], 1
        )
        min_y = (
            np.stack(
                [(mat @ w.T).min(1) for w in self.feet for mat in [m[:, :, :, 1].reshape(n, -1)]], axis=1
            )
            * 1000
        )
        drift = np.zeros((n, 4))
        stance = np.zeros((n, 4), bool)
        for j, leg in enumerate(PAWS):
            for start, end in c["contacts"][leg]:
                lo, hi = round(start * 240), round(end * 240) + 1
                stance[lo:hi, j] = True
                drift[lo:hi, j] = norm(feet[lo:hi, j] - feet[lo, j]) * 1000
        candidates = contact_runs(feet)
        known = contact_runs(ref_feet)
        gap = abs(min_y) * stance
        flags = np.zeros((n, 2), dtype=np.int32)
        expected = np.zeros_like(flags)
        count = np.zeros_like(flags)
        arm_stats = {}
        paw_errors = []
        for j, side in enumerate("LR"):
            # Same five landmarks and parent convention as the frozen Kinematics02 checks.
            joints = [self.names.index(k + side) for k in ("Arm", "Radius", "Carpus", "PawF", "PawF")]
            piv = np.array([a.rest[k] for k in ("shoulder", "elbow", "wrist", "fball", "ftoe")])
            if side == "R":
                piv[:, 0] *= -1
            q = apply(m, joints, piv @ C.T)
            body = mv(tr(R[:, None]), q @ C - T[:, None])
            expected[:, j] = self.raw[clip, side]["flags"]
            original = self.raw[clip, side]["points"]
            paw_errors.append(1000 * norm(body - original))
            _, _, score, eligible = measure(body, stance[:, j])
            cross, pairs = self.patch(m, j)
            flags[:, j] = cross | ((eligible & (score >= 60)).astype(np.int32) * 4)
            count[:, j] = pairs
            if method == "ref":
                assert np.max(abs(body - original)) < 0.00001
                assert np.array_equal(pairs, self.raw[clip, side]["count"]), ("cross", clip, side)
                assert np.array_equal(expected[:, j], flags[:, j]), ("flags", clip, side)
            try:
                reach_data = reach(body, self.lengths)
                arm_stats[side] = dict(
                    short_mm=float(reach_data["near_mm"].min()),
                    extension_mm=float(reach_data["far_mm"].min()),
                    elbow_step=float(reach_data["pole_step_deg"].max()),
                    length_mm=float(reach_data["length_error_mm"].max()),
                )
            except ValueError as ex:
                # A physically impossible reading is itself a result in a negative trial.
                arm_stats[side] = dict(
                    failed=str(ex),
                    length_mm=float(abs(norm(np.diff(body, axis=1)) - self.lengths).max() * 1000),
                )
        limbs = np.stack(paw_errors, axis=1)
        mouth = self.names.index("Head")
        fang = xyz(m, mouth, a.book["fang_rest"])
        fang_ref = xyz(ref, mouth, a.book["fang_rest"])
        fang_error = norm(fang - fang_ref) * 1000
        strike = None
        for e in c.get("events", []):
            if e["name"] == "contact":
                k = round(e["t"] * 240)
                lo = max(0, k - 24)
                dist = norm(fang[lo : k + 25] - fang_ref[k]) * 1000
                strike = dict(
                    tick=k,
                    shift=(int(dist.argmin()) + lo - k) / 4,
                    at_mm=float(fang_error[k]),
                    closest_mm=float(dist.min()),
                )

        def top(series):
            i, j = np.unravel_index(series.argmax(), series.shape)
            return [int(i), rig.names[j + 1], float(series[i, j])]

        result = dict(
            clip=clip,
            mode=mode,
            method=method,
            obs=digest(path),
            ticks=n,
            loop=c["loop"],
            archive_matrix=float(delta_ref),
            import_mm=key_mm,
            import_deg=key_deg,
            pos_mm=quant(error),
            angle_deg=quant(degrees),
            marker_mm=quant(marker_err),
            key_marker_mm=quant(marker_err[::4]),
            check_px=quant(corner),
            fit_px=obs_px,
            worst_joint=top(error),
            worst_turn=top(degrees),
            paw_mm=quant(norm(feet - ref_feet) * 1000),
            elbow_mm=quant(limbs[:, :, 1]),
            wrist_mm=quant(limbs[:, :, 2]),
            tip_mm=quant(limbs[:, :, 4]),
            fang_mm=quant(fang_error),
            strike=strike,
            arms=arm_stats,
            drift_mm=float(drift.max()),
            sole_mm=float(gap.max()),
            below_mm=max(0.0, -float(min_y.min())),
            measured_contacts=candidates,
            ref_contacts=known,
            order=[x[1] for x in candidates] == [x[1] for x in known],
            flags=mask_report(flags, expected),
        )
        seq = dict(
            mm=error,
            deg=degrees,
            fore=limbs,
            drift=drift,
            sole=gap,
            fang=fang_error,
            flags=flags,
            pairs=count,
            baseline=expected,
            marker=marker_err,
            angle=degrees.max(1),
        )
        return result, seq


def init_job(root, archive, game):
    global audit
    audit = Audit(root, archive, game)


def evaluate_one(key):
    mode, clip, method = key.split("/")
    path = audit.base / "measure" / mode / clip
    path.mkdir(parents=True, exist_ok=True)
    stats, seq = audit.audit(clip, mode, method)
    np.savez_compressed(path / (method + ".npz"), **seq)
    write(path / (method + ".json"), stats)
    return key, stats["ticks"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("game", type=Path)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    start = time.perf_counter()
    todo = read(args.game / "skin.json")["clips"]
    assert len(todo) == 33 + len(METHODS) * len(read(args.base / "obs/cases.json"))
    count = ticks_done = 0
    with ProcessPoolExecutor(
        max_workers=args.jobs, initializer=init_job, initargs=(args.base, args.archive, args.game)
    ) as pool:
        for key, size in pool.map(evaluate_one, todo, chunksize=5):
            ticks_done += size
            count += 1
            if count % 30 == 0:
                print(key, count, ticks_done, round(time.perf_counter() - start, 1), flush=True)
    summary = dict(
        sets=count,
        ticks=ticks_done,
        source=args.game.name,
        sha=digest(args.game / "skin.bin"),
        elapsed=time.perf_counter() - start,
        processes=args.jobs,
    )
    write(args.base / "measure/coverage.json", summary)
    print("AUDIT_OK", summary, flush=True)
