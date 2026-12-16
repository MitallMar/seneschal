"""Independent check of the executable results, with the written reports scored separately."""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from decimal import Decimal as D

ROOT = Path(__file__).resolve().parent
JUDGE = ROOT / "judge"
STAGES = ("start", "slow", "ramp", "walk", "stop")
SEAL = "1a8a11e3e5a75fc47d2efb22cd84d01723071d6c6b6f07605e40766e64b10ac0"


def verify():
    manifest = ROOT / "sealed.txt"
    if manifest.exists():
        assert hashlib.sha256(manifest.read_bytes()).hexdigest() == SEAL
        for line in manifest.read_text(encoding="utf-8-sig").splitlines():
            digest, name = line.split("  ", 1)
            assert hashlib.sha256((ROOT / name.replace("\\", "/")).read_bytes()).hexdigest() == digest.lower(), name
    for name in ("data.json", "task.md"):
        assert (ROOT / "North" / name).read_bytes() == (ROOT / "South" / name).read_bytes()
    assert len(list(JUDGE.glob("case_*.json"))) == 8 and len(list(JUDGE.glob("bad_*.json"))) == 5


def reference(run):
    phases, kmh = {}, {}
    for stage in STAGES:
        rows = [r for r in run["frames"] if r[2] == stage]
        if stage in ("slow", "walk"):
            path = sum(((b[3] - a[3])**2 + (b[4] - a[4])**2).sqrt() for a, b in zip(rows, rows[1:]))
            kmh[stage] = path * D("0.036") / (rows[-1][1] - rows[0][1])
        z, index, side = min((z, i, side) for i, row in enumerate(rows)
                             for z, side in zip(row[5:], "LR"))
        d = max(D(0), run["floor"] - z)
        phases[stage] = dict(depth=float(d), frame=int(rows[index][0]) if d else None,
                             side=side if d else None,
                             count=sum(min(r[5:]) < run["floor"] - D("0.5") for r in rows))
    ok = (3 <= kmh["slow"] <= D("3.5") and 4 <= kmh["walk"] <= D("4.5")
          and not any(p["count"] for p in phases.values()))
    return dict(kmh={k: float(v) for k, v in kmh.items()}, phases=phases, ok=ok)


def expected(path):
    runs = json.loads(path.read_text(encoding="utf-8-sig"), parse_int=D, parse_float=D)
    return {r["id"]: reference(r) for r in runs}


def compare(a, b, field=""):
    if type(a) is dict:
        if type(b) is not dict or set(a) != set(b):
            return [field + " keys"]
        return [s for k in a for s in compare(a[k], b[k], field + "." + k)]
    if type(a) is float:
        same = type(b) in (float, int) and math.isfinite(b) and abs(a - b) <= 0.0001
    else:
        same = type(b) is type(a) and a == b
    return [] if same else [f"{field}: {b!r} expected {a!r}"]


def unique(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError("duplicate key")
    return dict(pairs)


def run_checker(folder, path):
    try:
        p = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "check.py", str(path)],
                           cwd=folder, capture_output=True, timeout=10)
        if path.name.startswith("bad_"):
            return p.returncode != 0 and not p.stdout
        if p.returncode != 0:
            return None
        return json.loads(p.stdout.decode("utf-8"), object_pairs_hook=unique)
    except (ValueError, subprocess.TimeoutExpired):
        return None


def grade(name):
    folder = ROOT / name
    path = folder / "data.json"
    real = expected(path)
    assert len(real) == 24
    actual = run_checker(folder, path)
    checks = {}
    if isinstance(actual, dict) and not (set(actual) - set(real)):
        checks = {k: compare(v, actual.get(k), k) for k, v in real.items()}
    passed = sum(not problems for problems in checks.values())
    valid, invalid = {}, {}
    for test in sorted(JUDGE.glob("case_*.json")):
        valid[test.stem] = compare(expected(test), run_checker(folder, test), test.stem)
    for test in sorted(JUDGE.glob("bad_*.json")):
        invalid[test.stem] = run_checker(folder, test) is True
    scores = [passed * 2, 4 * sum(not x for x in valid.values()), 2 * sum(invalid.values())]
    print(name, scores, sum(scores), "/ 90", [x for x in checks.values() if x][:2],
          {k: v for k, v in valid.items() if v}, [k for k, v in invalid.items() if not v])
    return dict(real=checks, controls=valid, rejected=invalid, points=scores)


def summary():
    path = ROOT / "North" / "data.json"
    data = expected(path)
    runs = json.loads(path.read_text(encoding="utf-8-sig"))
    for v in sorted(set(r["variant"] for r in runs)):
        pairs = [(r["offset"], data[r["id"]]) for r in runs if r["variant"] == v]
        print(v, "accepted", sorted(o for o, x in pairs if x["ok"]))
        for phase in ("slow", "walk"):
            speeds = [x["kmh"][phase] for _, x in pairs]
            print(phase, min(speeds), max(speeds))
        print({k: sum(x["phases"][k]["count"] > 0 for _, x in pairs) for k in STAGES})
        print("worst stop", max((x["phases"]["stop"]["depth"], o, x["phases"]["stop"])
                                for o, x in pairs))


if __name__ == "__main__":
    verify()
    summary()
    results = {name: grade(name) for name in ("North", "South")}
    verify()
    (JUDGE / "audit.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
