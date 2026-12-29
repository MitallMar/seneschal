"""Учебный обмен поручениями поверх приёмника 02. Работает только в памяти."""
import json
from contextlib import contextmanager

from receiver import domain, observe, protocol as p, store

WORKERS = frozenset({"fit-lab", "cost-lab", "paint-lab"})
SCHEMA = """
CREATE TABLE orders(id TEXT PRIMARY KEY, work TEXT NOT NULL, worker TEXT NOT NULL, data TEXT NOT NULL);
CREATE INDEX assigned ON orders(worker);
CREATE INDEX requested ON orders(work);
CREATE TABLE changes(key TEXT PRIMARY KEY, request TEXT NOT NULL, answer TEXT NOT NULL);
CREATE TABLE resumptions(acceptance TEXT PRIMARY KEY, command TEXT NOT NULL UNIQUE);
CREATE TABLE evidence(worker TEXT NOT NULL, ref TEXT NOT NULL, run TEXT NOT NULL,
                      PRIMARY KEY(worker,ref));
"""


def install(db):
    p.require(all(not row[2] for row in db.execute("PRAGMA database_list")), "memory_only")
    store.registry(db)
    db.executescript(SCHEMA)


def _parent(db, work):
    reg = store.registry(db)
    p.require(work in reg["owners"], "unknown_parent")
    return domain.card(db, reg, work)


def _order(db, order):
    row = db.execute("SELECT data FROM orders WHERE id=?", (order,)).fetchone()
    p.require(row, "unknown_order")
    return json.loads(row[0])


def witness(db, worker, ref, job, run, basis):
    """Метка от условного источника испытаний. У отчёта один исходный запуск."""
    for name in (worker, ref, job, run):
        p.token(name)
    with store.writing(db):
        row = db.execute("SELECT request FROM changes WHERE key=?", (run,)).fetchone()
        p.require(row and row[0] == p.encode([job, worker, "start", {"basis": basis}]),
                  "proof_basis_mismatch")
        old = db.execute("SELECT run FROM evidence WHERE worker=? AND ref=?", (worker, ref)).fetchone()
        if old:
            p.require(old[0] == run, "proof_already_bound")
            return
        db.execute("INSERT INTO evidence VALUES(?,?,?)", (worker, ref, run))


def _versions(parent, keys):
    """Идентификаторы фактов для конкретных областей, без текста переписки."""
    return {k: parent["decisions"][k]["event_id"] for k in keys}


def _session(db, parent):
    """В этой пробе продолжения требуют Persistent и явного старта."""
    row = db.execute("""SELECT event_id FROM events WHERE work=? AND status='applied'
                         AND json_extract(body, '$.kind')='accepted'
                         ORDER BY revision DESC LIMIT 1""", (parent["work"],)).fetchone()
    if parent["handoff"]:
        return "handoff", None
    if row and not db.execute("SELECT 1 FROM resumptions WHERE acceptance=?", (row[0],)).fetchone():
        return "awaiting_start", row[0]
    return parent["state"], None


def resume(db, work, actor, acceptance, *, persistent, command):
    """Внешняя отметка о состоявшемся запуске. Ничего не запускает сама."""
    p.require(persistent is True and command, "start_not_confirmed")
    p.token(command)
    with store.writing(db):
        parent = _parent(db, work)
        p.require(actor == parent["owner"], "not_customer")
        previous = db.execute("SELECT command FROM resumptions WHERE acceptance=?", (acceptance,)).fetchone()
        if previous:
            p.require(previous[0] == command, "different_start")
            return
        p.require(acceptance and _session(db, parent) == ("awaiting_start", acceptance),
                  "wrong_acceptance")
        p.require(not db.execute("SELECT 1 FROM resumptions WHERE command=?", (command,)).fetchone(),
                  "start_already_used")
        db.execute("INSERT INTO resumptions VALUES(?,?)", (acceptance, command))


def _issues(db, parent, keys):
    issues = {}
    for key in keys:
        if parent["decisions"][key]["status"] not in ("approved", "trial"):
            issues[key] = "inactive"
        row = db.execute("""SELECT json_extract(body,'$.source.thread') FROM events
                            WHERE event_id=? AND status='applied'""",
                         (parent["decisions"][key]["event_id"],)).fetchone()
        if not row or observe.info(db, row[0])["access"] not in ("reports", "scan"):
            issues[key] = "source_unverified"
    # Спорное решение не меняет версию. Приёмку этой части откладываем до сверки.
    for row in db.execute("""SELECT body FROM events WHERE work=? AND status IN ('review','waiting')
                             AND json_extract(body, '$.kind')='decision'""", (parent["work"],)):
        d = json.loads(row[0])["change"]["decision"]
        key = d["id"] + "/" + d["scope"]
        if key in keys and d["status"] != "proposed":
            issues[key] = "unresolved"
    return issues


def _check(db, order, parent):
    basis = order["basis"]
    current = _versions(parent, basis)
    changes = []
    for rule, previous in basis.items():
        new = current[rule]
        if new == previous:
            continue
        d = parent["decisions"][rule]
        changes.append({"rule": rule, "from": previous, "to": new, "status": d["status"],
                        "revision": d["revision"], "text": d["text"],
                        "seen": order["seen"].get(rule) == new})
    return current, _issues(db, parent, basis), changes


def _view(db, order, parent=None):
    if parent is None:
        parent = _parent(db, order["work"])
    current, issues, changes = _check(db, order, parent)
    pending = parent["handoff"]
    session, _ = _session(db, parent)
    last = order["results"][-1] if order["results"] else None
    state = ("running" if order["run"] else "issued" if not order["accepted"] else
             "ready" if not last else "reviewed" if last["reviewer"] else "returned")
    return {"id": order["id"], "work": order["work"], "worker": order["worker"],
            "owner": order["worker"] if order["accepted"] else parent["owner"],
            "customer": parent["owner"], "transfer": pending["transfer"]["to"] if pending else None,
            "state": state, "session": session, "basis": order["basis"], "current": current,
            "changes": changes, "issues": issues, "run": order["run"],
            "results": [{**r, "current": r["basis"] == current and not issues} for r in order["results"]],
            "can_review": bool(state == "returned" and not issues and not changes
                               and session in ("active", "waiting")),
            "current_result": bool(state == "reviewed" and not issues and not changes)}


@contextmanager
def snapshot(db):
    db.execute("BEGIN")
    try:
        yield
    finally:
        db.rollback()


def view(db, order):
    """Один согласованный снимок даже при смене ответственного."""
    with snapshot(db):
        return _view(db, _order(db, order))


def overview(db, work):
    """По одному ID родительской работы найти все поручения и несданный остаток."""
    with snapshot(db):
        parent = _parent(db, work)
        tasks = {}
        for row in db.execute("SELECT data FROM orders WHERE work=? ORDER BY rowid", (work,)):
            order = json.loads(row[0])
            state = _view(db, order, parent)
            changes = state["changes"]
            notice = "none" if not changes else "seen" if all(c["seen"] for c in changes) else "unread"
            tasks[order["id"]] = {
                "owner": state["owner"], "state": state["state"], "basis": state["basis"],
                "notice": notice, "issues": state["issues"],
                "old": sum(r["basis"] != state["current"] for r in state["results"]),
                "ready": state["can_review"], "valid": state["current_result"]}
        return {"work": work, "customer": parent["owner"], "session": _session(db, parent)[0],
                "orders": tasks, "open": [k for k, t in tasks.items() if not t["valid"]]}


def inbox(db, worker):
    """Только непрочитанные дельты. Сам просмотр не считается подтверждением."""
    p.require(worker in WORKERS, "unknown_worker")
    messages = []
    with snapshot(db):
        for row in db.execute("SELECT data FROM orders WHERE worker=? ORDER BY id", (worker,)):
            order = json.loads(row[0])
            parent = _parent(db, order["work"])
            _, _, notices = _check(db, order, parent)
            for n in notices:
                if not n["seen"]:
                    messages.append({"work": order["work"], "order": order["id"], **n})
    return messages


def _assign(db, job, actor, args):
    p.fields(args, "work worker rules revision")
    parent = _parent(db, p.token(args["work"]))
    p.number(args["revision"])
    p.require(actor == parent["owner"] and _session(db, parent)[0] in ("active", "waiting"),
              "not_active_customer")
    p.require(args["revision"] == parent["revision"], "stale_assignment")
    p.require(p.token(args["worker"]) in WORKERS, "unknown_worker")
    keys = args["rules"]
    p.require(isinstance(keys, list) and 0 < len(keys) <= 8 and
              all(type(k) is str and k in parent["decisions"] for k in keys)
              and len(set(keys)) == len(keys), "unknown_rules")
    p.require(not _issues(db, parent, keys), "rule_not_settled")
    p.require(not db.execute("SELECT 1 FROM orders WHERE id=?", (job,)).fetchone(), "duplicate_order")
    return {"id": job, "work": parent["work"], "worker": args["worker"],
            "accepted": False, "basis": _versions(parent, keys),
            "seen": {}, "run": None, "results": []}


def _advance(db, order, actor, verb, args, key):
    state = _view(db, order)
    if verb == "review":
        p.fields(args, "run")
        p.require(actor == state["customer"], "not_customer")
        p.require(state["can_review"], "not_reviewable")
        result = order["results"][-1]
        p.require(args["run"] == result["run"], "wrong_result")
        result["reviewer"] = actor
        return
    p.require(actor == order["worker"], "not_worker")
    if verb == "accept":
        p.fields(args, "")
        p.require(not order["accepted"], "already_accepted")
        order["accepted"] = True
    elif verb == "see":
        p.fields(args, "rule event")
        p.require(order["accepted"], "not_accepted")
        p.require(any(n["rule"] == args["rule"] and n["to"] == args["event"]
                      for n in state["changes"]), "outdated_notice")
        order["seen"][args["rule"]] = args["event"]
    elif verb == "start":
        p.fields(args, "basis")
        p.require(order["accepted"] and not order["run"], "cannot_start")
        p.require(not state["issues"] and args["basis"] == state["current"], "unverified_basis")
        p.require(all(n["seen"] for n in state["changes"]), "unread_change")
        p.require(not order["results"] or state["changes"], "already_submitted")
        order.update(run=key, basis=state["current"], seen={})
    elif verb == "submit":
        p.fields(args, "run proof")
        p.require(order["run"] and order["run"] == args["run"], "wrong_run")
        ref = p.token(args["proof"])
        observed = db.execute("SELECT run FROM evidence WHERE worker=? AND ref=?", (actor, ref)).fetchone()
        p.require(observed and observed[0] == order["run"], "unverified_proof")
        # Основания берутся только из зафиксированного старта.
        order["results"].append({"run": order["run"], "basis": order["basis"],
                                 "proof": ref, "reviewer": None})
        order["run"] = None
    else:
        raise ValueError("unknown_action")


def apply(db, key, job, actor, verb, **args):
    """Изменение и квитанция атомарны. Команда с тем же ключом никогда не выполняется дважды."""
    for name in (key, job, actor, verb):
        p.token(name)
    request = p.encode([job, actor, verb, args])
    with store.writing(db):
        old = db.execute("SELECT request,answer FROM changes WHERE key=?", (key,)).fetchone()
        if old:
            p.require(request == old[0], "key_conflict")
            return json.loads(old[1])
        if verb == "assign":
            order = _assign(db, job, actor, args)
        else:
            order = _order(db, job)
            _advance(db, order, actor, verb, args, key)
        db.execute("""INSERT INTO orders VALUES(?,?,?,?)
                      ON CONFLICT(id) DO UPDATE SET data=excluded.data""",
                   (job, order["work"], order["worker"], p.encode(order)))
        answer = {"key": key, "order": job, "verb": verb, "actor": actor}
        if verb == "submit":
            state = _view(db, order)
            answer["at_submission"] = ("outdated" if state["changes"] else
                                       "unverified" if state["issues"] else
                                       "ready" if state["can_review"] else "held")
        db.execute("INSERT INTO changes VALUES(?,?,?)", (key, request, p.encode(answer)))
        return answer
