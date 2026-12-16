import sys, json, time, re
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, "C:/Polyana/Tools/Bench59")
from trace59 import call, tool


def query(group, method, **kw):
    return tool(
        "call_tool",
        toolset_name="trace-" + group,
        tool_name="trace_" + method,
        arguments=kw,
    )


def batch(req):
    op = tool(
        "trace_open",
        file_path=str(root / "flight.utrace"),
        include_gpu=True,
        include_asset_loading=True,
        include_csv_frames=True,
    )
    t = time.perf_counter()
    result = list(call(op, *req))
    print(
        "seconds",
        round(time.perf_counter() - t, 2),
        len(result),
        len(req) + 1,
        flush=True,
    )
    if len(result) != len(req) + 1:
        raise RuntimeError("partial response")
    data = []
    for r in result:
        if r.get("isError") or "content" not in r:
            raise RuntimeError(str(r)[:300])
        data.append(json.loads(r["content"][0]["text"]))
    return data


import re

root = root / "test"
assert (root / "exit.txt").read_text() == "0"
meta, logs, cpu = batch(
    [
        query(
            "logs",
            "log_messages",
            category="LogPython",
            min_verbosity="log",
            max_messages=4000,
        ),
        query("cpu", "timing_summary", filter="Anim", top_n=32),
    ]
)
(root / "overview.json").write_text(json.dumps([meta, cpu], indent=2))
marks = {}
for x in logs["messages"]:
    m = re.search(r"A4_(BEGIN|END)_((?:slow|normal)\d)", x["message"])
    if m:
        marks.setdefault(m[2], {})[m[1]] = x["time"]
assert len(marks) == 10
req = []
for k, v in marks.items():
    args = dict(start_time=v["BEGIN"], end_time=v["END"])
    req.extend(
        [
            query("gpu", "gpu_frame_summary", budget_ms=1000 / 30, **args),
            query("assets", "asset_load_requests", **args),
        ]
    )
data = batch(req)[1:]
result = {
    k: dict(gpu=data[2 * i], assets=data[2 * i + 1], times=marks[k])
    for i, k in enumerate(marks)
}
(root / "windows.json").write_text(json.dumps(result, indent=2))
for k, v in result.items():
    print(
        k,
        v["gpu"]["gpu_frame_count"],
        v["gpu"]["gpu_time_ms"]["p50"],
        v["assets"]["total_matched"],
    )
