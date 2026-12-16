"""Compact offline export for the forest viewer."""
import json
import statistics
import sys


def summarize(item):
    records = item["camera"][80:170]
    if any(max(abs(x - y) for x, y in zip(r[2], r[4])) > .03 for r in records):
        return None
    trace = item["insights"]
    if trace["gpu_frame_count"] != 90:
        return None
    header, *rows = item["csv"]
    values = sorted(float(row[header.index("GPUTime")]) for row in rows[:90])
    gpu = statistics.median_low(values)
    delta = abs(gpu - trace["gpu_time_ms"]["p50"])
    if delta >= .15:
        return None
    return dict(status="ok", gpu=gpu, p95=values[84],
                overflow=sum(int(row["OVERFLOW_FLAGS"]) for row in item["vsm"]))


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8-sig") as f:
        batch = json.load(f)
    print(json.dumps({row["key"]: result for row in batch if (result := summarize(row))}))
