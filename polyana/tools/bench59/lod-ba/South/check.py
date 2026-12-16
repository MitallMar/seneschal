"""Проверка лабораторных серий PIE по имени кадра."""
import json
import sys
from fractions import Fraction

ROUTE = (106, 150, 200, 260, 350, 460, 600, 700, 800, 950, 1100, 1500,
         1750, 2000, 2500, 3000, 3250, 3500, 3750, 4000, 4250, 4500,
         5250, 6000, 6500, 106)
AUTO = {f"auto{i}_{y}": y for i, y in enumerate(ROUTE)}
PLAN = AUTO | {f"{mode}{i}": 106 for mode in ("index", "base", "lit")
               for i in range(8)}
MASKS = (7, 4, 2, 1, 6, 5, 3, 5)


def numeric(values, size):
    return (isinstance(values, list) and len(values) == size
            and all(isinstance(v, (int, Fraction)) for v in values))


def color_ok(rgb, level):
    if not numeric(rgb, 3):
        return False
    peak = max(rgb)
    mask = sum(bit for bit, v in zip((4, 2, 1), rgb) if 100*v > 65*peak)
    return (peak > 70 and mask == MASKS[level]
            and (level not in (5, 7) or (peak > 150) == (level == 5)))


def check(series):
    samples = series.get("samples") or []
    rows = {r.get("name"): r for r in samples}
    if (series.get("viewport") not in ([1185, 484], [1014, 512])
            or len(samples) != len(PLAN) or rows.keys() != PLAN.keys()):
        return "PLAN", None

    for name, y in PLAN.items():
        row = rows[name]
        cm = row.get("cm") or []
        if (len(cm) < 2 or cm[1] is None or 100*abs(cm[1]-y) > 1
                or row.get("fov") != 22 or (row.get("settle_ms") or 0) < 100):
            return "CAMERA", None

    stats = {}
    route = []
    for name in PLAN:
        row = rows[name]
        render = row.get("render")
        if (not isinstance(render, list) or len(render) != 6
                or render != row.get("render_after") or not numeric(render[:4], 4)):
            return "LOD", None
        actual, prediction, tris, verts = render[:4]
        if (actual not in range(8) or actual != prediction
                or actual != row.get("predict") or actual != row.get("after")
                or stats.setdefault(actual, (tris, verts)) != (tris, verts)):
            return "LOD", None
        if name in AUTO:
            if row.get("forced") != -1:
                return "LOD", None
            route.append(actual)
        elif row.get("forced") != actual or actual != int(name[-1]):
            return "LOD", None
    if list(dict.fromkeys(route)) != list(range(8)) or route[-1] != 0:
        return "LOD", None

    for name, row in rows.items():
        if not name.startswith("lit") and not color_ok(row.get("median_rgb"), int(row["predict"])):
            return "COLOR", None

    for name, row in rows.items():
        active = int(not name.startswith("base"))
        if row.get("curve") != active or row["render"][4:] != [10000*active, 1]:
            return "DRIVER", None

    edges = series.get("edges") or {}
    spans = []
    for i in range(8):
        index, base = edges.get(f"index{i}"), edges.get(f"base{i}")
        if not numeric(index, 2) or not numeric(base, 2):
            return "SHAPE", None
        left, right = index
        if base[0]-left <= 20 or right-base[1] <= 20:
            return "SHAPE", None
        width = right-left+1
        spans.append(int(width) if width.denominator == 1 else float(width))
    return "OK", spans


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8-sig") as source:
        series_list = json.load(source, parse_float=Fraction)
    result = {}
    for series in series_list:
        code, spans = check(series)
        result[series["id"]] = {"code": code, "spans": spans}
    print(json.dumps(result))
