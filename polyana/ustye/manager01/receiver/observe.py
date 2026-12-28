"""Независимый учебный источник. Текст реплик не становится содержимым журнала."""
import json
from pathlib import Path

from . import protocol as p

MAX_BODY = 262_144
BAD_INPUT = (ValueError, KeyError, TypeError, RecursionError, OverflowError)


def read_file(path, limit=MAX_BODY):
    p.require(path.is_file() and not path.is_symlink() and not path.is_junction(), "unsafe_file")
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    p.require(len(raw) <= limit, "too_large")
    return raw


def folder(path):
    p.require(path.is_dir() and not path.is_symlink() and not path.is_junction(), "unsafe_folder")
    return path


def parse_index(path, thread, spec):
    index = p.decode(read_file(path / "index.json"))
    p.fields(index, "project host thread root turns complete", "title")
    p.require(index["project"] == p.PROJECT and index["host"] == "local"
              and index["thread"] == thread and index["root"] == spec["root"], "wrong_source")
    p.require(index["complete"] is True, "partial_index")
    turns = index["turns"]
    p.require(type(turns) is list)
    seen = set()
    for t in turns:
        p.fields(t, "id sha at")
        p.require(p.token(t["id"]) not in seen)
        seen.add(t["id"])
        p.utc(t["at"])
        p.fingerprint(t["sha"])
    return turns


def signature(kind, change):
    """Только независимые подтверждения. Предложение не требует слов автора."""
    if kind == "decision" and change["decision"]["status"] != "proposed":
        return "author", p.digest(change["decision"])
    if kind == "accepted":
        return "agent", p.digest(change["transfer"])
    if kind == "reopened":
        return "author", p.digest([change["target"], change["reason"]])
    if "proof" in change:
        return "record", p.digest(change["proof"])
    return "agent", None


def inspect_body(raw, sha):
    p.require(p.digest(raw) == sha, "changed_body")
    body = p.decode(raw)
    p.fields(body, "items")
    items = {}
    p.require(type(body["items"]) is list and 0 < len(body["items"]) <= 128)
    for it in body["items"]:
        p.fields(it, "id role", "text changes")
        name, role = p.token(it["id"]), it["role"]
        p.require(name not in items and role in ("author", "agent", "record"))
        # Нет разбора — есть пробел даже при пустой очереди и отсутствии Stop.
        parts = None
        if "changes" in it:
            parts = []
            p.require(type(it["changes"]) is list and len(it["changes"]) <= 32)
            for c in it["changes"]:
                p.fields(c, "work kind", "decision transfer proof target reason")
                kind = p.token(c["kind"])
                p.require(kind in p.KINDS)
                expected, match = signature(kind, c)
                p.require(role == expected)
                parts.append({"work": p.token(c["work"]), "kind": kind, "match": match})
        items[name] = {"role": role, "parts": parts}
    return items


def info(db, thread):
    row = db.execute("SELECT data FROM sources WHERE thread=?", (thread,)).fetchone()
    return json.loads(row[0]) if row else {"access": "unchecked", "count": 0, "pending": 0}


def observed(db, thread, turn):
    row = db.execute("SELECT data FROM turns WHERE thread=? AND turn=?", (thread, turn)).fetchone()
    return json.loads(row[0]) if row else None


def collect(db, path: Path, thread, spec, budget):
    old = info(db, thread)
    updates, read = [], 0
    info_now = dict(old)
    if spec["mode"] == "offline":
        return {"access": "offline", "count": 0, "pending": 0}, [], 0
    try:
        index = parse_index(folder(folder(path) / thread), thread, spec)
    except (OSError, *BAD_INPUT) as exc:
        info_now["access"] = "incomplete" if exc.args == ("partial_index",) else "unavailable"
        return info_now, [], 0
    count = old["count"]
    if count and p.digest(index[:count]) != old["prefix"]:
        # Изменён или исчез известный ход. Старые основания остаются с предупреждением.
        info_now.update(access="history_changed", pending=len(index))
        return info_now, [], 0
    access = spec["mode"]
    for t in index[count:]:
        if read >= budget:
            access = "backlog"
            break
        path_body = path / thread / (t["sha"] + ".json")
        failed = None
        try:
            stat = path_body.stat()
            failed = [t["sha"], stat.st_size, stat.st_mtime_ns]
            if old.get("failed") == failed:
                access = "unreadable"
                break
            raw = read_file(path_body)
            read += 1
            items = inspect_body(raw, t["sha"])
        except OSError:
            failed = None  # доступ мог восстановиться, даже если файл прежний
            access = "unavailable"
            break
        except BAD_INPUT:
            access = "unreadable"
            break
        updates.append({**t, "items": items})
        count += 1
    return {"access": access, "count": count, "prefix": p.digest(index[:count]),
            **({"failed": failed} if access == "unreadable" else {}),
            "read": index[count-1]["id"] if count else None, "pending": len(index) - count,
            "seen": index[-1]["id"] if index else None}, updates, read


def check(db, registry, e):
    """Неподтверждённое сообщение может ждать сверки, но не менять работу."""
    s = e["source"]
    thread = s["thread"]
    spec = registry["sources"].get(thread)
    if (not spec or s["host"] != "local" or spec["root"] != s["root"]
            or (spec["mode"] == "scan" and s["via"] != "reconciliation")
            or e["work"] not in spec["works"] or spec["mode"] == "offline"):
        return "review", "unknown_source_or_work"
    record = observed(db, thread, s["turn"])
    if info(db, thread)["access"] not in ("reports", "scan", "backlog") or not record:
        return "waiting", "source_not_checked"
    if record["sha"] != s["body"] or record["at"] != e["occurred_at"]:
        return "review", "source_changed"
    item = record["items"].get(s["item"])
    role, match = signature(e["kind"], e["change"])
    if not item or item["role"] != role:
        return "review", "unconfirmed_role"
    parts = item["parts"]
    if parts is None:
        # Отчёт самого исполнителя достаточен для его обычного хода работы.
        # Остаток неразобранной реплики по-прежнему виден.
        if match is None and role == "agent" and s["slot"] == 0 and e["kind"] in (
                "progress", "waiting", "paused", "handoff", "finished"):
            return None
        return "review", "unclassified_item"
    if s["slot"] >= len(parts) or parts[s["slot"]] != {
            "work": e["work"], "kind": e["kind"], "match": match}:
        return "review", "evidence_mismatch"
    return None


def index_turn(db, thread, pos, turn):
    db.execute("INSERT INTO turns VALUES(?,?,?,?)", (thread, turn["id"], pos, p.encode(turn)))
    for name, item in turn["items"].items():
        ref = {"turn": turn["id"], "item": name}
        if item["parts"] is None:
            gap = {**ref, "reason": "unclassified"}
            db.execute("INSERT INTO gaps VALUES(?,?,NULL,?)", (thread, pos, p.encode(gap)))
            continue
        for slot, part in enumerate(item["parts"]):
            op = p.operation({"source": {"host": "local", "thread": thread, **ref, "slot": slot},
                              "project": p.PROJECT, "work": part["work"], "kind": part["kind"]})
            gap = {**ref, "slot": slot, "work": part["work"], "kind": part["kind"],
                   "reason": "missing_or_unconfirmed"}
            db.execute("INSERT INTO gaps VALUES(?,?,?,?)", (thread, pos, op, p.encode(gap)))


def coverage(db, thread):
    summary = info(db, thread)
    summary.pop("prefix", None)
    summary.pop("failed", None)
    gaps = db.execute("SELECT pos,data FROM gaps WHERE thread=? ORDER BY pos,rowid", (thread,)).fetchall()
    pos = gaps[0][0] - 1 if gaps else summary["count"]
    row = db.execute("SELECT turn FROM turns WHERE thread=? AND pos=?", (thread, pos)).fetchone()
    return {**summary, "covered": row[0] if row else None, "gaps": [json.loads(g[1]) for g in gaps]}
