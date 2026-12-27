"""Preflight without Blender, motion files or a mesh. Lengths and target in mm, straight bend 0°."""

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from coupling import angle_domain, conditioned, violation


def probe(a, b, c, d, first=None, second=None):
    """Free swivel, fixed length. Does not choose bend directions or predict contact or skin."""
    if not all(math.isfinite(v) and v > 0 for v in (a, b, c, d)):
        raise ValueError("Нужны положительные длины звеньев и расстояние между концами.")
    if not all(math.isfinite(v) and 0 <= v <= 180 for v in (first, second) if v is not None):
        raise ValueError("Сгиб измеряется от прямой линии в пределах 0–180°.")
    if second is not None and first is None:
        raise ValueError("Для проверки пары задайте оба сгиба.")

    def span(result):
        ok, left, right = result
        return [round(float(left), 5), round(float(right), 5)] if ok else None

    ext = a + b + c
    low = max(0.0, 2 * max(a, b, c) - ext)
    row = {
        "reachable": low <= d <= ext,
        "distance_mm": [low, ext],
        "gap_mm": max(low - d, d - ext, 0.0),
        "first_deg": span(angle_domain(d, a, b, c)),
        "second_deg": span(angle_domain(d, c, b, a)),
    }
    row["compatible"] = row["reachable"]
    if first is not None:
        if math.isclose(a, b, abs_tol=1e-10, rel_tol=0.0) and first == 180.0:
            limits = [0.0, 180.0] if abs(c - d) < 1e-8 else None
        else:
            limits = span(conditioned(d, a, b, c, first))
        row["given_first_deg"] = limits
        row["compatible"] = bool(row["reachable"] and limits is not None)
    if second is not None:
        row["pair_gap_mm"] = float(violation(d / 1000, a / 1000, b / 1000, c / 1000, first, second))
        row["compatible"] = bool(row["compatible"] and row["pair_gap_mm"] < 1e-6)
    return row


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="Три звена в пространстве. Длины и расстояние в мм, сгиб в градусах от прямой."
    )
    p.add_argument("length", type=float, nargs=3, metavar="L")
    p.add_argument("distance", type=float, metavar="D")
    p.add_argument("--first", type=float, help="Сгиб локтя или колена")
    p.add_argument("--second", type=float, help="Сгиб запястья или скакательного сустава")
    args = p.parse_args()
    try:
        report = probe(*args.length, args.distance, args.first, args.second)
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(report, allow_nan=False))
    raise SystemExit(0 if report["compatible"] else 1)
