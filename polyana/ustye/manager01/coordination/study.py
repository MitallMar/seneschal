"""Вымышленные сообщения проходят обычную проверку и транзакцию приёмника 02."""
import sqlite3

from receiver import domain, observe, protocol as p, store
from coordination import relay

PARENT = "shield"
FIELD = "mount/field"
ART = "pattern/field"
ORDERS = {"fit": FIELD, "cost": FIELD, "paint": ART}


def database():
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.row_factory = sqlite3.Row
    db.executescript(store.DDL)
    store.append(db, "registry", {"project": p.PROJECT, "sources": p.SOURCES,
                                  "owners": p.OWNERS, "schema": p.SCHEMA})
    relay.install(db)
    return db


def parent(db):
    return domain.card(db, store.registry(db), PARENT)


def post(db, thread, kind, role, change, witness, *, base=None):
    """Одно сообщение из учебного источника и независимый отчёт отправителя."""
    count = observe.info(db, thread)["count"] + 1
    turn = "turn-" + str(count)
    tag = {"kind": kind, "work": PARENT, **witness}
    raw = p.encode({"items": [{"id": "item", "role": role, "changes": [tag]}]}).encode()
    stamp = "2026-12-29T04:30:00Z"
    record = {"id": turn, "at": stamp, "sha": p.digest(raw),
              "items": observe.inspect_body(raw, p.digest(raw))}
    info = {"access": "reports", "pending": 0, "seen": turn, "read": turn, "count": count}
    source = {"host": "local", "root": p.SOURCES[thread]["root"], "thread": thread,
              "turn": turn, "item": "item", "slot": 0, "via": "sender", "body": record["sha"]}
    event = {"schema": p.SCHEMA, "project": p.PROJECT, "work": PARENT, "source": source,
             "visibility": "local", "occurred_at": stamp, "kind": kind, "change": change,
             "base_revision": parent(db)["revision"] if base is None else base}
    event["event_id"] = event["operation"] = p.operation(event)
    with store.writing(db):
        store.append(db, "observe", {"thread": thread, "new": [record], "info": info})
        store.append(db, "event", {"packet": p.digest(event), "report": event}, stamp)
    return store.receipt(db, event["event_id"])


def rule(db, key, text, *, status="approved", base=None, witness=None):
    label, scope = key.split("/")
    decision = {"id": label, "scope": scope, "status": status, "text": text}
    card = parent(db)
    if key in card["decisions"]:
        decision["previous"] = card["decisions"][key]["event_id"]
    change = {"summary": text, "decision": decision, "next": "Сверить поручения."}
    return post(db, card["owner"], "decision", "agent" if status == "proposed" else "author",
                change, {"decision": witness or decision}, base=base)


def handoff(db, recipient):
    card = parent(db)
    transfer = {"from": card["owner"], "to": recipient, "revision": card["revision"],
                "key": "pass-" + str(card["revision"])}
    change = {"summary": "Переносим обсуждение.", "next": "Принять результаты лабораторий.",
              "left": "Остатка у отправителя нет.", "transfer": transfer}
    return post(db, card["owner"], "handoff", "agent", change, {})


def take(db):
    t = parent(db)["handoff"]["transfer"]
    change = {"summary": "Передача принята.", "next": "Дождаться команды начать.", "transfer": t}
    return post(db, t["to"], "accepted", "agent", change, {"transfer": t})


def issued():
    db = database()
    rule(db, FIELD, "Походный щит крепим ремнём.")
    rule(db, ART, "На поле щита рисуем волну.")
    for name, key in ORDERS.items():
        relay.apply(db, "give-" + name, name, "studio-a", "assign", work=PARENT,
                    worker=name + "-lab", rules=[key], revision=2)
    return db
