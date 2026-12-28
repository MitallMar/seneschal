"""Снимок без текстов источника. Восстановление только в новый каталог."""
from contextlib import closing
from collections import deque
import json
import sqlite3
import re

from . import mail, observe, protocol as p, store

AUX = ("tickets", "drafts", "queue")


def inventory(root):
    for name in AUX:
        for path in sorted(observe.folder(root / name).iterdir()):
            if path.name.endswith(".tmp"):
                continue
            if name == "tickets":
                p.require(re.fullmatch(r"[a-f0-9]{64}\.json", path.name), "invalid_ticket_name")
            else:
                p.require(mail.FILE.fullmatch(path.name), "invalid_mail_name")
            yield name, path


def backup(root, dest):
    """Писатель заморожен. Сначала фиксируется граница очереди, затем черновики."""
    dest.mkdir(exist_ok=False)
    for name in AUX:
        (dest / name).mkdir()
    with mail.connection(root) as guard, store.writing(guard):
        queued = mail.pending(guard, root)
        with mail.connection(root) as source, closing(sqlite3.connect(dest / "copy.sqlite")) as target:
            source.backup(target)
            p.require(target.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "bad_backup")
        for path in queued:
            mail.atomic(dest / "queue" / path.name, observe.read_file(path, p.LIMIT))
        for name in ("drafts", "tickets"):
            for path in sorted(observe.folder(root / name).glob("*.json")):
                mail.atomic(dest / name / path.name, observe.read_file(path, p.LIMIT))
        lines = [p.encode([row["seq"], row["stamp"], row["kind"], json.loads(row["data"])])
                 for row in guard.execute("SELECT * FROM journal ORDER BY seq")]
        freshness = [list(row) for row in guard.execute(
            "SELECT thread,attempted,success FROM freshness ORDER BY thread")]
        aliases = [list(row) for row in guard.execute(
            "SELECT rowid,packet,body FROM events WHERE alias IS NOT NULL ORDER BY rowid")]
        summary = store.summary(guard)
    journal = ("\n".join(lines) + "\n").encode()
    mail.atomic(dest / "journal.jsonl", journal)
    hashes = {name + "/" + path.name: p.digest(observe.read_file(path, p.LIMIT))
              for name, path in inventory(dest)}
    manifest = {"schema": p.SCHEMA, "journal": p.digest(journal), "files": hashes,
                "freshness": freshness, "aliases": aliases, "summary": summary}
    data = p.encode(manifest).encode()
    mail.atomic(dest / "manifest.json", data)
    return {**summary, "queued": len(queued), "seal": p.digest(data)}


def restore(src, root, seal):
    """Не доверять путям из описи и не исполнять сообщения. БД копии не нужна."""
    observe.folder(src)
    raw = observe.read_file(src / "manifest.json", 16 << 20)
    p.require(p.digest(raw) == p.fingerprint(seal), "wrong_seal")
    manifest = p.decode(raw)
    journal = observe.read_file(src / "journal.jsonl", 64 << 20)
    p.require(manifest["schema"] == p.SCHEMA and manifest["journal"] == p.digest(journal),
              "bad_journal")
    checked = {}
    for name, path in inventory(src):
        data = observe.read_file(path, p.LIMIT)
        p.require(p.digest(data) == manifest["files"].get(name + "/" + path.name), "changed_file")
        checked[(name, path.name)] = data
    p.require(len(checked) == len(manifest["files"]), "incomplete_backup")
    root.mkdir(exist_ok=False)
    for name in mail.FOLDERS:
        (root / name).mkdir()
    with closing(store.connect(root / "state.sqlite", create=True)) as db, store.writing(db):
        aliases = deque(manifest["aliases"])
        rows = 0
        for line in journal.splitlines():
            seq, stamp, kind, value = p.decode(line)
            p.require(store.append(db, kind, value, stamp) == seq, "bad_sequence")
            if kind == "event":
                rows += 1
                while aliases and aliases[0][0] == rows + 1:
                    rows, packet, report = aliases.popleft()
                    p.require(store.record_alias(db, packet, json.loads(report)), "bad_alias")
        p.require(not aliases, "alias_order")
        db.executemany("INSERT INTO freshness VALUES(?,?,?,1)", manifest["freshness"])
        p.require(store.summary(db) == manifest["summary"], "replay_mismatch")
        for (name, filename), data in checked.items():
            mail.atomic(root / name / filename, data)
        return {**store.summary(db), "queued": len(mail.pending(db, root)), "source": "snapshot"}
