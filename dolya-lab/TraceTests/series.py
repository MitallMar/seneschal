"""Check the Route05 matrix and repeat named rows with a trusted local build."""
import argparse
from collections import Counter
import json
from pathlib import Path
import statistics
import subprocess

MATRIX = {"site": (range(4200, 4230), (0, 40, 75, 100)),
          "layer": (range(2520, 2524), (0, 75, 100))}
TREATMENTS = ["Original", "Ford", "Deck", "Anchor", "Clear", "Widen", "Stairway", "Omit"]


def check(file):
    rows = {}
    for line in file.read_text(encoding="utf-8-sig").splitlines():
        obj = json.loads(line)
        key = kind, seed, pressure = obj["kind"], obj["seed"], obj["pressure"]
        assert key not in rows, key
        rows[key] = obj
        if "error" in obj or not obj["accepted"]:
            print("REJECT", key, obj.get("error", obj.get("failures")))
            continue
        assert obj["failures"] == 0, key
        assert obj["minPaths"] >= (2 if kind == "layer" else 1), key
        assert len(obj["lengths"]) == (6 if kind == "layer" else 16), key
        assert all(m > 0 for m in obj["lengths"]), key
        edits = sum(t != 0 for _, t in obj["sites"])
        assert edits == obj["changes"], key
        assert bool(edits) == (obj["before"] != obj["after"]), key
        assert bool(edits) == bool(obj["closed"] + obj["alternatives"] + obj["missing"]), key
        assert all(t in (0, 7, (1, 2, 3, 3, 4, 5, 6)[h]) for h, t in obj["sites"]), key
    expected = {(k, s, p) for k, (seeds, pressures) in MATRIX.items() for s in seeds for p in pressures}
    assert rows.keys() == expected, rows.keys() ^ expected
    for kind, (seeds, pressures) in MATRIX.items():
        changes = Counter()
        for pressure in pressures:
            group = [rows[kind, s, pressure] for s in seeds if rows[kind, s, pressure].get("accepted")]
            changes.update(TREATMENTS[t] for r in group for _, t in r["sites"] if t)
            if group:
                print(kind, pressure, "accepted", len(group), "repaired", sum(r["changes"] > 0 for r in group),
                      "edits/closed/short", *(sum(r[f] for r in group) for f in ("changes","closed","alternatives")),
                      "median ms", statistics.median(r["ms"] for r in group),
                      "max edits", max((r["changes"], r["seed"]) for r in group))
        print(kind, dict(changes))
    return rows


def replay(root, rows, key):
    kind, s, p = key.split("/")
    seed, pressure = int(s), int(p)
    record = rows[kind, seed, pressure]
    args = ["--layer"] if kind == "layer" else ["--surface", str(root/"14.d3")]
    run = subprocess.run([str(root/"TraceGenerate.exe"), *args, "--seed", str(seed),
                          "--pressure", str(pressure), "--brief"], capture_output=True, timeout=120)
    if run.returncode == 2:
        print("ERROR", key, run.stderr.decode("utf-8", errors="replace"))
        assert "error" in record
        return
    assert run.returncode in (0, 3)
    obj = json.loads(run.stdout)
    assert obj["accepted"] == (run.returncode == 0)
    for field in obj.keys() - {"ms"}:
        assert record[field] == obj[field], (key, field)
    print("MATCH", key, obj["after"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    cli = argparse.ArgumentParser()
    cli.add_argument("file", type=Path)
    cli.add_argument("--build", type=Path)
    cli.add_argument("--repeat", action="append", default=[])
    args = cli.parse_args()
    records = check(args.file)
    for case in args.repeat:
        replay(args.build.resolve(), records, case)
