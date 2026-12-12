"""Compare graph connectivity from exported source/build pin pairs, read-only."""

import argparse
import json
from collections import Counter
from pathlib import Path


def routes(graphs, allowed):
    if not isinstance(graphs, dict) or not graphs:
        raise ValueError("Missing graph export")
    result = Counter()
    for graph, pairs in graphs.items():
        edges = []
        if not graph or not isinstance(pairs, list) or not pairs:
            raise ValueError("Empty graph")
        for pair in pairs:
            if (
                not isinstance(pair, list)
                or len(pair) != 2
                or not all(isinstance(s, str) and s.strip() for s in pair)
            ):
                raise ValueError("Invalid pin pair")
            edges.append(tuple(pair))
        for g, pin in allowed:
            if g != graph:
                continue
            ins = [edge for edge in edges if edge[1] == pin]
            outs = [edge for edge in edges if edge[0] == pin]
            if (
                len(ins) == len(outs) == 1
                and ins[0] != outs[0]
                and ins[0][0] != outs[0][1]
            ):
                edges.remove(ins[0])
                edges.remove(outs[0])
                edges.append((ins[0][0], outs[0][1]))
        result.update((graph, s, t) for s, t in edges)
    return result


def compare(report, skip):
    if not isinstance(report, dict) or not report:
        raise ValueError("Empty export")
    labels = set()
    for rig, item in report.items():
        for key in ("source", "build"):
            for name, pairs in item[key].items():
                for pair in pairs:
                    labels.update((rig, name, pin) for pin in pair)
    if not set(skip) <= labels:
        raise ValueError("Unknown reroute pin")
    result = {}
    for rig, item in report.items():
        allowed = [(g, p) for r, g, p in skip if r == rig]
        a, b = [routes(item[k], allowed) for k in ("source", "build")]
        result[rig] = {
            "source": a.total(),
            "build": b.total(),
            "missing": sorted((a - b).elements()),
            "extra": sorted((b - a).elements()),
            "equal": a == b,
        }
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("export", type=Path)
    cli.add_argument(
        "--pass-pin",
        nargs=3,
        action="append",
        default=[],
        metavar=("RIG", "GRAPH", "PIN"),
    )
    a = cli.parse_args()
    result = compare(
        json.loads(a.export.read_text(encoding="utf-8-sig")),
        [tuple(x) for x in a.pass_pin],
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(int(not all(i["equal"] for i in result.values())))
