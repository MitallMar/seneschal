"""Среднее медиан. В каждой серии одинаковый вес у трёх контролей G200."""

import json, statistics as st
from pathlib import Path

root = Path(__file__).resolve().parent
data = json.loads((root / "data.json").read_text())
metrics = ["gpu", "shadow", "wind", "frame", "p95", "invalid", "busy"]


def mean(rows):
    assert rows
    return {k: st.mean(x[k] for x in rows) for k in metrics}


def line(label, values):
    print(label, *[round(values[k], 3) for k in metrics])


for v in [0, 1]:
    print("view", v, *metrics)
    groups = {}
    for x in data:
        if x["key"].startswith("grass"):
            continue
        if x["view"] == v:
            groups.setdefault(x["mode"] + str(x["trees"]), []).append(x)
    avg = {}
    for name in sorted(groups):
        pair = []
        for tag in ("direct", "reverse"):
            window = [x for x in groups[name] if x["key"].startswith(tag)]
            assert len(window) == (3 if name == "G200" else 1)
            pair.append(mean(window))
        avg[name] = pair
        line(name, mean(pair))
    for a, b in (
        ("G200", "L200"),
        ("L200", "D200"),
        ("D200", "F200"),
        ("G200", "F200"),
        ("G200", "H200"),
        ("H200", "D200"),
        ("G0", "G200"),
        ("G200", "G783"),
        ("H0", "H200"),
        ("H200", "H783"),
    ):
        d = [{k: y[k] - x[k] for k in metrics} for x, y in zip(avg[a], avg[b])]
        line(f"{b}-{a} ({d[0]['gpu']:+.2f}/{d[1]['gpu']:+.2f})", mean(d))

extra = [r for r in data if r["key"].startswith("grass")]
for v, modes in [(1, ["H0", "H200", "H783"]), (0, ["G200", "L200", "D200", "F200"])]:
    print("repeat", v, *metrics)
    for name in modes:
        rows = [
            r for r in extra if r["view"] == v and r["mode"] + str(r["trees"]) == name
        ]
        line(name, mean(rows))
