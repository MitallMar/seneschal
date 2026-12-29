"""Проверка общей очереди тремя отдельными процессами и ещё одним с обрывом."""
import argparse
from contextlib import closing
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from coordination import study
from notices import example, inbox as q
from receiver import mail, protocol as p


def connect(path):
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=5, isolation_level=None)
    db.row_factory = sqlite3.Row
    return closing(db)


def worker(path, channel, gate, output, request):
    with connect(path) as db:
        gate.wait(timeout=15)
        if request:
            ok = q.allocate(db, request, answer_ref="author-ok", job="attempt-" + channel)
            output.send((os.getpid(), channel, int(ok), None))
            output.close()
            return
        turn = "turn-" + channel
        n = q.reserve(db, channel, turn, author_turn=True)
        text = None
        if n:
            text = q.render(db, channel, turn)
            q.confirm(db, channel, turn, "message-" + channel)
        output.send((os.getpid(), channel, n, text))
        output.close()


def interrupted(path):
    with connect(path) as db:
        p.require(q.reserve(db, "studio-a", "interrupt", author_turn=True) == 1, "no_reservation")
        p.require(q.render(db, "studio-a", "interrupt"), "no_line")
        os._exit(73)


def race(path, request=None):
    ctx = mp.get_context("spawn")
    gate = ctx.Barrier(len(q.CHATS))
    workers = []
    for channel in q.CHATS:
        reader, writer = ctx.Pipe(False)
        proc = ctx.Process(target=worker, args=(path, channel, gate, writer, request))
        proc.start()
        writer.close()
        workers.append((proc, reader))
    answers = []
    for proc, reader in workers:
        proc.join(25)
        p.require(proc.exitcode == 0 and reader.poll(), "worker_failed")
        answers.append(reader.recv())
        reader.close()
    p.require(len(set(a[0] for a in answers)) == 3, "not_concurrent")
    p.require(sorted(a[2] for a in answers) == [0, 0, 1], "collision")
    if request:
        return next(a[1] for a in answers if a[2])
    winners = [a for a in answers if a[3] is not None]
    p.require(len(winners) == 1 and winners[0][3] == "Управляющий · новых предложений — 1",
              "wrong_output")
    return winners[0][1]


def run(case):
    root = mail.local("notices-" + case)
    root.mkdir(exist_ok=False)
    path = root / "proposals.sqlite"
    with closing(study.issued()) as receiver:
        request = example.proposal(example.changed_order(receiver))
    with closing(sqlite3.connect(path, isolation_level=None)) as db:
        q.install(db)
        example.reviewed(db)
        key = q.consider(db, request, checked=True)
        p.require(q.consider(db, request, checked=True) == key)
    winner = race(path)
    other, last = [c for c in q.CHATS if c != winner]
    with connect(path) as db:
        p.require(q.digest(db, q.MANAGER)["remind"] == [key])
        p.require(not q.reserve(db, other, "second", author_turn=True))
        example.response(db, key, "decline", "declined", channel=other)
        p.require(not q.reserve(db, last, "third", author_turn=True))
        p.require(not q.digest(db, q.MANAGER)["remind"])
        separate = {**request, "topic": "inventory", "goal": "Сопоставить две описи склада."}
        second = q.consider(db, separate, checked=True)
    proc = mp.get_context("spawn").Process(target=interrupted, args=(path,))
    proc.start()
    proc.join(20)
    p.require(proc.exitcode == 73, "interruption_failed")
    with connect(path) as db:
        p.require(all(not q.reserve(db, c, "retry-" + c, author_turn=True) for c in q.CHATS))
        status = q.digest(db, q.MANAGER)
        p.require(status["verify"] == [second] and not status["remind"], "ambiguous")
        p.require(q.permission(db, separate) == "ask_author")
        with closing(sqlite3.connect(":memory:", isolation_level=None)) as clone:
            clone.row_factory = sqlite3.Row
            db.backup(clone)
            p.require(q.digest(clone, q.MANAGER) == status, "lost_state")
            p.require(clone.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "database")
        counts = dict(db.execute("SELECT phase, COUNT(*) FROM notices GROUP BY phase"))
        p.require(counts == {"shown": 1, "issued": 1}, "unexpected_notice")
        journal = dict(db.execute("SELECT kind, COUNT(*) FROM log GROUP BY kind"))
        p.require(journal["shown"] == 1 and journal["answer"] == 1, "wrong_counts")
        # Отдельный случай — три попытки воспользоваться одним решением автора.
        third_request = {**request, "topic": "spare", "goal": "Проверить потребность в запасных скобах."}
        third = q.consider(db, third_request, checked=True)
        example.response(db, third, "approve", "author-ok")
    assigned = race(path, third_request)
    with connect(path) as db:
        rows = [r[0] for r in db.execute("SELECT job FROM allocations")]
        p.require(rows == ["attempt-" + assigned], "double_assignment")
        p.require(q.permission(db, third_request) == "already_assigned")
        p.require(db.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "integrity")
    result = {"case": case, "workers": 3, "one_hint": winner, "answer_elsewhere": other,
              "repeats": 0, "after_interruption": "verify", "restored": True, "assigned": len(rows)}
    mail.atomic(root / "acceptance.json", p.encode(result).encode())
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--case", default="qa-" + uuid.uuid4().hex[:8])
    print(p.encode(run(cli.parse_args().case)))
