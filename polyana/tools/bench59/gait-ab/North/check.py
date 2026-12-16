"""Check gait passes. Distances are in centimetres and times in seconds."""
import json
import sys
from decimal import Decimal, localcontext
from itertools import groupby

PHASES = ("start", "slow", "ramp", "walk", "stop")
LIMITS = {"slow": (3, Decimal("3.5")), "walk": (4, Decimal("4.5"))}


def number(value):
    if type(value) is int or isinstance(value, Decimal) and value.is_finite():
        return Decimal(value)
    raise ValueError("expected finite number")


def measure(rows, floor):
    deepest = Decimal(0)
    frame = side = None
    count = 0
    for index, _, _, _, _, left, right in rows:
        depth = floor - min(left, right)
        if depth > Decimal("0.5"):
            count += 1
        if depth > deepest:
            deepest, frame = depth, index
            side = "L" if left <= right else "R"
    return dict(depth=float(deepest), frame=frame, side=side, count=count)


def speed(rows):
    length = Decimal(0)
    for a, b in zip(rows, rows[1:]):
        dx, dy = b[3] - a[3], b[4] - a[4]
        length += (dx * dx + dy * dy).sqrt()
    return length * Decimal("0.036") / (rows[-1][1] - rows[0][1])


def check(run):
    if not isinstance(run["variant"], str):
        raise ValueError("invalid variant")
    number(run["offset"])
    floor = number(run["floor"])
    frames = run["frames"]
    if not isinstance(frames, list):
        raise ValueError("invalid frames")
    previous = None
    for row in frames:
        if not isinstance(row, list) or len(row) != 7 or type(row[0]) is not int:
            raise ValueError("invalid frame")
        row[1] = number(row[1])
        row[3:] = map(number, row[3:])
        if previous is not None and row[1] <= previous:
            raise ValueError("time must increase")
        previous = row[1]

    phases, kmh = {}, {}
    ok = True
    groups = groupby(frames, key=lambda row: row[2])
    for expected, (name, group) in zip(PHASES, groups, strict=True):
        rows = list(group)
        if name != expected or len(rows) < 2:
            raise ValueError("invalid phase")
        phases[name] = measure(rows, floor)
        if phases[name]["count"]:
            ok = False
        if name in LIMITS:
            lo, hi = LIMITS[name]
            value = speed(rows)
            kmh[name] = float(value)
            if not lo <= value <= hi:
                ok = False
    return dict(kmh=kmh, phases=phases, ok=ok)


def analyze(data):
    if not isinstance(data, list):
        raise ValueError("expected list")
    results = {}
    with localcontext() as ctx:
        ctx.prec = 60
        for run in data:
            key = run["id"]
            if not isinstance(key, str) or key in results:
                raise ValueError("invalid or duplicate id")
            results[key] = check(run)
    return results


if __name__ == "__main__":
    try:
        with open(sys.argv[1], encoding="utf-8") as source:
            data = json.load(source, parse_float=Decimal)
        print(json.dumps(analyze(data), allow_nan=False))
    except (ArithmeticError, ValueError, TypeError, KeyError, IndexError, OSError) as exc:
        sys.exit(f"Invalid input: {exc}")
