"""Check the complete batch before emitting any JSON."""
import json
import sys
from decimal import Decimal
from itertools import groupby

PHASES = ("start", "slow", "ramp", "walk", "stop")
LIMITS = {"slow": (3, Decimal("3.5")), "walk": (4, Decimal("4.5"))}


def require(test):
    if not test:
        raise ValueError("Invalid gait data")


def numeric(value):
    return type(value) is int or isinstance(value, Decimal) and value.is_finite()


def check(runs):
    require(isinstance(runs, list))
    results = {}
    for run in runs:
        require(isinstance(run, dict))
        key, floor, frames = run["id"], run["floor"], run["frames"]
        require(isinstance(key, str) and key not in results)
        require(isinstance(run["variant"], str) and numeric(run["offset"]))
        require(numeric(floor) and isinstance(frames, list))
        previous = None
        for row in frames:
            require(isinstance(row, list) and len(row) == 7)
            number, time, phase, *coords = row
            require(type(number) is int and numeric(time) and all(map(numeric, coords)))
            require(previous is None or previous < time)
            previous = time

        speeds, stats = {}, {}
        ok = True
        blocks = groupby(frames, key=lambda row: row[2])
        for expected, (name, group) in zip(PHASES, blocks, strict=True):
            rows = list(group)
            require(name == expected and len(rows) >= 2)
            depth = count = 0
            frame = side = None
            for number, _, _, _, _, left, right in rows:
                penetration = floor - min(left, right)
                if penetration > Decimal("0.5"):
                    count += 1
                if penetration > depth:
                    depth, frame = penetration, number
                    side = "L" if left <= right else "R"
            stats[name] = dict(depth=float(depth), frame=frame, side=side, count=count)
            ok = ok and count == 0
            if name in LIMITS:
                distance = sum(Decimal((b[3]-a[3])**2 + (b[4]-a[4])**2).sqrt()
                               for a, b in zip(rows, rows[1:]))
                speed = distance * Decimal("0.036") / (rows[-1][1] - rows[0][1])
                speeds[name] = float(speed)
                low, high = LIMITS[name]
                ok = ok and low <= speed <= high
        results[key] = dict(kmh=speeds, phases=stats, ok=ok)
    return results


if __name__ == "__main__":
    try:
        with open(sys.argv[1], encoding="utf-8") as source:
            data = json.load(source, parse_float=Decimal)
        print(json.dumps(check(data), allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, IndexError) as error:
        sys.exit(str(error))
