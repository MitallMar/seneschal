"""Read the HoundVolumes01 archive. Compare broad phases on the same limb pairs.

Supply the directory that holds play.npz. No model or result file is written.
The existing transverse-triangle test is a geometric reference only.
"""
import argparse
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix


LEGS = ("FR", "FL", "HR", "HL")
PAIRS = list(combinations(range(4), 2))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def limb(pieces, part):
    ids = np.flatnonzero(pieces["part"] == part)
    faces = pieces["f"]
    faces = faces[pieces["part"][faces[:, 0]] == part]
    assert (pieces["part"][faces] == part).all()
    local = np.searchsorted(ids, faces)
    x = pieces["x"][ids]
    weight = pieces["skin"][ids]
    assert np.isfinite(x).all() and np.isfinite(weight).all()
    assert np.allclose(weight.sum(axis=1), 1.0, atol=1e-6, rtol=0)
    basis = weight[:, :, None] * np.column_stack((x, np.ones(len(x))))[:, None, :]
    # Split by triangle centroid in bind space. Each box covers whole triangles,
    # including shared vertices on both sides of a boundary.
    order = np.argsort(x[local, 1].mean(axis=1), kind="stable")
    groups = {k: [np.unique(chunk) for chunk in np.array_split(local[order], k)]
              for k in (1, 4, 8)}
    return csr_matrix(basis.reshape(len(ids), -1)), groups, local


def boxes(delta, limbs):
    result = {k: [] for k in (1, 4, 8)}
    for start in range(0, len(delta), 64):
        batch = delta[start:start + 64, :, :3]
        transforms = batch.transpose(1, 3, 0, 2).reshape(-1, 3 * len(batch))
        ranges = {k: [] for k in result}
        for basis, groups, _ in limbs:
            xyz = (basis @ transforms).reshape(basis.shape[0], len(batch), 3)
            for k, sets in groups.items():
                lo = np.stack([xyz[g].min(axis=0) for g in sets], axis=1)
                hi = np.stack([xyz[g].max(axis=0) for g in sets], axis=1)
                ranges[k].append((lo, hi))
        for k, bounds in ranges.items():
            may_touch = []
            for i, j in PAIRS:
                a, b = bounds[i]
                c, d = bounds[j]
                overlap = ((a[:, :, None] <= d[:, None, :]) &
                           (c[:, None, :] <= b[:, :, None])).all(axis=-1)
                may_touch.append(overlap.any(axis=(1, 2)))
            result[k].append(np.column_stack(may_touch))
    return {f"boxes-{k}": np.concatenate(v) for k, v in result.items()}


def intervals(timeline, mask):
    for name, (offset, n, loop) in timeline["offsets"].items():
        for pair, row in enumerate(mask[offset:offset+n].T):
            spans = np.flatnonzero(np.diff(np.r_[False, row, False])).reshape(-1, 2)
            spans = [np.arange(a, b) for a, b in spans]
            if loop and len(spans) > 1 and row[0] and row[-1]:
                spans = [np.r_[spans[-1], spans[0]], *spans[1:-1]]
            for times in spans:
                yield name, times + offset, pair


def confirm(delta, limbs, timeline, candidates, truth):
    from igl.copyleft.cgal import intersect_other

    def triangles(transform, pair, first_only):
        meshes = []
        for i in PAIRS[pair]:
            basis, _, faces = limbs[i]
            xyz = basis @ transform[:, :3].transpose(0, 2, 1).reshape(-1, 3)
            meshes.extend((xyz, faces.astype(np.int64, copy=False)))
        pairs = intersect_other(*meshes, detect_only=True, first_only=first_only, cutoff=5000)
        return len(pairs[0])

    found = np.zeros_like(truth)
    for frame, pair in np.argwhere(candidates):
        found[frame, pair] = triangles(delta[frame], pair, True) > 0
    assert np.array_equal(found, truth)
    print("CGAL confirmed:", int(found.sum()), "of", int(candidates.sum()), "candidates")

    # Four equal subintervals. Matrix interpolation here gives straight *vertex*
    # chords under fixed linear skinning. It is not a new interpolation for bones.
    start = timeline["offsets"]["run"][0] + 4 * 16
    pair = PAIRS.index((0, 2))
    print("run FR/HR, frame | posed face pairs | linear chord face pairs")
    observed = []
    for step in range(5):
        chord = (1 - step / 4) * delta[start] + step / 4 * delta[start + 4]
        observed.append(triangles(delta[start + step], pair, False))
        print(16 + step / 4, observed[-1], triangles(chord, pair, False))
    assert np.array_equal(np.array(observed) > 0, truth[start:start+5, pair])


def main(root, cgal):
    forecast = read_json(root / "forecast.json")
    assert forecast["asset"] == "DI-0001@v11"
    assert forecast["zones"][13:] == [LEGS[i] + "/" + LEGS[j] for i, j in PAIRS]
    assert forecast["levels"][2:4] == ["work", "outer"]
    official = Path(__file__).resolve().parent / "volumes"
    assert forecast == read_json(official / "forecast.json")
    timeline = read_json(root / "timeline.json")
    with np.load(root / "pieces.npz", allow_pickle=False) as pieces:
        limbs = [limb(pieces, i) for i in range(1, 5)]
    with np.load(root / "play.npz", allow_pickle=False) as data:
        delta, hold = data["d"], data["hold"]
        spheres, outer = (data["depth"][:, 2:4, 13:19] > 0).transpose(1, 0, 2)
    with np.load(root / "play_truth.npz", allow_pickle=False) as data:
        truth = data["count"][:, 13:19] > 0
    assert len(timeline["offsets"]) == 33 and truth.shape == (6725, 6)
    assert np.isfinite(delta).all() and len(delta) == len(truth)
    expected_hold = np.zeros_like(hold)
    for name, leg, a, b in timeline["windows"]:
        offset, n, _ = timeline["offsets"][name]
        assert 0 <= a <= b < n
        expected_hold[offset+a:offset+b+1, LEGS.index(leg)] = True
    assert np.array_equal(hold, expected_hold)
    episodes = list(intervals(timeline, truth))
    counts = np.zeros(3, dtype=int)
    signature = []
    for name, ix, pair in episodes:
        j = (ix - timeline["offsets"][name][0]) / 4
        sig = [name, forecast["zones"][13 + pair], j[0], j[-1], len(ix),
               int(spheres[ix, pair].sum())]
        signature.append(sig)
        counts += np.bincount(hold[ix][:, PAIRS[pair]].sum(axis=1), minlength=3)
    assert signature == read_json(official / "summary.json")["play"]["cross_limb_episodes"]
    print("Pairs x samples:", truth.size, "positive:", truth.sum())
    print("Distinct positive samples:", truth.any(axis=1).sum())
    print("Supporting legs in the pair, counts for 0/1/2:", *counts)
    print("Method | flagged | hits | missed | extra | episodes found | alert runs")
    candidates = boxes(delta, limbs)
    for title, alert in {"working": spheres, "outer": outer, **candidates}.items():
        hits = (truth & alert).sum()
        if title.startswith("boxes"):
            assert hits == truth.sum()
        seen = sum(bool(alert[ix, p].any()) for _, ix, p in episodes)
        runs = len(list(intervals(timeline, alert)))
        print(title, alert.sum(), hits, truth.sum() - hits, alert.sum() - hits, seen, runs)
    if cgal:
        confirm(delta, limbs, timeline, candidates["boxes-4"], truth)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--cgal", action="store_true", help="recheck candidates using libigl")
    if not __debug__:
        parser.error("checks require Python assertions")
    args = parser.parse_args()
    main(args.archive, args.cgal)
