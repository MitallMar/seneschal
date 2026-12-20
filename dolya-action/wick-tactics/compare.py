"""Make the paired table from a completed tests/series.gd, for ustye/audit/pairs.py."""
import json
from pathlib import Path
import sys

source = Path(sys.argv[1])
rows = json.loads(source.read_text(encoding="utf-8-sig"))
groups = {(trial, variant) for trial in range(8) for variant in range(10)}
if len(rows) != len(groups) or {(r[0], r[1]) for r in rows} != groups:
    raise ValueError("Expected 80 distinct initial conditions")
data = []
for trial, seed, result, turn, mined, downs, lost, blocks, cuts, escaped in rows:
    data.append(dict(layout=trial % 2, start=(trial // 2) % 2, variant=seed,
                     deep=trial // 4, crystals={"won": 2, "single": 1}.get(result, 0),
                     rounds=turn, downs=downs, damage=lost))
print(json.dumps(data))
