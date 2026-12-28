"""One analysis per snapshot, scope and implementation. Outputs are lab-local."""

import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse
import hashlib
import json
import os
import tempfile
from collections import Counter

import checks
from stage import HERE, LAB, digest, inside, js, label, require, verify


def encode(o):
    return json.dumps(
        o, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2
    ).encode("utf-8")


def identity(o):
    return hashlib.sha256(encode(o)).hexdigest()


def commit(path, data):
    if path.exists() and path.read_bytes() == data:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    os.replace(f.name, path)


def sample_id(manifest, profile):
    return identity({k: h for k, h in manifest.items() if k.startswith(profile + "/")})


def annotate(rows, notes):
    """A signed-off exception is limited to the exact observation and source."""
    for row in rows:
        note = notes.get(row["id"])
        if note is None:
            continue
        require(
            row["subject"] == "orc" and row["scope"] in ("detail", "lod"),
            "Только пары одежды",
        )
        require(
            note["decision"] in ("allowed", "defect")
            and isinstance(note["reason"], str)
            and 5 <= len(note["reason"].strip()) <= 400
            and note["evidence"] == row["evidence"],
            "Нужны основание и точное совпадение данных",
        )
        row["decision"] = note["decision"]
        row["reason"] = note["reason"].strip()


def analyze(folder, mode):
    require(mode in ("quick", "standard", "full"), "Объём")
    m = verify(folder, mode == "full")
    source = [*HERE.glob("*.py"), HERE / "page.html"]
    if mode != "quick":
        source.extend(
            HERE.parent / "outfit01" / n
            for n in ("reading.py", "base.py", "design.json")
        )
        eq = (
            HERE.parents[1]
            / "codex-skills/packages/equipment-workshop/scripts/equipment"
        )
        source.extend(
            eq / n
            for n in ("rig.py", "common.py", "glb.py", "records.py", "items.json")
        )
    deps = {str(f.relative_to(HERE.parents[1]).as_posix()): digest(f) for f in source}
    out = {
        "schema": 1,
        "mode": mode,
        "implementation": identity(deps),
        "dependencies": deps,
        "inputs": m,
        "orc": checks.orc(folder, mode),
        "review_only": True,
    }
    if mode == "full":
        out.update(dog=checks.dog(folder), crab=checks.crab(folder))
    require(
        m == verify(folder, mode == "full")
        and all(digest(HERE.parents[1] / k) == h for k, h in deps.items()),
        "Входы изменились при проверке",
    )
    out["summary"] = {
        mesh: dict(Counter(r["status"] for r in rows))
        for mesh, rows in out["orc"]["rows"].items()
    }
    out["observations"] = []
    for mesh, rows in out["orc"]["rows"].items():
        for r in rows:
            if r["status"] in ("more", "new"):
                out["observations"].append(
                    {
                        "subject": "orc",
                        "scope": mesh,
                        "signal": r["pair"],
                        "frame": r["frame"],
                        "detail": f"{r['before']} → {r['after']} из 77",
                        "state": "осмотреть",
                    }
                )
            elif r["first"] is not None or r["peak_b"] > r["peak_a"]:
                change = "новая фаза" if r["first"] is not None else "рост пика"
                frame = r["first"] if r["first"] is not None else r["frame"]
                out["observations"].append(
                    {
                        "subject": "orc",
                        "scope": mesh,
                        "signal": r["pair"],
                        "frame": frame,
                        "detail": f"пик {r['peak_a']} → {r['peak_b']}",
                        "state": change,
                    }
                )
    if out["orc"].get("disagreements"):
        out["observations"].append(
            {
                "subject": "orc",
                "scope": "section",
                "signal": "Расхождение методов",
                "state": "перепроверить",
            }
        )
    if mode == "full":
        for s in out["dog"]["alerts"]:
            out["observations"].append(
                {
                    "subject": "dog",
                    "scope": "spring",
                    "signal": s,
                    "state": "перепроверить",
                }
            )
        for method in out["crab"]:
            for s in method["alerts"]:
                out["observations"].append(
                    {
                        "subject": "crab",
                        "scope": method["method"],
                        "signal": s,
                        "state": "осмотреть",
                        "detail": f"Удержание p95 {method['hold']:.3f} мм",
                    }
                )
    for row in out["observations"]:
        row["evidence"] = sample_id(m, row["subject"])
        row["id"] = identity(row)
    notes = inside(folder, "decisions.json")
    if notes.exists():
        decisions = js(notes)
        require(isinstance(decisions, dict), "Нужен словарь решений")
        annotate(out["observations"], decisions)
        out["unused_decisions"] = sorted(
            set(decisions) - {r["id"] for r in out["observations"]}
        )
    return out


def store(out):
    # Report identity includes the implementation. A repeated analysis of one
    # source is still one piece of evidence across scopes.
    ident = identity(out)
    hist = inside(LAB, Path("history") / ident)
    hist.mkdir(parents=True, exist_ok=True)
    dest = inside(hist, "result.json")
    if dest.exists():
        require(dest.read_bytes() == encode(out), "Повреждён архив")
    else:
        commit(dest, encode(out))
    runs = []
    for p in sorted(hist.parent.glob("*/result.json")):
        entry = js(inside(LAB, p.relative_to(LAB)))
        require(identity(entry) == p.parent.name, "Повреждён снимок " + p.parent.name)
        runs.append((p.parent.name, entry))
    journal = {}
    previous = None
    current_time = dest.stat().st_mtime_ns
    for name, r in sorted(
        runs, key=lambda v: (hist.parent / v[0] / "result.json").stat().st_mtime_ns
    ):
        if (hist.parent / name / "result.json").stat().st_mtime_ns < current_time and r[
            "mode"
        ] == out["mode"]:
            previous = (name, r)
        for o in r["observations"]:
            entry = journal.setdefault(
                o["id"], {k: v for k, v in o.items() if k not in ("decision", "reason")}
            )
            entry.setdefault("runs", []).append(name)
            if "decision" in o:
                entry.setdefault("decisions", {})[name] = [o["decision"], o["reason"]]
    index = inside(LAB, "journal.json")
    commit(index, encode(journal))
    prev = None
    if previous:
        other, before = previous
        a = {r["id"] for r in before["observations"]}
        b = {r["id"] for r in out["observations"]}
        prev = {
            "id": other[:12],
            "new": len(b - a),
            "missing": len(a - b),
            "same_inputs": out["inputs"] == before["inputs"],
        }
    data = dict(out, id=ident, count=len(runs), journal=len(journal), previous=prev)
    template = (HERE / "page.html").read_text(encoding="utf-8")
    page = template.replace(
        "/*DATA*/", encode(data).decode().replace("<", "\\u003c")
    ).encode()
    archive = inside(hist, "index.html")
    if not archive.exists():
        commit(archive, page)
    commit(inside(LAB, out["mode"] + ".html"), page)
    print(
        ident,
        out["mode"],
        len(out["observations"]),
        "наблюдений, в архиве",
        len(runs),
        "записей",
    )
    print(LAB / (out["mode"] + ".html"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("snapshot", type=label)
    cli.add_argument("mode", choices=("quick", "standard", "full"))
    a = cli.parse_args()
    try:
        import runpy

        _log = runpy.run_path(HERE.parents[1] / "tools" / "lab-stats/stats.py")[
            "start"
        ]("motion")
    except Exception:  # noqa: BLE001 - optional local observer

        def _log(*args):
            pass

        print("lab-stats: журнал недоступен", file=sys.stderr)
    try:
        result = analyze(inside(LAB, Path("inputs") / a.snapshot), a.mode)
        import msvcrt

        with inside(LAB, ".lock").open("a+b") as f:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
            store(result)
        _log(a.snapshot, a.mode, result)
    except (OSError, ValueError, TypeError, KeyError, IndexError) as e:
        _log(a.snapshot, a.mode, None)
        sys.exit("Отчёт не обновлён. " + str(e))
