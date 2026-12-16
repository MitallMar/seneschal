"""Offline Bench59 wind capture summary."""
import json
import math
import statistics
import sys
from decimal import Decimal as D
from itertools import pairwise


def require(condition):
    if not condition:
        raise ValueError("Invalid capture")


def number(value):
    require(type(value) in (int, float, D) and math.isfinite(value))
    return D(str(value))


def check_camera(camera):
    require(isinstance(camera, list) and len(camera) == 220)
    samples = camera[80:171]
    for row in samples:
        require(isinstance(row, list))
        _, time, actual, size, target, _ = row
        require(size == [2046, 1280])
        require(isinstance(actual, list) and len(actual) == 6)
        require(isinstance(target, list) and len(target) == 5)
        require(abs(number(actual[-1]) - D("40.73488")) < D("0.001"))
    for prev, curr in pairwise(samples):
        # The requested pose takes effect on the following tick.
        dt = number(curr[1]) - number(prev[1])
        require(abs(30 * dt - 1) < D("0.003"))
        for wanted, measured in zip(prev[4], curr[2]):
            require(abs(number(wanted) - number(measured)) < D("0.03"))


def profile(raw):
    require(isinstance(raw, list) and len(raw) == 93)
    header = raw[0]
    require(isinstance(header, list) and header == raw[-2])
    require(header.count("GPUTime") == 1)
    column = header.index("GPUTime")
    values = []
    for row in raw[1:-2]:
        require(isinstance(row, list) and len(row) == len(header))
        value = row[column]
        require(not isinstance(value, bool))
        ms = float(value)
        require(math.isfinite(ms) and ms >= 0)
        values.append(ms)
    values.sort()
    return round(statistics.median(values), 4), values[85]


def count_overflows(rows):
    require(isinstance(rows, list) and len(rows) == 20)
    count = 0
    for row in rows:
        flags = row["OVERFLOW_FLAGS"]
        require(type(flags) in (str, int))
        count += int(flags) != 0
    return count


def summarize(item):
    try:
        check_camera(item["camera"])
        gpu, p95 = profile(item["csv"])
        overflow = count_overflows(item["vsm"])
        trace = item["insights"]
        require(trace["metric"] == "gpuwork_union")
        frames = trace["gpu_frame_count"]
        require(type(frames) is int and 87 <= frames <= 93)
        p50 = number(trace["gpu_time_ms"]["p50"])
        require(p50 >= 0)
        review = abs(number(gpu) - p50) > D("0.15")
        return dict(status="review" if review else "ok", gpu=gpu,
                    p95=p95, overflow=overflow)
    except (ValueError, KeyError, TypeError, IndexError, ArithmeticError):
        return dict(status="invalid", gpu=None, p95=None, overflow=None)


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8-sig") as f:
        batch = json.load(f, parse_float=D)
    print(json.dumps({row["key"]: summarize(row) for row in batch}, allow_nan=False))
