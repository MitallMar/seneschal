"""Can two other M2 bodies flag local interpenetration on a held-out body?"""

from scipy.spatial import cKDTree
from surface import sweep
from tracks import ART, KEYS, LOCKS, angle, key, np, read, require, rv, sha

RUN_GROUP = {"run", "start", "stop", "trotRun", "runTrot"}


def verified(rows):
    # Independent reference: authored Godot capture, skin sampling and preserved results.
    ref = ART / "HoundRun01/v01/checks.json"
    old = ART / "HoundTurn02/review/cross.json"
    require(
        sha(ref) == "ea1ff1eaef41a934238e3f694bfdFA5f344894ab319b43d10f5afb1ed9430497".lower()
        and sha(old) == "45eb2324672cdd8dac9b098cf150a13e7460a9aa35940ad53ba3037c539267ad",
        "surface reference",
    )
    before = rows["DI-0001@v10"]["hits"]
    after = rows["DI-0001@v11"]["hits"]
    check = read(ref)["checks"]
    orig = read(old)["Hound02"]
    require(set(before) == set(check) == RUN_GROUP, "old sample")
    mismatch = []
    for c in after:
        for s in "LR":
            expected = [round(4 * x[0]) for x in orig[c][s]]
            now = before[c][s] if c in before else after[c][s]
            if expected != [i for i, n in now]:
                mismatch.append([c, s, len(expected), len(now)])
            if c in check and s == "R":
                require(
                    len(now) == check[c]["before"]["cross"]
                    and len(after[c][s]) == check[c]["after"]["cross"],
                    c,
                )
    require(not mismatch, f"Godot comparison {mismatch}")
    return {
        "matched": 2
        * sum(
            len(clip["root"]) * 4 - 3
            for clip in read(ART / "HoundTurn02/v02/motion.json")["clips"].values()
        ),
        "checked_new": sorted(check),
    }


def features(rig, hits, side):
    rows = []
    ref = rig.ix
    for c, p in rig.clips.items():
        labels = np.zeros(len(p.time), bool)
        for k, count in hits[c][side]:
            require(0 <= k < len(p.time) and count > 0 and not labels[k], "label data")
            labels[k] = True
        x = p.chain("F" + side)
        v = np.diff(x, axis=1)
        bend = angle(v[:, 1], v[:, 2])
        wrist = rv(p.local[:, ref["Carpus" + side]])
        toes = rv(p.local[:, ref["PawF" + side]])
        rows.append((np.full(len(labels), c), labels, np.column_stack([bend, wrist, toes])))
    return [np.concatenate(a, axis=0) for a in zip(*rows)]


def confusion(truth, predicted):
    tp = int((truth & predicted).sum())
    fp = int((~truth & predicted).sum())
    fn = int((truth & ~predicted).sum())
    return {
        "n": len(truth),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": len(truth) - tp - fp - fn,
        "recall": tp / (tp + fn) if tp + fn else None,
        "precision": tp / (tp + fp) if tp + fp else None,
    }


def evaluate(rigs, raw):
    for k, v in raw.items():
        require(v["inputs"] == LOCKS["catalog"][k], "surface inputs")
    validation = verified(raw)
    data = {}
    counts = {}
    for kind, rig in rigs.items():
        hits = raw[KEYS[kind]]["hits"]
        require(set(hits) == set(rig.clips), "surface clips")
        counts[kind] = {c: [len(h[s]) for s in "LR"] for c, h in hits.items() if h["L"] or h["R"]}
        for side in "LR":
            data[kind, side] = features(rig, hits, side)
    result = {}
    # Use exact nearest-neighbour as a deliberately simple fixed baseline.
    # No threshold or labels on the target body are used to choose the features.
    tests = {
        "other_bodies": (lambda c: np.ones(len(c), bool), lambda c: np.ones(len(c), bool)),
        "unseen_run_group": (lambda c: ~np.isin(c, list(RUN_GROUP)), lambda c: np.isin(c, list(RUN_GROUP))),
    }
    for test, (train_filter, test_filter) in tests.items():
        for variant, cols in (("flex", slice(0, 1)), ("wrist", slice(1, 4)), ("pair", slice(1, 7))):
            all_y, all_p, breakdown = [], [], {}
            for kind in rigs:
                yy, pp = [], []
                for side in "LR":
                    train = [row for (body, s), row in data.items() if s == side and body != kind]
                    c, y, x = (np.concatenate(a) for a in zip(*train))
                    mask = train_filter(c)
                    tc, ty, tx = data[kind, side]
                    q = test_filter(tc)
                    _, ids = cKDTree(x[mask, cols]).query(tx[q, cols])
                    yy.extend(ty[q])
                    pp.extend(y[mask][ids])
                breakdown[kind] = confusion(np.array(yy), np.array(pp))
                all_y.extend(yy)
                all_p.extend(pp)
            result.setdefault(test, {})[variant] = {
                "total": confusion(np.array(all_y), np.array(all_p)),
                "by_body": breakdown,
            }
    angles = np.arange(-30, 31, 1)
    probe = {}
    for frame in (4, 16, 20.75, 22):
        n = sweep(rigs["Hound"].g, frame, angles)
        probe[str(frame)] = {str(a): int(b) for a, b in zip(angles, n)}
    require(probe["20.75"]["0"] == 0 and probe["20.75"]["-10"] > 0, "fixed-wrist counterexample")
    return {
        "summary": counts,
        "results": result,
        "sweep": probe,
        "reference": validation,
        "labels_hash": key(raw),
    }
