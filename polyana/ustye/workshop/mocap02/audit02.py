"""Fresh, independently opened matrices captured from Godot at four samples per key.
The v10 archive and its checks stay unchanged. v11 has a separate, pinned input.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import (
    C,
    CLIPS,
    arrayfile,
    digest,
    mv,
    norm,
    np,
    pose_path,
    quant,
    read,
    rig_at,
    save,
    tr,
    write,
)
from evaluate import Audit, apply, xyz, angle, mask_report, PAWS
from motion import Archive, read_skin, measure
from geometry import groups
from asymmetry import compare
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
import argparse

B11 = {
    "binds.bin": "2c21bbb79faa90517c35fd6662c5b866d0f3510b0a3efe5d013b2e719cf4ff76",
    "binds.json": "af6868f918c1e6c7a8acc37352e6061b988614c451ae4f157330f532d94d5c25",
}


def front(matrix, names, rest, side, R, T):
    indices = [names.index(k + side) for k in ("Arm", "Radius", "Carpus", "PawF", "PawF")]
    piv = np.array([rest[k] for k in ("shoulder", "elbow", "wrist", "fball", "ftoe")])
    if side == "R":
        piv[:, 0] *= -1
    world = apply(matrix, indices, piv @ C.T)
    return mv(tr(R[:, None]), world @ C - T[:, None])


def extremes(arr, names):
    t, k = np.unravel_index(arr.argmax(), arr.shape)
    return dict(frame=float(t / 4), bone=names[k], peak=float(arr[t, k]))


def metrics(seq, control):
    return dict(
        centres=quant(seq["centres"]),
        key_centres=quant(seq["centres"][::4]),
        between=quant(seq["centres"][np.arange(len(seq["centres"])) % 4 != 0]),
        angles=quant(seq["degrees"]),
        local_deg=quant(seq["local_deg"]),
        marker=quant(seq["marker"]),
        wrist_error=quant(abs(seq["wrist"] - control["wrist"])),
        floor_mm=float(seq["below"].min()),
        stance_floor_mm=float((abs(seq["below"]) * seq["stance"]).max()),
        drift_mm=float(seq["drift"].max()),
        flags=mask_report(seq["flags"], control["flags"]),
        key_flags=mask_report(seq["flags"][::4], control["flags"][::4]),
        peak_step_deg=float(seq["step"].max()),
        peak_length_mm=float(seq["length"].max()),
        fang=quant(seq["fang"]),
        surface=quant(seq["surface"]),
    )


class Review:
    patch = Audit.patch

    def __init__(self, root, archive, trial, game):
        self.base = root
        self.rig = rig_at(root)
        self.index = read(root / "Stand/data/index.json")
        self.header = read(game / "skin.json")
        self.names = self.header["names"]
        self.ix = np.array([self.names.index(n) for n in self.rig.names])
        self.H = np.memmap(game / "skin.bin", dtype="<f4", mode="r").reshape(-1, 32, 4, 3)
        last = 0
        for offset, n in sorted(self.header["clips"].values()):
            assert offset == last and n % 4 == 1
            last += n
        assert last == len(self.H) and np.isfinite(self.H).all()
        self.a = a = Archive(archive)
        assert a.bones == self.names
        for name, h in B11.items():
            assert digest(trial / name) == h
        m11, mat, _, v, w = read_skin(trial)
        assert (
            m11["clips"] == a.meta["clips"]
            and np.array_equal(a.vertices, v)
            and np.array_equal(a.weights, w)
        )
        self.book = {k: read(root / k / "motion.json") for k in self.index}
        self.joins = [row[:2] for row in a.meta["joins"]]
        assert len(self.joins) == 457 and self.joins == [row[:2] for row in m11["joins"]]
        self.agreement = {}
        for ver, truth in (("v10", a.mat), ("v11", mat)):
            peak = 0
            for clip, (start, n) in a.clips.items():
                sample = self.matrices(ver + "/native/" + clip + "/ref")
                error = np.max(abs(sample - truth[start : start + n].reshape(n, 32, 4, 3)))
                peak = max(peak, float(error))
            assert peak < 1e-5, (ver, peak)
            self.agreement[ver] = peak
        self.faces = []
        self.feet = []
        self.kin_cache = {}
        self.cache = {}
        self.natives = {}
        self.lengths = norm(
            np.diff([a.rest[k] for k in ("shoulder", "elbow", "wrist", "fball", "ftoe")], axis=0)
        )
        for side in "LR":
            ids, faces, orig = a.patch(side)
            low = a.vertices[orig, 1].min(axis=1) < 0.1185
            self.faces.append((a.weights[ids], faces, groups(a.vertices[ids], faces), low))
        for leg in PAWS:
            c = np.asarray(a.book["paw_rest"][leg])
            subset = (norm(a.vertices - c) < 0.215) & (a.vertices[:, 1] < 0.107 * abs(c[2] / 0.438))
            assert subset.sum() > 3
            self.feet.append(a.weights[subset])
        # Include only vertices of the same two forelimb patches for the skin error.
        self.skin = np.vstack([k[0] for k in self.faces])

    def matrices(self, key):
        i, n = self.header["clips"][key]
        return self.H[i : i + n]

    def native(self, ver, clip):
        key = ver + "/native/" + clip + "/ref"
        if key not in self.natives:
            self.natives[key] = self.audit(key, None)
        return self.natives[key]

    def audit(self, key, reference, assembled=None):
        ver, mode, clip, method = key.split("/")
        book = self.book[ver]
        c = book["clips"][clip]
        M = self.matrices(key)
        ref = self.matrices(ver + "/native/" + clip + "/ref")
        rig, ix = self.rig, self.ix
        n = len(M)
        assert n == len(ref) == 4 * len(c["root"]) - 3
        R, T = pose_path(c, n)
        heads = apply(M, ix, rig.P @ C.T)
        actual = apply(ref, ix, rig.P @ C.T)
        # Bind matrices are row-major linear maps followed by a translation row.
        G = tr(M[:, ix, :3]).astype(float) @ C @ rig.G
        target = tr(ref[:, ix, :3]).astype(float) @ C @ rig.G
        parent = rig.parent[1:]
        degrees = angle(G[:, 1:], target[:, 1:])
        local = tr(G[:, parent]) @ G[:, 1:]
        orig = tr(target[:, parent]) @ target[:, 1:]
        # Technical Root has different ownership. Compare Pelvis in world space.
        local[:, 0] = G[:, 1]
        orig[:, 0] = target[:, 1]
        steps = angle(G[4::4, 1:], G[:-4:4, 1:])
        src_id = None
        if method == "ref":
            sol = arrayfile(self.base / "vault" / ver / (clip + ".npz"))
            poseG = R[::4, None] @ sol["G"]
            poseP = mv(R[::4, None], sol["P"])
        elif assembled is not None:
            assert mode=="linked" and method=="export"
            poseG=R[::4,None]@assembled["G"]
            poseP=mv(R[::4,None],assembled["P"])
            src_id=str(assembled["obs"])
        else:
            rec = self.index[ver]["cases"][mode][clip]
            sol = arrayfile(self.base / "sealed/solve" / mode / rec["solve"] / (method + ".npz"))
            src_id = rec["id"]
            assert src_id == str(sol["obs"])
            poseG, poseP = sol["G"], sol["P"]
        key_mm = 1000 * norm(heads[::4, 1:] - (poseP[:, 1:] + T[::4, None]) @ C.T).max()
        key_deg = angle(G[::4, 1:], C @ poseG[:, 1:]).max()
        assert key_mm < 0.05 and key_deg < 0.01, (key, key_mm, key_deg)
        markers = (rig.P[rig.bone] + rig.offset) @ C.T
        pts = apply(M, ix[rig.bone], markers)
        true = apply(ref, ix[rig.bone], markers)
        feet = np.stack([xyz(M, self.names.index("Paw" + leg), book["paw_rest"][leg]) for leg in PAWS], 1)
        below = np.stack([(M[:, :, :, 1].reshape(n, -1) @ w.T).min(1) for w in self.feet], axis=1) * 1000
        drift = np.zeros((n, 4))
        stance = np.zeros((n, 4), bool)
        for j, leg in enumerate(PAWS):
            for start, end in c["contacts"][leg]:
                lo, hi = round(start * 240), round(end * 240) + 1
                assert not stance[lo:hi, j].any()
                stance[lo:hi, j] = True
                drift[lo:hi, j] = 1000 * norm(feet[lo:hi, j] - feet[lo, j])
        flags = np.zeros((n, 2), np.int32)
        count = np.zeros_like(flags)
        arms = []
        lengths = []
        wrist = []
        for j, side in enumerate("LR"):
            body = front(M, self.names, self.a.rest, side, R, T)
            bends, _, score, eligible = measure(body, stance[:, j])
            cross, pairs = self.patch(M, j)
            flags[:, j] = cross | ((eligible & (score >= 60)).astype(np.int32) * 4)
            count[:, j] = pairs
            arms.append(body)
            lengths.append(1000 * abs(norm(np.diff(body, axis=1)) - self.lengths))
            wrist.append(bends[:, 1])
            if method == "ref" and ver == "v10":
                original, st, dd = self.a.chain(clip, side)
                assert abs(original - body).max() < 1.0e-5 and np.array_equal(st, stance[:, j])
                # Archive.chain already returns millimetres.
                assert abs(drift[:, j] - dd).max() < 0.01
        arms = np.stack(arms, 1)
        body_mm = norm(heads[:, 1:] - actual[:, 1:]) * 1000
        skin = (M - ref).reshape(n, 128, 3)
        skin_error = norm(self.skin @ skin) * 1000
        mouth = self.names.index("Head")
        fang = xyz(M, mouth, book["fang_rest"])
        fang_ref = xyz(ref, mouth, book["fang_rest"])
        seq = dict(
            centres=body_mm,
            degrees=degrees,
            local_deg=angle(local, orig),
            wrist=np.stack(wrist, 1),
            reach=norm(arms[:, :, 3] - arms[:, :, 0]) * 1000,
            arms=arms,
            flags=flags,
            pairs=count,
            marker=norm(pts - true) * 1000,
            feet=feet,
            drift=drift,
            below=below,
            stance=stance,
            length=np.stack(lengths, 1),
            step=steps,
            surface=np.percentile(skin_error, 95, axis=1),
            surface_max=skin_error.max(1),
            fang=norm(fang - fang_ref) * 1000,
        )
        control = seq if reference is None else reference
        stats = metrics(seq, control)
        stats.update(
            key=key,
            obs=src_id,
            ticks=n,
            key_mm=float(key_mm),
            key_deg=float(key_deg),
            worst_position=extremes(body_mm, rig.names[1:]),
            worst_rotation=extremes(degrees, rig.names[1:]),
        )
        if clip == "run":
            stats["phase"] = compare(feet[:-1:4, :2], arms[:-1:4], seq["wrist"][:-1:4])
        for e in c.get("events", []):
            if e["name"] == "contact":
                tick = round(e["t"] * 240)
                lo = max(0, tick - 24)
                dist = norm(fang[lo : tick + 25] - fang_ref[tick]) * 1000
                stats["strike"] = dict(
                    frame=tick / 4,
                    at_mm=float(seq["fang"][tick]),
                    closest_mm=float(min(dist)),
                    shift_frames=float((dist.argmin() + lo - tick) / 4),
                )
        return seq, stats

    def joins_for(self, ver, mode, method):
        poses = {}
        for clip, c in self.book[ver]["clips"].items():
            key = (
                ver + "/" + mode + "/" + clip + "/" + method
                if clip in CLIPS
                else ver + "/native/" + clip + "/ref"
            )
            m = self.matrices(key)[[0, -1]]
            R, T = pose_path(c, 2)
            xyz = apply(m, self.ix, self.rig.P @ C.T)
            body = (xyz @ C - T[:, None]) @ R
            basis = tr(R[:, None]) @ C.T @ tr(m[:, self.ix, :3]) @ C
            poses[clip] = (body[:, 1:], basis[:, 1:])
        pairs = []
        for a, b in self.joins:
            if a not in CLIPS and b not in CLIPS:
                continue
            p = norm(poses[a][0][1] - poses[b][0][0]) * 1000
            deg = angle(poses[a][1][1], poses[b][1][0])
            pairs.append(
                dict(
                    a=a,
                    b=b,
                    mm=float(p.max()),
                    deg=float(deg.max()),
                    position=self.rig.names[p.argmax() + 1],
                    rotation=self.rig.names[deg.argmax() + 1],
                )
            )
        return pairs


def initialize(*args):
    global review
    review = Review(*args)


def audit_group(job):
    ver, clip = job
    base = review.base
    ref, info = review.native(ver, clip)
    folder = base / "measure" / ver / clip
    save(folder / "ref.npz", **ref)
    rows = [info]
    for mode, cases in review.index[ver]["cases"].items():
        for method in cases[clip]["offset"]:
            key = ver + "/" + mode + "/" + clip + "/" + method
            arrays, stats = review.audit(key, ref)
            save(folder / mode / (method + ".npz"), **arrays)
            rows.append(stats)
    write(folder / "results.json", rows)
    print("MEASURE", ver, clip, len(rows), flush=True)
    return rows


def audit(root, archive, trial, game, jobs, verify):
    start = perf_counter()
    x = Review(root, archive, trial, game)
    print("REFERENCES_OK", x.agreement, len(x.H), flush=True)
    if verify:
        return
    work = [(v, c) for v in x.index for c in CLIPS]
    expected = set(v + "/native/" + c + "/ref" for v in x.index for c in x.a.clips)
    joins = {}
    for ver in x.index:
        for mode, group in [("native", {"run": {"offset": {"ref": 0}}}), *x.index[ver]["cases"].items()]:
            for method in group["run"]["offset"]:
                for clip in CLIPS:
                    expected.add("/".join((ver, mode, clip, method)))
                joins[ver + "/" + mode + "/" + method] = x.joins_for(ver, mode, method)
    assert set(x.header["clips"]) == expected and len(expected) > 66
    write(root / "trials/joins.json", joins)
    with ProcessPoolExecutor(jobs, initializer=initialize, initargs=(root, archive, trial, game)) as pool:
        results = {r["key"]: r for group in pool.map(audit_group, work) for r in group}
    assert len(results) == len(expected) - 56
    write(root / "trials/results.json", results)
    record = dict(
        game=game.name,
        sha=digest(game / "skin.bin"),
        agreement=x.agreement,
        poses=len(x.H),
        sequences=len(expected),
        elapsed=perf_counter() - start,
        measured=len(results),
    )
    write(root / "trials/coverage.json", record)
    print("AUDIT_OK", record)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for arg in ("root", "archive", "trial", "game"):
        p.add_argument(arg, type=Path)
    p.add_argument("--jobs", type=int, default=3)
    p.add_argument("--verify", action="store_true")
    audit(**vars(p.parse_args()))
