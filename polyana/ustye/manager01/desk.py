"""Приёмник Управляющего 02. Только изолированные учебные источники."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from receiver import domain, example, mail, observe, protocol as p, recovery, store


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, help="имя отдельной учебной папки")
    sub = parser.add_subparsers(dest="action", required=True)
    for command in ("init", "drain", "summary", "gaps", "sync"):
        sub.add_parser(command)
    for command, name in (("brief", "work"), ("history", "work"), ("status", "key"),
                          ("search", "phrase"), ("backup", "destination"), ("retry", "draft")):
        sub.add_parser(command).add_argument(name)
    restore = sub.add_parser("restore")
    restore.add_argument("snapshot")
    restore.add_argument("seal")
    begin = sub.add_parser("open")
    for name in ("thread", "turn", "work"):
        begin.add_argument(name)
    begin.add_argument("--recovery", action="store_true")
    send = sub.add_parser("report", help="смысл изменения через stdin, JSON UTF-8")
    send.add_argument("ticket")
    send.add_argument("item")
    send.add_argument("kind", choices=sorted(p.KINDS))
    send.add_argument("--slot", type=int, default=0)
    sample = sub.add_parser("sample", help="отправить одно из учебных сообщений")
    sample.add_argument("name", help="ключ из example/messages.json")
    for command in (send, sample):
        command.add_argument("--enqueue-only", action="store_true")
    return parser.parse_args()


def run(args):
    root, cmd = mail.local(args.case), args.action
    if cmd == "init":
        mail.create(root)
        example.seed(root)
        return {"case": args.case, "visibility": "local", "project": p.PROJECT}
    if cmd == "restore":
        return recovery.restore(mail.local(args.snapshot), root, args.seal)
    if cmd == "backup":
        return recovery.backup(root, mail.local(args.destination))
    if cmd == "sample":
        return example.submit(root, example.load("messages")[args.name], enqueue_only=args.enqueue_only)
    if cmd == "open":
        return mail.begin(root, args.thread, args.turn, args.work, recovery=args.recovery)
    if cmd == "report":
        raw = sys.stdin.buffer.read(p.LIMIT + 1)
        p.require(len(raw) <= p.LIMIT, "too_large")
        return mail.send(root, args.ticket, args.item, args.slot, args.kind, p.decode(raw),
                         enqueue_only=args.enqueue_only)
    if cmd == "status":
        return mail.status(root, args.key)
    if cmd == "retry":
        return mail.deliver(root, args.draft)
    if cmd == "brief":
        return mail.read_brief(root, args.work)
    with mail.connection(root) as db:
        if cmd == "drain":
            return mail.drain(root, db)
        if cmd == "sync":
            return mail.sync(root, db)
        db.execute("BEGIN")
        reg = store.registry(db)
        if cmd == "summary":
            return {**store.summary(db), "queued": len(mail.pending(db, root))}
        if cmd == "history":
            p.require(args.work in reg["owners"], "unknown_work")
            rows = db.execute("""SELECT status,reason,revision,seq,body,packet FROM events
                                 WHERE work=? AND alias IS NULL ORDER BY seq""", (args.work,))
            return {"card": domain.present(db, reg, args.work),
                    "events": [{**r, "body": json.loads(r["body"])} for r in rows]}
        if cmd == "gaps":
            return {"sources": {t: observe.coverage(db, t) for t in reg["sources"]},
                    "unresolved": [dict(row) for row in db.execute(
                        """SELECT packet,work,status,reason FROM events
                           WHERE status IN ('waiting','review','rejected') ORDER BY seq""")]}
        if cmd == "search":
            return store.lookup(db, args.phrase)


if __name__ == "__main__":
    try:
        result = run(arguments())
    except (ValueError, KeyError, TypeError, RecursionError, OSError, sqlite3.Error) as err:
        code = str(err) if type(err) is ValueError and str(err).isidentifier() else type(err).__name__
        print(p.encode({"error": code, "advice": "Проверьте статус по ключу перед повтором."}),
              file=sys.stderr)
        sys.exit(1)
    sys.stdout.buffer.write(p.encode(result).encode() + b"\n")
    if isinstance(result, dict) and result.get("status") in ("draft", "not_saved") and "reason" in result:
        sys.exit(2)
