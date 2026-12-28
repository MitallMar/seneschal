"""Один писатель SQLite. Только журнал и привязки нужны для пересборки проекций."""
from contextlib import contextmanager, closing
import json
import sqlite3

from . import domain, observe, protocol as p

DDL = """
PRAGMA application_id=8502706;
PRAGMA user_version=1;
CREATE TABLE journal(seq INTEGER PRIMARY KEY, stamp TEXT NOT NULL, kind TEXT NOT NULL, data TEXT NOT NULL);
CREATE TRIGGER immutable_update BEFORE UPDATE ON journal BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER immutable_delete BEFORE DELETE ON journal BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TABLE events(packet TEXT PRIMARY KEY, event_id TEXT, op TEXT, work TEXT, status TEXT,
    reason TEXT, revision INTEGER, seq INTEGER UNIQUE, alias TEXT, body TEXT);
CREATE INDEX events_id ON events(event_id);
CREATE INDEX events_op ON events(op);
CREATE INDEX events_state ON events(status,seq);
CREATE TABLE cards(work TEXT PRIMARY KEY, data TEXT);
CREATE TABLE transfers(work TEXT, name TEXT, PRIMARY KEY(work,name));
CREATE TABLE sources(thread TEXT PRIMARY KEY, data TEXT);
CREATE TABLE turns(thread TEXT, turn TEXT, pos INTEGER, data TEXT, PRIMARY KEY(thread,turn), UNIQUE(thread,pos));
CREATE TABLE gaps(thread TEXT, pos INTEGER, op TEXT UNIQUE, data TEXT);
CREATE INDEX gaps_source ON gaps(thread,pos);
CREATE TABLE freshness(thread TEXT PRIMARY KEY, attempted TEXT, success TEXT, snapshot INTEGER DEFAULT 0);
CREATE VIRTUAL TABLE search USING fts5(work UNINDEXED, event_id UNINDEXED, summary, next);
"""


def connect(path, *, create=False):
    uri = path.resolve().as_uri() + ("?mode=rwc" if create else "?mode=rw")
    db = sqlite3.connect(uri, uri=True, isolation_level=None, timeout=1)
    if not create and (db.execute("PRAGMA application_id").fetchone()[0] != 8502706 or
                       db.execute("PRAGMA user_version").fetchone()[0] != 1):
        db.close()
        raise ValueError("incompatible_database")
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA trusted_schema=OFF")
    if create:
        db.executescript(DDL)
    return db


@contextmanager
def writing(db):
    db.execute("BEGIN IMMEDIATE")
    with db:
        yield


def registry(db):
    row = db.execute("SELECT data FROM journal WHERE seq=1 AND kind='registry'").fetchone()
    p.require(row, "missing_registry")
    value = json.loads(row[0])
    p.require(value == {"project": p.PROJECT, "sources": p.SOURCES, "owners": p.OWNERS,
                        "schema": p.SCHEMA}, "different_registry")
    return value


def receipt(db, key):
    p.fingerprint(key)
    row = db.execute("""SELECT packet,event_id,status,reason,revision,seq,alias FROM events
                        WHERE packet=? OR event_id=? ORDER BY packet=? DESC,rowid LIMIT 1""",
                     (key, key, key)).fetchone()
    if not row:
        return None
    if row["alias"]:
        return receipt(db, row["alias"])
    return dict(row)


def try_apply(db, reg, packet, e):
    issue = observe.check(db, reg, e)
    revision = None
    if issue:
        status, reason = issue
    else:
        c = domain.card(db, reg, e["work"])
        status, reason = domain.assess(db, reg, e, c)
        if status == "applied":
            revision = c["revision"]
            db.execute("DELETE FROM gaps WHERE op=?", (e["operation"],))
            db.execute("INSERT OR REPLACE INTO cards VALUES(?,?)", (e["work"], p.encode(c)))
            db.execute("INSERT INTO search VALUES(?,?,?,?)", (e["work"], e["event_id"], c["summary"], c["next"]))
            if e["kind"] == "handoff":
                db.execute("INSERT INTO transfers VALUES(?,?)", (e["work"], e["change"]["transfer"]["key"]))
    db.execute("UPDATE events SET status=?,reason=?,revision=? WHERE packet=?",
               (status, reason, revision, packet))
    return status


def retry(db, reg):
    # Возврат только к ожидающим причинам. Конфликты не перебазировать.
    while True:
        advanced = False
        for row in db.execute("SELECT packet,body FROM events WHERE status='waiting' ORDER BY seq").fetchall():
            if try_apply(db, reg, row["packet"], json.loads(row["body"])) == "applied":
                advanced = True
        if not advanced:
            break


def record_alias(db, packet, e):
    """Второй ID того же сообщения — дополнительный адрес прежней квитанции."""
    if not isinstance(e, dict):
        return False
    try:
        p.validate(e)
    except observe.BAD_INPUT:
        return False
    old = db.execute("SELECT packet,body FROM events WHERE op=? AND alias IS NULL ORDER BY seq LIMIT 1",
                     (e["operation"],)).fetchone()
    if not old or {**json.loads(old["body"]), "event_id": e["event_id"]} != e:
        return False
    other = db.execute("SELECT coalesce(alias,packet) FROM events WHERE event_id=? ORDER BY rowid LIMIT 1",
                       (e["event_id"],)).fetchone()
    if other and old["packet"] != other[0]:
        return False
    db.execute("""INSERT INTO events(packet,event_id,op,work,status,reason,alias,body)
                  VALUES(?,?,?,?,'alias','same_operation',?,?)""",
               (packet, e["event_id"], e["operation"], e["work"], old["packet"], p.encode(e)))
    return True


def project_event(db, reg, seq, data):
    packet, e = data["packet"], data.get("report")
    event_id = op = work = None
    status, reason = "rejected", "invalid_packet"
    if isinstance(e, dict):
        try:
            event_id = p.fingerprint(e.get("event_id"))
            p.validate(e)
        except observe.BAD_INPUT as exc:
            code = str(exc) if type(exc) is ValueError else "invalid_fields"
            reason = code if code in {"unknown_schema", "wrong_boundary", "wrong_operation",
                                     "unknown_kind", "invalid_id", "invalid_time"} else "invalid_fields"
            if reason in ("unknown_schema", "unknown_kind"):
                status = "review"
        else:
            op, work = e["operation"], e["work"]
            old = db.execute("""SELECT event_id FROM events WHERE event_id=? OR op=?
                                ORDER BY rowid LIMIT 1""", (event_id, op)).fetchone()
            status, reason = "new", ""
            if old:
                status = "review"
                reason = "event_id_collision" if old["event_id"] == event_id else "operation_collision"
    db.execute("INSERT INTO events VALUES(?,?,?,?,?,?,NULL,?,NULL,?)",
               (packet, event_id, op, work, status, reason, seq, p.encode(e)))
    if status == "new" and try_apply(db, reg, packet, e) == "applied":
        retry(db, reg)


def append(db, kind, data, stamp=None):
    """Тот же переход используется при восстановлении без доступа к источнику."""
    stamp = stamp or p.now()
    seq = db.execute("INSERT INTO journal(stamp,kind,data) VALUES(?,?,?)",
                     (stamp, kind, p.encode(data))).lastrowid
    reg = registry(db)
    if kind == "registry":
        p.require(seq == 1, "duplicate_registry")
    elif kind == "event":
        project_event(db, reg, seq, data)
    elif kind == "observe":
        thread = data["thread"]
        db.execute("INSERT OR REPLACE INTO sources VALUES(?,?)", (thread, p.encode(data["info"])))
        first = data["info"]["count"] - len(data["new"]) + 1
        for pos, turn in enumerate(data["new"], start=first):
            observe.index_turn(db, thread, pos, turn)
        retry(db, reg)
    else:
        raise ValueError("unknown_journal_record")
    return seq


def initialize(path):
    with closing(connect(path, create=True)) as db, writing(db):
        append(db, "registry", {"project": p.PROJECT, "sources": p.SOURCES,
                                "owners": p.OWNERS, "schema": p.SCHEMA})


def scan(db, path, only=None, limit=100):
    """Сверка по разрешённому перечню без обхода других тем и каталогов."""
    reg = registry(db)
    if only is not None:
        p.require(only in reg["sources"], "unknown_source")
    p.require(1 <= limit <= 100, "bad_limit")
    reads = 0
    results = {}
    with writing(db):
        for thread, spec in reg["sources"].items():
            if only and thread != only:
                continue
            current, new, n = observe.collect(db, path, thread, spec, limit - reads)
            reads += n
            stamp = p.now()
            if current != observe.info(db, thread):
                append(db, "observe", {"thread": thread, "info": current, "new": new}, stamp)
            ok = current["access"] in ("reports", "scan")
            db.execute("""INSERT INTO freshness(thread,attempted,success) VALUES(?,?,?)
                ON CONFLICT(thread) DO UPDATE SET attempted=excluded.attempted,
                success=coalesce(excluded.success,success),snapshot=0""", (thread, stamp, stamp if ok else None))
            results[thread] = observe.coverage(db, thread)
    return {"body_reads": reads, "sources": results}


def summary(db):
    counts = dict(db.execute("SELECT status,count(*) FROM events WHERE alias IS NULL GROUP BY status"))
    return {"last_seq": db.execute("SELECT max(seq) FROM journal").fetchone()[0],
            "events": counts, "works": db.execute("SELECT count(*) FROM cards").fetchone()[0]}


def lookup(db, phrase):
    p.line(phrase, 100)
    search = '"' + phrase.replace('"', '""') + '"'
    return [dict(row) for row in db.execute(
        "SELECT work,event_id,summary FROM search WHERE search MATCH ? ORDER BY rank LIMIT 10", (search,))]
