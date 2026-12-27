"""Automatic paired review trigger, independent of version, contact list and clip name."""

import numpy as np


def norm(x):
    return np.linalg.norm(x, axis=-1)


def stance(foot):
    # y up. Positions every 1/60 s, terminal duplicate outside the cycle.
    n = len(foot)
    pair = (norm(np.roll(foot, -1, axis=0) - foot) < 0.019) & (abs(foot[:, 1]) < 0.025)
    pair &= np.roll(abs(foot[:, 1]) < 0.025, -1)
    if pair.all() or not pair.any():
        return None
    runs = []
    for start in np.flatnonzero(pair & ~np.roll(pair, 1)):
        j = 1
        while j < n and pair[(start + j) % n]:
            j += 1
        if j >= 2:
            runs.append((j, int(start)))
    if not runs:
        return None
    ticks, start = max(runs)
    return dict(first=start, last=(start + ticks) % n, keys=ticks + 1)


def compare(feet, arms, bend):
    # Each side is compared at its own most forward reach in the approach to stance.
    # Position arrays are 60 Hz with the repeated endpoint removed. Forward = +Y locally.
    n = len(feet)
    data = {}
    for j, key in enumerate(("L", "R")):
        event = stance(feet[:, j])
        if event is None:
            return dict(flag=None, reason="no matched swing", events=data)
        touch = event["first"]
        ids = (np.arange(-round(n * 0.30), 1) + touch) % n
        reach = arms[:, j, 3] - arms[:, j, 0]
        k = int(ids[np.argmax(reach[ids, 1])])
        if reach[k, 1] < 0.04:
            return dict(flag=None, reason="no forward excursion", events=data)
        near = np.arange(k - 1, k + 2) % n
        data[key] = dict(
            **event,
            at=k,
            advance_mm=float(reach[k, 1] * 1000),
            distance_mm=float(np.median(norm(reach[near])) * 1000),
            wrist=float(np.median(bend[near, j])),
        )
    shorter, longer = sorted(data, key=lambda a: data[a]["distance_mm"])
    gap = data[longer]["distance_mm"] - data[shorter]["distance_mm"]
    fold = data[shorter]["wrist"] - data[longer]["wrist"]
    return dict(flag=shorter if gap >= 100 and fold >= 20 else "-", events=data, gap_mm=gap, extra_deg=fold)


def decision(v10, v11, ref10, ref11):
    key = np.array([83, 12, 36])
    a, b = v10["wrist"], v11["wrist"]
    contrast = a[key, 1] - b[key, 1]
    expected = ref10["wrist"][key, 1] - ref11["wrist"][key, 1]
    reach = v11["reach"][12, 1] - v10["reach"][12, 1]
    left = np.percentile(abs(a[:, 0] - b[:, 0]), 95)
    return dict(
        pass_contrast=bool(np.all(contrast >= expected * 0.5) and reach >= 125 and left <= 8),
        angles10=a[key, 1].tolist(),
        angles11=b[key, 1].tolist(),
        contrast=contrast.tolist(),
        gain_mm=float(reach),
        left95=float(left),
    )
