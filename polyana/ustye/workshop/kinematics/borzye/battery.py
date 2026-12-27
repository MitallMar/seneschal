"""Which additional actions reveal new ranges? Descriptive coverage, never art approval."""

from itertools import combinations

from tracks import GAITS, np, require, rv

BASE = (*GAITS, "alert")


def extremes(rig):
    frames = {}
    legend = []
    for kind in ("rotation", "offset"):
        for name in rig.names[1:]:
            for axis in "XYZ":
                legend.append(("tilt" if kind == "rotation" else "move") + "." + name + "." + axis)
    for c, p in rig.clips.items():
        data = np.column_stack(
            (rv(p.local[:, 1:]).reshape(len(p.time), -1), p.slide[:, 1:].reshape(len(p.time), -1) * 1000)
        )
        frames[c] = np.stack((data.min(0), data.max(0)))
    return frames, legend


def cover(rig, collection):
    frames, legend = extremes(rig)
    low = np.min([frames[c][0] for c in collection], axis=0)
    high = np.max([frames[c][1] for c in collection], axis=0)
    width = high - low
    keep = width >= 5.0
    targets = [k + edge for edge in (".min", ".max") for k, included in zip(legend, keep) if included]
    masks = {}
    for c, (a, b) in frames.items():
        hit = np.r_[a[keep] <= low[keep] + 0.10 * width[keep], b[keep] >= high[keep] - 0.10 * width[keep]]
        masks[c] = int.from_bytes(np.packbits(hit, bitorder="little").tobytes(), "little")
    return targets, masks


def subset(names, masks):
    hit = 0
    for name in names:
        hit |= masks[name]
    return hit


def report(rigs):
    common = sorted(set.intersection(*(set(r.clips) for r in rigs.values())))
    require(len(common) == 25, "common actions")
    ref = rigs["Hound"]
    _, masks = cover(ref, common)
    candidates = sorted(set(common) - set(BASE))
    chosen = max(combinations(candidates, 4), key=lambda group: subset(BASE + group, masks).bit_count())
    trials = {"gaits": GAITS, "base": BASE, "short": BASE + chosen, "common": common}
    result = {}
    for k, r in rigs.items():
        values = {}
        for tag, group in (("common", common), ("all", tuple(r.clips))):
            targets, mask = cover(r, group)
            row = {}
            for name, test in trials.items():
                hit = subset(test, mask)
                missing = [v for i, v in enumerate(targets) if not hit >> i & 1]
                row[name] = {"total": len(targets), "hits": hit.bit_count(), "missing": missing}
            values[tag] = row
        result[k] = values
    return {"short": list(BASE + chosen), "common": common, "results": result}
