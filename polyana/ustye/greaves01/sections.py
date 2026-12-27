"""Fit one shape to both legs by measuring complete cross sections, not nearest vertices."""

import numpy as np
from base import directions, require
from scipy.ndimage import gaussian_filter1d


def cut(tris, z):
    tri = tris[(tris[:, :, 2].min(1) <= z) & (tris[:, :, 2].max(1) > z)]
    a = tri.reshape(-1, 3)
    b = tri[:, [1, 2, 0]].reshape(-1, 3)
    ok = (a[:, 2] <= z) != (b[:, 2] <= z)
    a = a[ok]
    b = b[ok]
    return a[:, :2] + (b[:, :2] - a[:, :2]) * ((z - a[:, 2]) / (b[:, 2] - a[:, 2]))[:, None]


def smooth(planes, sigma=1.0, angular=1.4):
    def blur(p):
        return gaussian_filter1d(
            gaussian_filter1d(p, sigma, axis=0, mode="nearest"), angular, axis=1, mode="wrap"
        )

    fit = blur(planes)
    for _ in range(3):
        fit += blur(np.maximum(planes - fit, 0))
    return np.maximum(fit, planes)


def rings(tris, stations, n=90):
    vec = directions(np.arange(n) * 360 / n)
    profiles = []
    for z in stations:
        q = cut(tris, z)
        require(len(q) >= 6, f"undersampled cross section at {z:.1f}")
        profiles.append((q @ vec.T).max(0))
    return np.array(profiles)


def radial(planes, center, n=120):
    norm = directions(np.arange(planes.shape[1]) * 360 / planes.shape[1])
    vector = directions(np.arange(n) * 360 / n)
    rhs = planes - center @ norm.T
    require(rhs.min() > 0, "section centre outside measured surface")
    return (rhs[:, None, :] / np.maximum(0.00001, vector @ norm.T)).min(2)


def scan(legs):
    L = np.mean([leg.L for leg in legs])
    require(np.ptp([leg.L for leg in legs]) < 0.2, "asymmetric skeleton, check rig")
    stations = np.linspace(0.09, 0.985, 64) * L
    per_side = [rings(leg.wedges(leg.mount), stations) for leg in legs]
    hull = smooth(np.maximum(*per_side))
    center = gaussian_filter1d(hull @ directions(np.arange(90) * 4) / 45, 2, axis=0)
    return stations, center, hull


def describe(legs):
    stations, center, hull = scan(legs)
    r = radial(hull, center)
    return np.round(np.c_[stations, center, r.min(1), r.max(1)], 1)
