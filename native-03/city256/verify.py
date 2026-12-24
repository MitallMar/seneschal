"""Validate summary + binary balances and summarize local timing logs."""
import array
import hashlib
import json
from pathlib import Path
from statistics import median
import sys

EXPECTED = "3c79ef1e3540bdfa7f42484cea2aeb51dc59788bf4bd1333c7f3960dcacd95b6"
TOTALS = (905188748, 87938429259)


def validate(path):
    data = path.read_bytes()
    if len(data) != 4_000_000 or hashlib.sha256(data).hexdigest() != EXPECTED:
        raise ValueError(f"{path}: wrong final balances")
    accounts = array.array("I", data)
    if sys.byteorder != "little":
        accounts.byteswap()
    if sum(accounts) != 1_000_000_000:
        raise ValueError(f"{path}: coin total changed")
    print(path.name, len(accounts), "accounts,", sum(accounts), "coins")


def report(path):
    groups = {}
    for line in path.read_text().splitlines():
        r = json.loads(line)
        if r["n"] != 10**9:
            continue
        if r["sha"] != EXPECTED or (r["ok"], r["volume"]) != TOTALS:
            raise ValueError("unexpected transaction result")
        group = groups.setdefault((r["k"], r["t"]), {})
        if r["run"] in group or not 0 < r["ns"] < (r["wall"] + .001) * 1e9:
            raise ValueError("duplicate or invalid time")
        group[r["run"]] = r["ns"] / 1e9
    for key, group in sorted(groups.items()):
        t = list(group.values())
        print(key, len(t), "min/median/max", min(t), median(t), max(t), "M/s", 1000 / median(t))
    for k in ("rt", "cpp"):
        if (k, 1) in groups and (k, 8) in groups:
            print(k, "speedup", median(groups[k, 1].values()) / median(groups[k, 8].values()))


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        p = Path(arg)
        if p.suffix == ".jsonl":
            report(p)
        else:
            validate(p)
