"""Разметка только основных серий и повтора, без пилота и загрузки Play."""

from inspect_trace import batch, query, save, root
import re

assert (root / "exit.txt").read_text() == "0"
info, logs, gpu, loads = batch(
    [
        query(
            "logs",
            "log_messages",
            category="LogPython",
            min_verbosity="log",
            max_messages=4000,
        ),
        query("gpu", "gpu_overview", budget_ms=1000 / 30),
        query("assets", "asset_load_requests", top_n=4),
    ]
)
save("overview.json", [info, gpu, loads])
marks = {}
for x in logs["messages"]:
    m = re.search(r"S59 BW_(START|END)_((?:direct|reverse|grass)\d\d) ", x["message"])
    if m:
        row = marks.setdefault(m[2], {})
        assert m[1] not in row
        row[m[1]] = x["time"]
save("marks.json", marks)
print(info["duration_seconds"], len(marks), logs["total_matched"], flush=True)
assert len(marks) == 60 and all(v["START"] < v["END"] for v in marks.values())
req = []
for k, m in marks.items():
    a = dict(start_time=m["START"], end_time=m["END"])
    req.extend(
        [
            query("gpu", "gpu_frame_summary", budget_ms=1000 / 30, top_n=4, **a),
            query("gpu", "gpu_queues", **a),
            query("assets", "asset_load_requests", **a),
        ]
    )
data = batch(req)[1:]
result = {
    k: dict(zip(["gpu", "queues", "assets"], data[i * 3 : i * 3 + 3]))
    for i, k in enumerate(marks)
}
save("windows.json", result)
