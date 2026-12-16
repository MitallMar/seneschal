"""Offline summary of Bench59 wind captures, following wind/scorewind.py."""
import json
import math
import statistics
import sys
from decimal import Decimal


def require(condition):
    if not condition:
        raise ValueError("Invalid measurement")


def number(value):
    require(type(value) in (int, float, Decimal) and math.isfinite(value))
    return Decimal(str(value))


def check_camera(camera):
    require(isinstance(camera, list) and len(camera) == 220)
    previous = None
    # Commands 80..169 take effect on ticks 81..170.
    for index in range(80, 171):
        row = camera[index]
        require(isinstance(row, list) and len(row) == 6)
        _, time, actual, size, target, _ = row
        time = number(time)
        require(size == [2046, 1280])
        require(isinstance(actual, list) and len(actual) == 6)
        require(abs(number(actual[5]) - Decimal("40.73488")) < Decimal("0.001"))
        if previous is not None:
            # Multiply by 30 to avoid approximating the repeating fraction.
            require(abs((time - previous) * 30 - 1) < Decimal("0.003"))
            for command, measured in zip(commands, actual[:5], strict=True):
                require(abs(number(command) - number(measured)) < Decimal("0.03"))
        previous = time
        if index < 170:
            require(isinstance(target, list) and len(target) == 5)
            commands = target


def profile(rows):
    require(isinstance(rows, list) and len(rows) == 93)
    header = rows[0]
    require(isinstance(header, list) and header == rows[-2])
    require(header.count("GPUTime") == 1)
    column = header.index("GPUTime")
    values = []
    for row in rows[1:-2]:
        require(isinstance(row, list) and len(row) == len(header))
        cell = row[column]
        require(not isinstance(cell, bool))
        value = float(cell)
        require(math.isfinite(value) and value >= 0)
        values.append(value)
    values.sort()
    # Keep the original scorer's float rounding and nearest-rank P95.
    gpu = round(statistics.median(values), 4)
    require(math.isfinite(gpu))
    return gpu, values[85]


def overflows(samples):
    require(isinstance(samples, list) and len(samples) == 20)
    count = 0
    for sample in samples:
        flags = sample["OVERFLOW_FLAGS"]
        require(type(flags) in (int, str))
        count += int(flags) != 0
    return count


def summarize(item):
    try:
        check_camera(item["camera"])
        gpu, p95 = profile(item["csv"])
        overflow = overflows(item["vsm"])
        trace = item["insights"]
        count = trace["gpu_frame_count"]
        require(trace["metric"] == "gpuwork_union")
        require(type(count) is int and 87 <= count <= 93)
        p50 = number(trace["gpu_time_ms"]["p50"])
        require(p50 >= 0)
        delta = abs(Decimal(str(gpu)) - p50)
        status = "review" if delta > Decimal("0.15") else "ok"
        return dict(status=status, gpu=gpu, p95=p95, overflow=overflow)
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return dict(status="invalid", gpu=None, p95=None, overflow=None)


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8-sig") as f:
        batch = json.load(f, parse_float=Decimal)
    print(json.dumps({row["key"]: summarize(row) for row in batch}, allow_nan=False))
