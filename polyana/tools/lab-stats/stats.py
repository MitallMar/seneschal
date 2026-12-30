"""Local field measurements. No transcript, editor, subprocess or model calls."""

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import time
import uuid
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABS = {"video": "Видео", "model": "Модели", "guard": "Guard01", "motion": "Motion01"}
RESULTS = {"pass", "signal", "error", "blocked", "review", "limited"}
DECISIONS = ("defect", "fixed", "false", "skip", "partial")
REASONS = (
    "body",
    "clip",
    "version",
    "format",
    "visibility",
    "missing",
    "simpler",
    "other",
    "scope",
    "cost",
)
METHODS = (
    "godot",
    "blender",
    "geometry",
    "video",
    "workshop",
    "other",
    "none",
    "manual",
    "controller",
)
DAY = 86400


def project(root):
    # Linked worktrees share the journal of the primary checkout.
    link = root / ".git"
    if link.is_file():
        value = link.read_text(encoding="utf-8").strip()
        if value.startswith("gitdir: "):
            git = (root / value[8:]).resolve()
            if (git / "commondir").is_file() and (git / "gitdir").is_file():
                common = (
                    git / (git / "commondir").read_text(encoding="utf-8").strip()
                ).resolve()
                if (
                    common.name == ".git"
                    and git.parent == common / "worktrees"
                    and (
                        git / (git / "gitdir").read_text(encoding="utf-8").strip()
                    ).resolve()
                    == link
                    and (common.parent / "polyana/tools/lab-stats/stats.py").is_file()
                ):
                    return common.parent
    return root


ROOT = project(HERE.parents[2])


def journal():
    setting = os.getenv("SENESCHAL_LAB_STATS", "")
    if setting == "off":
        return None
    if setting and not re.fullmatch("test-[a-z0-9-]{1,32}", setting):
        raise ValueError("invalid lab stats setting")
    path = ROOT / "outputs" / "lab-stats" / (setting or "events")
    # Resolving a tree while another writer is creating it can produce a
    # transient partial path on Windows. Inspect each existing component.
    for folder in (path.parent.parent, path.parent, path):
        try:
            meta = folder.lstat()
        except FileNotFoundError:
            continue
        if (
            not stat.S_ISDIR(meta.st_mode)
            or stat.S_ISLNK(meta.st_mode)
            or getattr(meta, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError("redirected journal")
    return path


def token(x):
    return hashlib.sha256(
        json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def safe_id(s):
    return isinstance(s, str) and re.fullmatch("[a-zA-Z0-9_-]{1,48}", s)


def validate(r):
    require(
        r["lab"] in LABS
        and type(r["at"]) is int
        and r["at"] >= 0
        and re.fullmatch("[a-f0-9]{32}", r["id"]),
        "event",
    )
    if r["type"] == "run":
        require(
            r["status"] in RESULTS
            and safe_id(r["object"])
            and safe_id(r["mode"])
            and re.fullmatch("[a-f0-9]{64}", r["version"]),
            "run",
        )
        require(
            all(
                type(r[k]) is int and r[k] >= 0
                for k in ("ms", "signals", "attempts", "nano_usd")
            ),
            "metrics",
        )
        require(
            isinstance(r["decisions"], dict)
            and all(
                re.fullmatch("[a-f0-9]{64}", k) and v in ("allowed", "defect")
                for k, v in r["decisions"].items()
            ),
            "motion decisions",
        )
    else:
        require(
            r["type"] == "note"
            and isinstance(r["source"], str)
            and r["decision"] in DECISIONS
            and r["reason"] in REASONS
            and r["method"] in METHODS,
            "note",
        )
        require(
            re.fullmatch("[a-f0-9]{64}", r["quote"])
            and re.fullmatch("[a-f0-9]{64}", r["case"]),
            "reference",
        )
        if r["decision"] not in ("skip", "partial"):
            require(re.fullmatch("[a-f0-9]{32}", r["run"]), "missing run")
        else:
            require(r["run"] is None, "unexpected run")


def write(row):
    directory = journal()
    if directory is None:
        return None
    event = {**row, "at": time.time_ns(), "id": uuid.uuid4().hex}
    validate(event)
    directory.mkdir(exist_ok=True, parents=True)
    require(directory.resolve(strict=True) == directory, "redirected journal")
    file = directory / (event["id"] + ".json")
    temp = file.with_suffix(".tmp")
    with temp.open("x", encoding="utf-8") as fp:
        json.dump(event, fp, ensure_ascii=False, allow_nan=False)
    os.replace(temp, file)
    return event["id"]


def record(
    lab,
    obj,
    version,
    status,
    elapsed,
    *,
    mode="default",
    signals=0,
    attempts=0,
    nano_usd=0,
    decisions=None,
):
    return write(
        {
            "type": "run",
            "lab": lab,
            "object": obj,
            "version": token([lab, version]),
            "status": status,
            "ms": max(0, round(elapsed * 1000)),
            "mode": mode,
            "signals": signals,
            "attempts": attempts,
            "nano_usd": nano_usd,
            "decisions": decisions or {},
        }
    )


def start(lab):
    """Called only by the four production entry points. Never change their exit status."""
    begin = time.perf_counter()

    def finish(*args):
        try:
            if journal() is None:
                return
            measured(lab, time.perf_counter() - begin, *args)
        except Exception as error:  # noqa: BLE001 - optional local telemetry
            print("lab-stats: запись пропущена", type(error).__name__, file=sys.stderr)

    return finish


def measured(lab, elapsed, *args):
    if lab == "model":
        data = args[0]
        if data is None:
            return record(lab, "blend", None, "error", elapsed)
        count = data["protected_changes"]
        return record(
            lab,
            "blend-" + data["sha256"][1][:12],
            data["sha256"],
            "signal" if count else "pass",
            elapsed,
            mode=data["status"].lower(),
            signals=count,
        )
    if lab == "video":
        label, data, signal = args
        # The numerical fingerprint uses measured content, not absolute paths or timestamps.
        return record(
            lab,
            label,
            [label, data, signal],
            ("signal" if signal else "error") if data is None else "pass",
            elapsed,
            signals=int(bool(signal)),
        )
    if lab == "motion":
        label, mode, data = args
        label = "pilot01" if label == "pilot01" else "snapshot-" + token(label)[:12]
        if data is None:
            return record(lab, label, [label, mode], "error", elapsed, mode=mode)
        obs = data["observations"]
        decisions = {token(x["id"]): x["decision"] for x in obs if "decision" in x}
        return record(
            lab,
            label,
            data["inputs"],
            "signal" if obs else "pass",
            elapsed,
            mode=mode,
            signals=len(obs),
            decisions=decisions,
        )
    if lab == "guard":
        task, job, report = args
        obj = "queue24-" + token(job)[:10]
        if report is None:
            return record(lab, obj, task, "error", elapsed, mode="pilot")
        status = report["status"]
        value = {
            "blocked": "blocked",
            "review": "review",
            "limit": "limited",
            "cost limit": "limited",
        }[status]
        return record(
            lab,
            obj,
            task,
            value,
            elapsed,
            mode="pilot",
            attempts=sum("turn" in a for a in report["attempts"]),
            nano_usd=report["known_nano_usd"],
        )
    if lab == "choice":
        source, use, reason, method = args
        return note("motion", use, source, reason=reason, method=method)
    raise ValueError(lab)


def evidence(path):
    require(
        isinstance(path, str)
        and re.fullmatch(r"(?:polyana|Ork)/(?:[\w-]+/)*[\w.-]+\.md", path),
        "нужен отчёт проекта",
    )
    p = ROOT / path
    require(
        p.resolve() == p and p.is_file() and p.stat().st_size <= 2_097_152,
        "отчёт недоступен",
    )
    return [
        token(s.strip())
        if len(s.strip()) >= 15 and not s.lstrip().startswith("#")
        else None
        for s in p.read_text(encoding="utf-8-sig").splitlines()
    ]


def read():
    folder = journal()
    require(folder is not None, "журнал отключён")
    rows = []
    bad = 0
    for p in folder.glob("*.json"):
        try:
            require(p.resolve() == p and p.stat().st_size <= 2_097_152, "file")
            r = json.loads(p.read_bytes())
            validate(r)
            require(r["id"] == p.stem, "id")
            rows.append(r)
        except (
            ValueError,
            OSError,
            KeyError,
            AttributeError,
            TypeError,
            RecursionError,
        ):
            bad += 1
    return sorted(rows, key=lambda x: (x["at"], x["id"])), bad


def note(
    lab, decision, reference, *, run=None, reason="other", method="other", issue="main"
):
    path, _, line = reference.rpartition(":")
    lines = evidence(path)
    require(line.isdigit() and 1 <= int(line) <= len(lines), "нет строки")
    quote = lines[int(line) - 1]
    require(
        quote and lines.count(quote) == 1, "требуется уникальная содержательная строка"
    )
    rows, _ = read()
    if decision in ("skip", "partial"):
        require(not run, "для альтернативы укажите только источник")
        case = token([lab, path, quote])
    else:
        require(
            safe_id(issue) and run and re.fullmatch("[a-f0-9]{10,32}", run),
            "нужен ID запуска",
        )
        matches = [
            x
            for x in rows
            if x["type"] == "run" and x["lab"] == lab and x["id"].startswith(run)
        ]
        require(len(matches) == 1, "нет однозначного запуска")
        entry = matches[0]
        require(
            entry["status"] in ("signal", "blocked", "limited"),
            "нет сигнала для подтверждения",
        )
        run = entry["id"]
        case = token([lab, entry["version"], issue])
    row = {
        "type": "note",
        "lab": lab,
        "case": case,
        "run": run,
        "source": path,
        "quote": quote,
        "decision": decision,
        "reason": reason,
        "method": method,
    }
    last = next((x for x in reversed(rows) if x.get("case") == case), None)
    if last and all(last[k] == v for k, v in row.items() if k != "run"):
        return last["id"]
    return write(row)


def report(rows, now, days):
    """Count runs, not warnings. Count only the last assessment per issue."""
    current = [r for r in rows if r["at"] <= now]
    since = now - days * DAY * 10**9
    notes = {r["case"]: r for r in current if r["type"] == "note"}
    runs = {r["id"]: r for r in current if r["type"] == "run"}
    stats = {}
    stale = 0
    for lab in LABS:
        group = [r for r in runs.values() if r["lab"] == lab and since < r["at"]]
        results = Counter(r["status"] for r in group)
        choices = Counter()
        outcomes = Counter()
        refs = []
        signed = {}
        for r in runs.values():
            if r["lab"] == lab:
                for key, val in r["decisions"].items():
                    signed[key] = (
                        val,
                        signed.get(key, (None, 0))[1]
                        if signed.get(key, (None,))[0] == val
                        else r["at"],
                    )
        for r in notes.values():
            if r["lab"] != lab or r["at"] <= since:
                continue
            try:
                lines = evidence(r["source"])
                require(lines.count(r["quote"]) == 1, "stale")
                if r["run"]:
                    require(
                        r["run"] in runs and runs[r["run"]]["lab"] == lab, "missing run"
                    )
            except (OSError, ValueError, TypeError, KeyError):
                stale += 1
                continue
            outcomes[r["decision"]] += 1
            if r["decision"] in ("skip", "partial"):
                choices["/".join([r["decision"], r["reason"], r["method"]])] += 1
            refs.append(r["source"] + ":" + str(lines.index(r["quote"]) + 1))
        if group or refs or any(t > since for v, t in signed.values()):
            stats[lab] = {
                "runs": len(group),
                "inputs": len({r["version"] for r in group if r["status"] != "error"}),
                "flagged": results["signal"],
                "scope_only": sum(r["mode"] == "scope_only" for r in group),
                "errors": results["error"],
                "blocked": results["blocked"] + results["limited"],
                "seconds": round(sum(r["ms"] for r in group) / 1000, 3),
                "defects": outcomes["defect"] + outcomes["fixed"],
                "pilot_runs": sum(
                    r["mode"] == "pilot" or r["object"] == "pilot01" for r in group
                ),
                "fixed": outcomes["fixed"],
                "false": outcomes["false"],
                "choices": dict(choices),
                "motion_decisions": dict(
                    Counter(v for v, t in signed.values() if t > since)
                ),
                "attempts": sum(r["attempts"] for r in group),
                "nano_usd": sum(r["nano_usd"] for r in group),
                "sources": refs[-3:],
            }
    return {"days": days, "labs": stats, "stale": stale}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    for name in ("brief", "weekly"):
        sub.add_parser(name)
    sub.add_parser("recent").add_argument("--lab", choices=LABS)
    cmd = sub.add_parser("note")
    cmd.add_argument("lab", choices=LABS)
    cmd.add_argument("decision", choices=DECISIONS)
    cmd.add_argument("reference")
    cmd.add_argument("--run")
    cmd.add_argument("--issue", default="main")
    cmd.add_argument("--reason", choices=REASONS, default="other")
    cmd.add_argument("--method", choices=METHODS, default="other")
    args = vars(cli.parse_args())
    command = args.pop("command")
    if command == "note":
        print(note(**args))
        return
    rows, bad = read()
    if command == "recent":
        for r in [
            x
            for x in rows
            if x["type"] == "run" and (not args["lab"] or x["lab"] == args["lab"])
        ][-12:]:
            print(
                r["id"][:12],
                datetime.fromtimestamp(r["at"] / 1e9, UTC).strftime(
                    "%Y-%m-%dT%H:%M:%SZ"
                ),
                r["lab"],
                r["object"],
                r["mode"],
                r["version"][:12],
                r["status"],
                r["signals"],
                r["ms"],
                "ms",
            )
        if bad:
            print("unreadable", bad)
        return
    now = time.time_ns()
    report_now = report(rows, now, 3 if command == "brief" else 7)
    if command == "weekly":
        report_now["previous"] = report(rows, now - 7 * DAY * 10**9, 7)
        try:
            import runpy

            shadow = runpy.run_path(HERE / "router.py")["weekly"](now)
            if shadow:
                report_now["shadow_routes"] = shadow
        except Exception:  # noqa: BLE001 - keep the main statistics available
            report_now["shadow_routes"] = {"unavailable": True}
    report_now["invalid"] = bad
    for window in (report_now, report_now.get("previous", {})):
        for key, summary in window.get("labs", {}).items():
            window["labs"][key] = {k: v for k, v in summary.items() if v or k == "runs"}
    print(json.dumps(report_now, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
