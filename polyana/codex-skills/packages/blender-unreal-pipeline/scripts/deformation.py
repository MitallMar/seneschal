"""Screen corresponding triangulations in mm. Outputs are diagnostic, not artistic approval."""

import argparse
import json
from pathlib import Path

import numpy as np


def norm(v):
    return np.linalg.norm(v, axis=-1)


def sample(d):
    p = np.asarray(d["p"], float)
    f = d["f"]
    if p.ndim != 2 or p.shape[1] != 3 or not np.isfinite(p).all():
        raise ValueError("Expected finite positions in millimetres")
    if (
        f.ndim != 2
        or f.shape[1] != 3
        or not len(f)
        or f.dtype.kind not in "iu"
        or f.min() < 0
        or f.max() >= len(p)
    ):
        raise ValueError("Expected nonempty indexed triangles")
    f = f.astype(np.int64)
    if len(np.unique(np.sort(f, axis=1), axis=0)) != len(f):
        raise ValueError("Duplicate faces")
    q = p[f]
    sides = np.roll(q, -1, axis=1) - q
    lengths = norm(sides)
    normal = np.cross(sides[:, 0], sides[:, 1])
    area2 = norm(normal)
    if not np.isfinite(area2).all() or np.any(area2 <= 0):
        raise ValueError("Degenerate triangle or invalid coordinates")
    angles = np.degrees(
        np.arctan2(area2[:, None], -(sides * np.roll(sides, 1, axis=1)).sum(2))
    )
    return p, f, normal / area2[:, None], area2, lengths, angles.min(1)


def uv_derivative(p, f, uv):
    # Row-vector derivative in mm per UV unit, respecting corner seams.
    uv = np.asarray(uv, float)
    if uv.shape != (len(f), 3, 2) or not np.isfinite(uv).all():
        raise ValueError("Expected per-corner UVs")
    d = uv[:, 1:] - uv[:, :1]
    det = np.linalg.det(d)
    good = np.abs(det) > 1e-14
    s = np.full((len(f), 2, 3), np.nan)
    q = p[f[good]]
    s[good] = np.linalg.solve(d[good], q[:, 1:] - q[:, :1])
    return s, det


def stats(v):
    v = np.asarray(v)
    ids = np.flatnonzero(np.isfinite(v))
    if not len(ids):
        return None
    clipped = v[ids]
    return {
        "n": len(ids),
        "p50": float(np.median(clipped)),
        "p95": float(np.percentile(clipped, 95)),
        "max": float(clipped.max()),
        "worst_index": int(ids[clipped.argmax()]),
    }


def fold_ratio(x, y):
    return np.maximum(x / y, y / x)


def screen(base, new, *, angle, ratio, pinch, tolerance_mm):
    if (
        not np.isfinite([angle, ratio, pinch, tolerance_mm]).all()
        or not 0 < angle <= 180
        or ratio <= 1
        or not 0 < pinch < 60
        or tolerance_mm < 0
    ):
        raise ValueError("Invalid screening limits")
    a, f, n0, area0, l0, small0 = sample(base)
    b, g, n1, area1, l1, small1 = sample(new)
    if a.shape != b.shape or not np.array_equal(f, g):
        raise ValueError("Different topology, corner order or triangulation")
    mask = base["protected"]
    if mask.dtype.kind != "b" or mask.shape != (len(a),) or not mask.any():
        raise ValueError("Expected nonempty boolean protected mask")
    delta = norm(b - a)
    protected = np.where(mask, delta, np.nan)
    excess = mask & (delta > tolerance_mm)
    # Match shared edges by vertex index. Preserve separate UV corners.
    pairs = np.stack([f, np.roll(f, -1, axis=1)], axis=-1).reshape(-1, 2)
    edges, inv, count = np.unique(
        np.sort(pairs, axis=1), axis=0, return_inverse=True, return_counts=True
    )
    order = np.argsort(inv.ravel())
    shared = count == 2
    first = (np.cumsum(count) - count)[shared]
    j, k = order[first], order[first + 1]
    wrong_winding = pairs[j, 0] == pairs[k, 0]
    j, k = j // 3, k // 3

    def bends(n):
        return np.degrees(np.arccos(np.clip((n[j] * n[k]).sum(1), -1, 1)))

    old, now = bends(n0), bends(n1)

    def face_max(values):
        peak = np.zeros(len(f))
        np.maximum.at(peak, j, values)
        np.maximum.at(peak, k, values)
        return peak

    sharp = face_max(now)
    change = face_max(abs(now - old))
    turn = (n0 * n1).sum(1) < 0
    area = fold_ratio(area0, area1)
    length = fold_ratio(l0, l1).max(1)
    flags = {
        "sharp": sharp >= angle,
        "bend_change": change >= angle,
        "pinched": small1 < pinch,
        "new_pinch": (small1 < pinch) & (small0 >= pinch),
        "normal_rotation_over_90": turn,
        "area_change": area >= ratio,
        "edge_change": length >= ratio,
    }
    report = {
        "vertices": len(a),
        "faces": len(f),
        "boundary_edges": int(sum(count == 1)),
        "nonmanifold_edges": int(sum(count > 2)),
        "winding_conflicts": int(wrong_winding.sum()),
        "shared_edges": len(j),
        "bend_before_deg": stats(old),
        "bend_after_deg": stats(now),
        "bend_change_deg": stats(abs(now - old)),
        "displacement_mm": stats(delta),
        "protected_mm": stats(protected),
        "protected_outside": int(excess.sum()),
        "area_factor": stats(area),
        "edge_factor": stats(length),
        "uv": None,
        "limits": {
            "angle_deg": angle,
            "ratio": ratio,
            "pinch_deg": pinch,
            "tolerance_mm": tolerance_mm,
        },
    }
    if len(j):
        report["worst_bend_edge"] = edges[shared][now.argmax()].tolist()
    if "uv" in base and "uv" in new:
        u0, d0 = uv_derivative(a, f, base["uv"])
        u1, d1 = uv_derivative(b, f, new["uv"])
        # Compare lengths along the same UV directions, including rotated anisotropy.
        ok = np.isfinite(u0).all((1, 2)) & np.isfinite(u1).all((1, 2))
        uv = np.full(len(f), np.nan)
        if ok.any():
            transform = np.linalg.pinv(u0[ok]) @ u1[ok]
            s = np.linalg.svd(transform, compute_uv=False)
            uv[ok] = np.maximum(s[:, 0], 1 / np.maximum(s[:, 1], 1e-30))
        flags["uv_stretch"] = uv >= ratio
        flags["uv_orientation_change"] = d0 * d1 < 0
        flags["uv_edited"] = np.any(base["uv"] != new["uv"], axis=(1, 2))
        flags["uv_unmeasured"] = ~np.isfinite(uv)
        report["uv"] = {
            "stretch_factor": stats(uv),
            "changed_corners": int(np.any(base["uv"] != new["uv"], axis=2).sum()),
        }
    report["flags"] = {
        key: {"count": int(v.sum()), "sample_faces": np.flatnonzero(v)[:16].tolist()}
        for key, v in flags.items()
    }
    risk = np.zeros(len(a), dtype=int)
    for name, v in flags.items():
        level = 1 if name.startswith("uv") or name.endswith("_change") else 2
        np.maximum.at(risk, f[v].ravel(), level)
    risk[excess] = 3
    report["status"] = (
        "review"
        if (
            risk.any()
            or not len(j)
            or wrong_winding.any()
            or (count > 2).any()
            or report["uv"] is None
        )
        else "no_flags"
    )
    return report, b, f, risk


def write_map(path, p, f, risk):
    colors = np.array([[153, 171, 184], [255, 182, 32], [245, 64, 46], [212, 40, 255]])
    with path.open("x", encoding="ascii") as out:
        out.write(
            f"ply\nformat ascii 1.0\ncomment coordinates in mm\nelement vertex {len(p)}\n"
        )
        out.write("property double x\nproperty double y\nproperty double z\n")
        out.write("property uchar red\nproperty uchar green\nproperty uchar blue\n")
        out.write(
            f"element face {len(f)}\nproperty list uchar int vertex_indices\nend_header\n"
        )
        np.savetxt(out, np.c_[p, colors[risk]], fmt="%.12g %.12g %.12g %d %d %d")
        np.savetxt(out, f, fmt="3 %d %d %d")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ["base", "new", "output"]:
        cli.add_argument(key, type=Path)
    for key in ["angle", "ratio", "pinch", "tolerance-mm"]:
        cli.add_argument("--" + key, type=float, required=True)
    args = cli.parse_args()
    with (
        np.load(args.base, allow_pickle=False) as base,
        np.load(args.new, allow_pickle=False) as new,
    ):
        report, p, f, risk = screen(
            base,
            new,
            angle=args.angle,
            ratio=args.ratio,
            pinch=args.pinch,
            tolerance_mm=args.tolerance_mm,
        )
    args.output.mkdir(parents=True, exist_ok=False)
    write_map(args.output / "risk.ply", p, f, risk)
    (args.output / "report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False), encoding="utf-8"
    )
    print(report["status"])
    raise SystemExit(2 if report["status"] == "review" else 0)
