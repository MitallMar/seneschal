"""Offline PIE acceptance. Input decimals are exact rational numbers."""
import json
import sys
from fractions import Fraction
from itertools import groupby

ROUTE = (106, 150, 200, 260, 350, 460, 600, 700, 800, 950, 1100, 1500,
         1750, 2000, 2500, 3000, 3250, 3500, 3750, 4000, 4250, 4500,
         5250, 6000, 6500, 106)
LEVELS = range(8)
PLAN = {f"auto{i}_{y}": (y, -1) for i, y in enumerate(ROUTE)}
PLAN.update({f"{kind}{i}": (106, i) for kind in ("index", "lit", "base")
             for i in LEVELS})
MASKS = ("111", "100", "010", "001", "110", "101", "011", "101")


def check(series):
    samples = series.get("samples") or []
    rows = {r.get("name"): r for r in samples}
    if (series.get("viewport") not in ([1185, 484], [1014, 512])
            or len(samples) != len(PLAN) or rows.keys() != PLAN.keys()):
        return "PLAN", None

    for name, (y, _) in PLAN.items():
        row = rows[name]
        cm = row.get("cm") or []
        if (len(cm) < 2 or cm[1] is None or abs(cm[1] - y) * 100 > 1
                or row.get("fov") != 22 or (row.get("settle_ms") or 0) < 100):
            return "CAMERA", None

    stats = {}
    auto = []
    for name, (_, forced) in PLAN.items():
        row = rows[name]
        lod = row.get("predict")
        vector = row.get("render") or []
        if (lod not in LEVELS or row.get("after") != lod
                or len(vector) != 6 or vector != row.get("render_after")
                or vector[:2] != [lod, lod] or row.get("forced") != forced):
            return "LOD", None
        pair = vector[2:4]
        if None in pair or stats.setdefault(lod, pair) != pair:
            return "LOD", None
        if forced == -1:
            auto.append(lod)
        elif lod != forced:
            return "LOD", None
    if auto[-1] != 0 or [k for k, _ in groupby(auto[:-1])] != list(LEVELS):
        return "LOD", None

    for name, row in rows.items():
        if name.startswith("lit"):
            continue
        rgb = row.get("median_rgb") or []
        if len(rgb) != 3 or None in rgb:
            return "COLOR", None
        peak = max(rgb)
        mask = "".join("1" if c * 100 > 65 * peak else "0" for c in rgb)
        lod = int(row["predict"])
        if (peak <= 70 or mask != MASKS[lod]
                or (lod in (5, 7) and (peak > 150) != (lod == 5))):
            return "COLOR", None

    for name, row in rows.items():
        active = int(not name.startswith("base"))
        weight, exists = row["render"][4:]
        if row.get("curve") != active or weight != 10000 * active or exists != 1:
            return "DRIVER", None

    spans = []
    edges = series.get("edges") or {}
    for i in LEVELS:
        index = edges.get(f"index{i}") or []
        base = edges.get(f"base{i}") or []
        if len(index) != 2 or len(base) != 2 or None in index + base:
            return "SHAPE", None
        left, right = index
        if base[0] - left <= 20 or right - base[1] <= 20:
            return "SHAPE", None
        spans.append(int(right - left + 1))
    return "OK", spans


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8-sig") as source:
        series_list = json.load(source, parse_float=Fraction)
    results = {}
    for series in series_list:
        code, spans = check(series)
        results[series["id"]] = {"code": code, "spans": spans}
    print(json.dumps(results))
