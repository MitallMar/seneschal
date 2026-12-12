"""Bidirectional point-cloud distances after explicit unit and axis conversion."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


def vertices(file, key, scale):
    if file.suffix.lower() == ".npz":
        with np.load(file, allow_pickle=False) as src:
            data = src[key]
    elif file.suffix.lower() == ".npy":
        data = np.load(file, allow_pickle=False)
    elif file.suffix.lower() == ".json":
        data = json.loads(file.read_text(encoding="utf-8-sig"))
    else:
        raise ValueError("Use JSON, NPY or NPZ")
    v = np.asarray(data, dtype=float) * scale
    if (
        v.ndim != 2
        or v.shape[1] != 3
        or len(v) < 1
        or not np.isfinite(v).all()
        or scale <= 0
    ):
        raise ValueError("Need finite N by 3 points and positive scale")
    return v


def compare(src, dst, tol):
    d, idx = cKDTree(dst).query(src, k=2)
    a = d[:, 0]
    return {
        "count": len(src),
        "p50_mm": float(np.median(a)),
        "p95_mm": float(np.percentile(a, 95)),
        "max_mm": float(a.max()),
        "outside": int((a > tol).sum()),
        "multiple_within": int((d[:, 1] <= tol).sum()),
        "reused_nearest": int(len(src) - len(np.unique(idx[:, 0]))),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("target", type=Path)
    cli.add_argument("--keys", nargs=2, default=["V", "V"])
    cli.add_argument(
        "--mm",
        type=float,
        nargs=2,
        required=True,
        help="mm per coordinate, source then target",
    )
    cli.add_argument(
        "--axes",
        type=int,
        nargs=3,
        required=True,
        help="signed source columns in target order, e.g. 1 -2 3",
    )
    cli.add_argument(
        "--tolerance", type=float, required=True, help="maximum distance in mm"
    )
    args = cli.parse_args()
    axes = np.asarray(args.axes)
    if (
        sorted(abs(axes)) != [1, 2, 3]
        or not np.isfinite(args.tolerance)
        or args.tolerance < 0
    ):
        cli.error("Invalid axes or tolerance")
    a, b = [vertices(*x) for x in zip((args.source, args.target), args.keys, args.mm)]
    a = a[:, abs(axes) - 1] * np.sign(axes)
    out = {
        "tolerance_mm": args.tolerance,
        "axes": args.axes,
        "mm_per_unit": args.mm,
        "source_to_target": compare(a, b, args.tolerance),
        "target_to_source": compare(b, a, args.tolerance),
    }
    print(json.dumps(out, indent=2))
    raise SystemExit(
        int(any(out[k]["outside"] for k in ("source_to_target", "target_to_source")))
    )
