"""Подача, получение и чтение справки в отдельном учебном каталоге."""
from contextlib import closing
import errno
import json
import os
from pathlib import Path
import re
import sqlite3
import uuid

from . import domain, observe, protocol as p, store

FILE = re.compile(r"([0-9a-f]{64})\.([0-9a-f]{64})\.json")
FOLDERS = ("tickets", "drafts", "queue", "processed", "feed")


def local(name):
    p.require(re.fullmatch(r"[a-z][a-z0-9-]{0,35}", name), "bad_case")
    parent = Path(os.environ["LOCALAPPDATA"]) if os.name == "nt" else Path.home() / ".local/share"
    base = parent / "UstyeManager02"
    base.mkdir(parents=True, exist_ok=True)
    target = observe.folder(base) / ("study-" + name)
    p.require(not any((d / ".git").exists() for d in [target, *target.parents]), "not_in_git")
    if target.exists():
        observe.folder(target)
    return target


def atomic(path, raw):
    """Файл виден целиком или отсутствует. При гонке не заменять победителя."""
    observe.folder(path.parent)
    if path.exists():
        p.require(observe.read_file(path, len(raw)) == raw, "different_file")
        return
    temp = path.with_name(uuid.uuid4().hex + ".tmp")
    with temp.open("xb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    try:
        if os.name == "nt":
            temp.rename(path)  # в Windows rename отказывает при существующей цели
        else:
            os.link(temp, path)
    except FileExistsError:
        p.require(observe.read_file(path, len(raw)) == raw, "different_file")
    if temp.exists():
        temp.unlink()  # снимается только вторая ссылка/идентичная копия публикации


def create(root):
    root.mkdir(exist_ok=False)
    for name in FOLDERS:
        (root / name).mkdir()
    store.initialize(root / "state.sqlite")


def connection(root):
    observe.folder(root)
    path = root / "state.sqlite"
    p.require(path.is_file() and not path.is_symlink(), "not_initialized")
    return closing(store.connect(path))


def files(root, name):
    return sorted(f for f in observe.folder(root / name).iterdir() if FILE.fullmatch(f.name))


def read_ticket(root, key):
    raw = observe.read_file(observe.folder(root / "tickets") / (p.fingerprint(key) + ".json"))
    p.require(p.digest(raw) == key, "changed_ticket")
    return p.decode(raw)


def begin(root, thread, turn, work, *, recovery=False):
    """Зафиксировать редакцию при получении справки, до работы исполнителя."""
    with connection(root) as db:
        reg = store.registry(db)
        spec = reg["sources"].get(thread)
        p.require(spec and work in spec["works"] and spec["mode"] != "offline", "unknown_binding")
        p.require(spec["mode"] != "scan" or recovery, "scan_only")
        sync = store.scan(db, root / "feed", only=thread)
        drain(root, db)
        db.execute("BEGIN")
        record = observe.observed(db, thread, turn)
        p.require(record and sync["sources"][thread]["access"] in ("scan", "reports", "backlog"),
                  "turn_unavailable")
        c = brief(db, work)
        key = save_ticket(root, c, thread, record, recovery)
    return {"ticket": key, "brief": c, "body_reads": sync["body_reads"]}


def save_ticket(root, card, thread, record, recovery):
    ticket = {"schema": p.SCHEMA, "project": p.PROJECT, "work": card["work"],
              "source": {"host": "local", "root": p.SOURCES[thread]["root"], "thread": thread,
                         "via": "reconciliation" if recovery else "sender",
                         "turn": record["id"], "body": record["sha"]},
              "occurred_at": record["at"], "base_revision": card["revision"], "visibility": "local"}
    raw = p.encode(ticket).encode()
    key = p.digest(raw)
    atomic(root / "tickets" / (key + ".json"), raw)
    return key


def prepare(root, ticket, item, slot, kind, change):
    e = read_ticket(root, ticket)
    e["source"].update(item=item, slot=slot)
    e.update(kind=kind, change=change)
    e["operation"] = e["event_id"] = p.operation(e)
    p.validate(e)
    # При повторном запросе справки редакция могла сдвинуться. Не менять старую операцию.
    for path in observe.folder(root / "drafts").glob(e["event_id"] + ".*.json"):
        previous = read_packet(path)
        if {**previous, "base_revision": e["base_revision"]} == e:
            return previous
    return e


def save_draft(root, e):
    raw = p.encode(e).encode()
    p.require(len(raw) <= p.LIMIT, "too_large")
    key = p.fingerprint(e["event_id"]) + "." + p.digest(raw)
    atomic(root / "drafts" / (key + ".json"), raw)
    return key


def pending(db, root):
    return [f for f in files(root, "queue") if not db.execute(
        "SELECT 1 FROM events WHERE packet=?", (f.name.split(".")[1],)).fetchone()]


def read_packet(path):
    match = FILE.fullmatch(path.name)
    raw = observe.read_file(path, p.LIMIT)
    p.require(match and p.digest(raw) == match[2], "packet_digest")
    report = p.decode(raw)
    p.require(type(report) is dict and report.get("event_id") == match[1], "packet_id")
    return report


def drain(root, db):
    queue = files(root, "queue")
    with store.writing(db):
        for f in queue:
            packet = f.name.split(".")[1]
            if db.execute("SELECT 1 FROM events WHERE packet=?", (packet,)).fetchone():
                continue
            try:
                payload = {"packet": packet, "report": read_packet(f)}
            except observe.BAD_INPUT:
                payload = {"packet": packet}
            if not store.record_alias(db, packet, payload.get("report")):
                store.append(db, "event", payload)
    # Между commit и переносом возможен обрыв. Источник истины — квитанция в БД.
    done = observe.folder(root / "processed")
    for f in queue:
        try:
            dest = done / f.name
            if not dest.exists():
                f.rename(dest)
        except OSError:
            pass  # другой писатель мог уже убрать обработанное письмо из очереди
    return store.summary(db)


def status(root, key):
    p.fingerprint(key)
    with connection(root) as db:
        receipt = store.receipt(db, key)
        if receipt:
            return receipt
        for name, state in (("queue", "queued"), ("drafts", "draft")):
            for path in files(root, name):
                event_id, packet, _ = path.name.split(".")
                if key in (event_id, packet):
                    return {"event_id": event_id, "packet": packet, "status": state}
    return {"status": "unknown"}


def deliver(root, key, *, enqueue_only=False):
    p.require(FILE.fullmatch(key + ".json"), "bad_draft")
    path = observe.folder(root / "drafts") / (key + ".json")
    e = read_packet(path)
    packet = key.split(".")[1]
    result = {"event_id": e["event_id"], "packet": packet}
    try:
        if (observe.folder(root / "processed") / path.name).exists():
            return status(root, packet)
        atomic(root / "queue" / path.name, p.encode(e).encode())
    except OSError as err:
        return {**result, "status": "draft",
                "reason": "no_space" if err.errno == errno.ENOSPC else "queue_write_failed"}
    if not enqueue_only:
        try:
            with connection(root) as db:
                drain(root, db)
                return store.receipt(db, packet)
        except (sqlite3.OperationalError, OSError):
            result["reason"] = "check_status"
    return {**result, "status": "queued"}


def send(root, ticket, item, slot, kind, change, *, enqueue_only=False):
    e = prepare(root, ticket, item, slot, kind, change)
    try:
        key = save_draft(root, e)
    except OSError as err:
        return {"event_id": e["event_id"], "packet": p.digest(e), "status": "not_saved",
                "reason": "no_space" if err.errno == errno.ENOSPC else "draft_write_failed"}
    return deliver(root, key, enqueue_only=enqueue_only)


def sync(root, db):
    """Зафиксировать явный ответ получателя извне, не посылая ему никаких команд."""
    drain(root, db)
    result = store.scan(db, root / "feed")
    candidates = {}
    reg = store.registry(db)
    for thread, source in result["sources"].items():
        if source["access"] not in ("reports", "scan"):
            continue
        for g in source["gaps"]:
            if g.get("kind") != "accepted" or g["work"] not in reg["sources"][thread]["works"]:
                continue
            c = domain.card(db, reg, g["work"])
            if not c["handoff"]:
                continue
            transfer = c["handoff"]["transfer"]
            if transfer["to"] != thread:
                continue
            record = observe.observed(db, thread, g["turn"])
            part = record["items"][g["item"]]["parts"][g["slot"]]
            if (part["match"] == p.digest(transfer) and p.utc(record["at"]) >= p.utc(c["occurred_at"])):
                candidates.setdefault(c["work"], []).append((thread, record, g, c))
    result["recovered"] = []
    for matches in candidates.values():
        if len(matches) != 1:
            continue
        thread, record, g, c = matches[0]
        ticket = save_ticket(root, c, thread, record, True)
        change = {"summary": "Приём подтверждён в исходном ходе получателя.",
                  "next": c["next"], "transfer": c["handoff"]["transfer"]}
        e = prepare(root, ticket, g["item"], g["slot"], "accepted", change)
        if db.execute("SELECT 1 FROM events WHERE op=?", (e["operation"],)).fetchone():
            continue
        result["recovered"].append(deliver(root, save_draft(root, e)))
        result["sources"][thread] = observe.coverage(db, thread)
    return result


def brief(db, work):
    reg = store.registry(db)
    p.require(work in reg["owners"], "unknown_work")
    c = domain.present(db, reg, work)
    c["visibility"] = "local"
    if "event_id" in c:
        c["received_at"] = db.execute("""SELECT j.stamp FROM events e JOIN journal j ON e.seq=j.seq
            WHERE e.event_id=? AND e.status='applied'""", (c["event_id"],)).fetchone()[0]
    c["sources"] = {}
    for thread, spec in reg["sources"].items():
        if work in spec["works"]:
            check = db.execute("SELECT success,snapshot FROM freshness WHERE thread=?", (thread,)).fetchone()
            status = observe.info(db, thread)
            gaps = db.execute("SELECT count(*) FROM gaps WHERE thread=?", (thread,)).fetchone()[0]
            c["sources"][thread] = {"access": "snapshot" if check and check[1] else status["access"],
                                    "checked": check[0] if check else None,
                                    "gaps": gaps, "pending": status["pending"]}
    c["unresolved"] = dict(db.execute("""SELECT status,count(*) FROM events
        WHERE work=? AND status IN ('review','waiting') GROUP BY status""", (work,)))
    return compact(c)


def compact(c):
    """Запас в 96 байт для отметки об отставании. Границы и долги указываются явно."""
    if len(p.encode(c).encode()) <= 4000:
        return c
    c["truncated"] = True
    c["details"] = "history"
    for key in ("proofs", "decisions", "remaining"):
        if c.get(key):
            c[key + "_count"] = len(c.pop(key))
        if len(p.encode(c).encode()) <= 4000:
            return c
    for key in ("publication", "cleanup"):
        if key in c:
            c[key] = {"state": c[key]["state"], "reported_by": c[key]["reported_by"]}
    if c.get("result"):
        c["result"] = {"limits": c["result"]["limits"]}
    if c.get("needs"):
        c["needs_count"] = len(c["needs"])
        c["needs"] = c["needs"][:1]
    if len(p.encode(c).encode()) > 4000:
        # Самый длинный допустимый текст — 300 символов. Ссылку и следующий шаг оставляем.
        c.pop("summary", None)
        c.pop("last", None)
        if c.get("handoff"):
            c["handoff"].pop("left", None)
        if c.get("needs"):
            c["needs"][0]["condition"] = c["needs"][0]["condition"][:80] + "…"
        if c.get("result"):
            c["result"]["limits"] = c["result"]["limits"][:100] + "…"
    return c


def read_brief(root, work):
    with connection(root) as db:
        lag = False
        try:
            drain(root, db)
        except sqlite3.OperationalError:
            lag = True
        db.execute("BEGIN")
        return {**brief(db, work), "queue_unchecked": lag}
