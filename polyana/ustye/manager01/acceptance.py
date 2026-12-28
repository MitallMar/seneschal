"""Этап 02. Изолированная приёмка с настоящими процессами, обрывом и пересборкой."""
import argparse
from copy import deepcopy
import errno
import json
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from unittest.mock import patch
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from receiver import example, mail, observe, protocol as p, recovery, store


def check(ok, label):
    if not ok:
        raise AssertionError(label)


def cli(case, *args, data=None):
    cmd = [sys.executable, "-I", "-B", "-X", "utf8", str(HERE / "desk.py"), "--case", case, *args]
    run = subprocess.run(cmd, input=data, capture_output=True, timeout=15, check=True)
    check(not run.stderr, "stderr")
    return p.decode(run.stdout)


def sender(root, m, barrier, output):
    ticket = example.open_message(root, m)
    barrier.wait(timeout=15)
    result = example.submit(root, m, ticket, enqueue_only=True)
    output.send((os.getpid(), ticket, result))
    output.close()


def pair(root, left, right):
    ctx = mp.get_context("spawn")
    gate = ctx.Barrier(2)
    workers = []
    for msg in (left, right):
        recv, send = ctx.Pipe(False)
        proc = ctx.Process(target=sender, args=(root, msg, gate, send))
        proc.start()
        send.close()
        workers.append((proc, recv))
    answers = []
    for proc, pipe in workers:
        proc.join(25)
        check(proc.exitcode == 0 and pipe.poll(), "sender")
        answers.append(pipe.recv())
        pipe.close()
    check(answers[0][0] != answers[1][0], "independent processes")
    check(all(a[2]["status"] == "queued" for a in answers), "delivery")
    return answers


def interrupted_writer(root, point):
    if point == "before":
        original = store.append

        def stop_in_transaction(*args):
            original(*args)
            os._exit(72)

        with patch.object(store, "append", stop_in_transaction), mail.connection(root) as db:
            mail.drain(root, db)
    else:
        with mail.connection(root) as db:
            mail.drain(root, db)
            os._exit(73)  # COMMIT есть, отправитель не дождался ответа


def interrupt(root, point):
    proc = mp.get_context("spawn").Process(target=interrupted_writer, args=(root, point))
    proc.start()
    proc.join(20)
    check(proc.exitcode == (72 if point == "before" else 73), "crash injection")


def audit_reads(root):
    reads, queries = [], []
    original = observe.read_file

    def counted(path, *args):
        if path.name != "index.json":
            reads.append(path.name)
        return original(path, *args)

    with mail.connection(root) as db, patch.object(observe, "read_file", counted):
        db.set_trace_callback(queries.append)
        before = store.summary(db)
        scan = store.scan(db, root / "feed")
        check(scan["body_reads"] == 0 and not reads, "no body I/O")
        check(not any("SELECT data FROM turns" in sql for sql in queries), "no old item lookups")
        check(store.summary(db) == before, "unchanged journal")
    return len(reads)


def projections(root):
    with mail.connection(root) as db:
        return {name: [list(row) for row in db.execute("SELECT * FROM " + name + " ORDER BY rowid")]
                for name in ("journal", "events", "cards", "sources", "turns", "gaps", "transfers", "search")}


def new_turns(root, thread, turns):
    # Меняется только учебный внешний источник. Получатель не получает сигнала.
    path = root / "feed" / thread
    index = p.decode((path / "index.json").read_bytes())
    for turn in turns:
        raw = p.encode({"items": turn["items"]}).encode()
        sha = p.digest(raw)
        mail.atomic(path / (sha + ".json"), raw)
        index["turns"].append({"id": turn["id"], "at": turn["at"], "sha": sha})
    (path / "index.json").write_bytes(p.encode(index).encode())


def main_path(case, messages):
    root, snapshot, restored = (mail.local(case + suffix) for suffix in ("", "-save", "-copy"))
    mail.create(root)
    feed = example.load("turns")
    old = feed.pop("old-c")
    marker = uuid.uuid4().hex
    old[1]["items"][0]["text"] += " " + marker
    example.seed(root, feed)
    senders = pair(root, messages["wait"], messages["old_test"])
    check(cli(case, "summary")["queued"] == 2, "independent queue files")
    interrupt(root, "before")
    check(cli(case, "summary")["works"] == 0 and cli(case, "summary")["queued"] == 2, "atomic rollback")
    interrupt(root, "after")
    receipts = [cli(case, "status", a[2]["packet"]) for a in senders]
    check([r["revision"] for r in receipts] == [1, 1], "recovered receipts")
    before = cli(case, "summary")
    check(cli(case, "sample", "wait") == receipts[0], "same receipt")
    check(cli(case, "summary") == before, "stable counters")
    check(cli(case, "brief", "shield")["state"] == "waiting", "v1 does not unlock v2")
    check(cli(case, "sync")["sources"]["old-c"]["gaps"] == [], "empty baseline")
    pick = messages["approved"]
    ticket = cli(case, "open", pick["thread"], pick["turn"], pick["work"])["ticket"]
    actual = cli(case, "report", ticket, pick["item"], pick["kind"], data=p.encode(pick["change"]).encode())
    check(actual["revision"] == 2, "message via stdin")
    new_turns(root, "old-c", old)
    scan = cli(case, "sync")
    check(scan["body_reads"] == 2, "only new turns")
    gaps = scan["sources"]["studio-a"]["gaps"]
    check([g["slot"] for g in gaps if g["turn"] == "choice"] == [1], "partially covered turn")
    check([g["reason"] for g in scan["sources"]["old-c"]["gaps"]] ==
          ["missing_or_unconfirmed", "unclassified"], "missing without a hook")
    check(scan["sources"]["quiet-d"]["access"] == "offline", "no access")
    unchanged = audit_reads(root)
    cli(case, "sample", "trial")
    cli(case, "sample", "offer")
    card = cli(case, "brief", "shield")
    check(card["owner"] == "studio-a" and card["state"] == "awaiting_acceptance", "handoff frozen")
    delivery = cli(case, "sample", "accept", "--enqueue-only")
    check(delivery["status"] == "queued", "not a recipient confirmation")
    save = cli(case, "backup", case + "-save")
    check(save["queued"] == 1, "pending saved")
    with sqlite3.connect(snapshot / "copy.sqlite") as db:
        check(db.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "sqlite copy")
        check(db.execute("SELECT max(seq) FROM journal").fetchone()[0] == save["last_seq"], "backup head")
    state = cli(case + "-copy", "restore", case + "-save", save["seal"])
    check(state["queued"] == 1 and projections(root) == projections(restored), "replay")
    check(cli(case + "-copy", "history", "shield")["card"]["owner"] == "studio-a", "pending owner")
    reader = cli(case + "-copy", "brief", "shield")
    check(reader["sources"]["bench-b"]["access"] == "snapshot", "freshness boundary")
    check(reader["revision"] == 5 and reader["owner"] == "bench-b" and reader["state"] == "waiting",
          "new reader and recipient")
    check(cli(case + "-copy", "status", delivery["event_id"])["revision"] == 5, "receipt after recovery")
    check(cli(case + "-copy", "sync")["sources"]["studio-a"]["access"] == "unavailable", "detached")
    check(cli(case + "-copy", "brief", "shield")["next"] == reader["next"], "cached next")
    cli(case, "drain")
    cli(case, "sample", "test")
    cli(case, "sample", "forgotten")
    expected = example.load("expected")
    for work in ("shield", "fit", "memo"):
        c = cli(case, "brief", work)
        check(len(p.encode(c).encode()) <= 4096, "compact brief")
        check(all(c[k] == v for k, v in expected[work].items()), "oracle " + work)
        if work == "shield":
            check({k: v["status"] for k, v in c["decisions"].items()} == expected["decisions"], "scope")
    result = cli(case, "sync")
    check(result["body_reads"] == 0 and audit_reads(root) == 0, "repeat after recovery")
    for t, mode in expected["access"].items():
        check(result["sources"][t]["access"] == mode, "mode " + t)
    for t, count in expected["gaps"].items():
        check(len(result["sources"][t]["gaps"]) == count, "gaps " + t)
    check(cli(case, "summary")["events"] == expected["events"], "event counts")
    for base in (root, snapshot, restored):
        for file in base.rglob("*"):
            if file.is_file() and "feed" not in file.relative_to(base).parts:
                check(marker.encode() not in file.read_bytes(), "raw conversation leaked")
    return {"senders": 2, "new_bodies": scan["body_reads"], "unchanged_bodies": unchanged,
            "restored_seq": state["last_seq"], "seal": save["seal"], "crashes": ["before", "after"],
            "summary": cli(case, "summary"), "owner": reader["owner"], "next": reader["next"]}


def collisions(case, messages):
    root = mail.local(case)
    mail.create(root)
    feed = example.load("turns")
    other = deepcopy(messages["approved"])
    other.update(thread="bench-b", turn="alternative")
    other["change"]["decision"]["text"] = "Походный щит крепим скобой."
    other["change"]["summary"] = "Другой вариант крепления."
    feed["bench-b"].append({"id": "alternative", "at": "2026-12-28T08:06:00Z",
        "items": [{"id": "voice", "role": "author", "changes": [
            {"work": "shield", "kind": "decision", "decision": other["change"]["decision"]}]}]})
    example.seed(root, feed)
    senders = pair(root, messages["approved"], other)
    check(all(mail.read_ticket(root, s[1])["base_revision"] == 0 for s in senders), "pinned base")
    cli(case, "drain")
    summary = cli(case, "summary")
    check(summary["events"] == {"applied": 1, "review": 1}, "one winner, one preserved")
    history = cli(case, "history", "shield")
    winner, loser = history["events"]
    check(loser["reason"] == "stale_revision" and history["card"]["revision"] == 1, "conflict")
    check(history["card"]["decisions"]["mount/field"]["text"] ==
          winner["body"]["change"]["decision"]["text"], "winner")
    duplicate = {**winner["body"], "event_id": "a"*64}
    repeat = mail.deliver(root, mail.save_draft(root, duplicate))
    check(repeat["packet"] == winner["packet"] and cli(case, "summary") == summary, "alias")
    collided = {**loser["body"], "event_id": duplicate["event_id"]}
    collision = mail.deliver(root, mail.save_draft(root, collided))
    check(collision["status"] == "review" and mail.status(root, duplicate["event_id"]) == repeat,
          "alias collision isolated")
    history = cli(case, "history", "shield")
    save = cli(case, "backup", case + "-save")
    cli(case + "-copy", "restore", case + "-save", save["seal"])
    check(cli(case + "-copy", "status", duplicate["event_id"]) == repeat, "alias recovery")
    check(cli(case + "-copy", "history", "shield") == history, "conflict recovery")
    return summary["events"]


def write_failure(case, messages):
    root = mail.local(case)
    mail.create(root)
    example.seed(root)
    m = messages["wait"]
    ticket = example.open_message(root, m)
    original = mail.atomic
    with patch.object(mail, "atomic", side_effect=OSError(errno.ENOSPC, "simulated")):
        failure = example.submit(root, m, ticket)
    check(failure["status"] == "not_saved" and failure["reason"] == "no_space", "no draft")
    check(mail.status(root, failure["event_id"])["status"] == "unknown", "no false delivery")

    def full(path, raw):
        if path.parent.name == "queue":
            raise OSError(errno.ENOSPC, "simulated")
        original(path, raw)

    with patch.object(mail, "atomic", full):
        draft = example.submit(root, m, ticket)
    check(draft["status"] == "draft" and mail.status(root, draft["event_id"])["status"] == "draft",
          "disk full")
    check(cli(case, "summary")["events"] == {}, "no false success")
    check(cli(case, "sync")["sources"]["studio-a"]["gaps"][0]["turn"] == "start", "gap after failure")
    with mail.connection(root) as db, store.writing(db):
        sent = mail.deliver(root, draft["event_id"] + "." + draft["packet"])
        check(sent["status"] == "queued" and sent["reason"] == "check_status", "busy writer")
        check(mail.read_brief(root, "shield")["queue_unchecked"], "stale brief")
    check(cli(case, "brief", "shield")["revision"] == 1, "draft retry")
    return [failure["status"], draft["status"], sent["status"], cli(case, "status", draft["packet"])["status"]]


def no_report(case, messages):
    root = mail.local(case)
    feed = example.load("turns")
    receipt = feed["bench-b"].pop(1)
    mail.create(root)
    example.seed(root, feed)
    for name in ("wait", "approved", "trial", "offer"):
        check(example.submit(root, messages[name])["status"] == "applied", name)
    with mail.connection(root) as db:
        check(not mail.sync(root, db)["recovered"], "no answer")
        # Одного слова «принял» без точной привязки недостаточно.
        new_turns(root, "bench-b", [{"id": "maybe", "at": "2026-12-28T08:06:00Z",
                    "items": [{"id": "answer", "role": "agent", "text": "Принял"}]}])
        check(not mail.sync(root, db)["recovered"], "unverified answer")
        check(mail.brief(db, "shield")["owner"] == "studio-a", "owner unchanged")
        receipt["at"] = "2026-12-28T08:07:00Z"
        new_turns(root, "bench-b", [receipt])
        scan = mail.sync(root, db)
        check(len(scan["recovered"]) == 1 and scan["recovered"][0]["revision"] == 5,
              "only the exact acknowledgement")
        card = mail.brief(db, "shield")
        check(card["owner"] == "bench-b" and card["source"]["via"] == "reconciliation", "external")
        before = store.summary(db)
        check(not mail.sync(root, db)["recovered"] and store.summary(db) == before, "no double claim")
    return {"body_reads": scan["body_reads"], "revision": card["revision"], "via": card["source"]["via"]}


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--case", default="qa-" + uuid.uuid4().hex[:8])
    case = args.parse_args().case
    print("study", case, flush=True)
    messages = example.load("messages")
    result = {"no_report": no_report(case + "-gap", messages),
              "concurrent_conflict": collisions(case + "-race", messages),
              "disk_full": write_failure(case + "-full", messages), **main_path(case, messages)}
    mail.atomic(mail.local(case) / "acceptance.json", p.encode(result).encode())
    print(p.encode(result))
