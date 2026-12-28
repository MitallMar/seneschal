"""Правила применения одной операции. Отчёт не даёт разрешения запустить работу."""
import json

from . import protocol as p


def card(db, registry, work):
    row = db.execute("SELECT data FROM cards WHERE work=?", (work,)).fetchone()
    if row:
        return json.loads(row[0])
    return {"work": work, "revision": 0, "owner": registry["owners"][work], "state": "new",
            "decisions": {}, "needs": [], "proofs": [], "handoff": None, "remaining": []}


def assess(db, registry, e, c):
    """Проверка и расчёт на частной копии карточки. Записывает только вызывающий код."""
    kind, d, thread = e["kind"], e["change"], e["source"]["thread"]
    author = kind == "decision" and d["decision"]["status"] != "proposed"
    if e["base_revision"] > c["revision"]:
        return "waiting", "missing_revision"
    if e["base_revision"] < c["revision"]:
        return "review", "stale_revision"
    if c["revision"] and p.utc(e["occurred_at"]) < p.utc(c["occurred_at"]):
        return "review", "older_source"
    if c["state"] == "finished" and kind not in ("reopened", "correction"):
        return "review", "closed_work"
    if c["handoff"] and kind != "accepted":
        return "review", "handoff_pending"
    if thread != c["owner"] and not author and kind != "accepted":
        return "review", "not_owner"
    if thread != c["owner"] and any(k in d for k in ("publication", "cleanup")):
        return "review", "not_owner"
    if kind in ("waiting", "paused"):
        if any("work" in n and n["work"] not in registry["owners"] for n in d["needs"]):
            return "review", "unknown_dependency"
        if any("who" in n and n["who"] != "author" and n["who"] not in registry["sources"]
               for n in d["needs"]):
            return "review", "unknown_recipient"
        c.update(state=kind, needs=d["needs"])
        if kind == "paused":
            c["last"] = d["last"]
    elif kind == "decision":
        value = d["decision"]
        key = value["id"] + "/" + value["scope"]
        old = c["decisions"].get(key)
        if value.get("previous") != (old and old["event_id"]):
            return "review", "wrong_predecessor"
        if old and old["status"] == "approved" and value["status"] in ("proposed", "trial"):
            return "review", "use_separate_scope"
        if value["status"] == "cancelled" and not old:
            return "review", "nothing_to_cancel"
        if "answers" in value:
            pending = [n for n in c["needs"] if n.get("question") != value["answers"]
                       or n.get("who") != "author"]
            if len(c["needs"]) - len(pending) != 1:
                return "review", "question_mismatch"
            c["needs"] = pending
        c["decisions"][key] = {**value, "event_id": e["event_id"], "revision": c["revision"] + 1}
    elif kind == "handoff":
        transfer = d["transfer"]
        dest = registry["sources"].get(transfer["to"])
        if (transfer["from"] != thread or transfer["revision"] != c["revision"]
                or not dest or e["work"] not in dest["works"] or dest["mode"] == "offline"):
            return "review", "wrong_transfer"
        if db.execute("SELECT 1 FROM transfers WHERE work=? AND name=?",
                      (e["work"], transfer["key"])).fetchone():
            return "review", "transfer_key_used"
        c["handoff"] = {"transfer": transfer, "left": d["left"], "event_id": e["event_id"]}
    elif kind == "accepted":
        if (not c["handoff"] or d["transfer"] != c["handoff"]["transfer"]
                or thread != d["transfer"]["to"]):
            return "review", "unmatched_receipt"
        c.update(owner=thread, handoff=None)
    elif kind == "finished":
        if pending_needs(db, registry, c):
            return "review", "still_waiting"
        if any(r["owner"] not in registry["sources"] for r in d["remaining"]):
            return "review", "unknown_recipient"
        c.update(state="finished", remaining=d["remaining"],
                 result={k: d[k] for k in ("criterion", "result", "limits")})
    elif kind in ("correction", "reopened"):
        target = db.execute("SELECT status FROM events WHERE event_id=? AND work=? AND alias IS NULL",
                            (d["target"], e["work"])).fetchone()
        if not target or target[0] not in ("applied", "review"):
            return "review", "unknown_target"
        if kind == "reopened":
            if c["state"] != "finished" or c.get("finished_by") != d["target"]:
                return "review", "wrong_closure"
            c.update(state="active", needs=[], remaining=[])
            c.pop("result", None)
            c.pop("finished_by", None)
    if kind == "finished":
        c["finished_by"] = e["event_id"]
    if c["state"] == "new":
        c["state"] = "active"
    for k in ("publication", "cleanup"):
        if k in d:
            c[k] = {**d[k], "reported_by": thread}
    if "proof" in d:
        c["proofs"].append({**d["proof"], "event_id": e["event_id"]})
    c.update(revision=c["revision"] + 1, event_id=e["event_id"], source=e["source"],
             summary=d["summary"], next=d["next"], occurred_at=e["occurred_at"])
    return "applied", "ok"


def pending_needs(db, registry, c):
    pending = []
    for n in c["needs"]:
        if "work" in n:
            records = card(db, registry, n["work"])["proofs"]
            matches = [r for r in records if all(r[k] == n[k] for k in ("version", "property"))]
            if matches and matches[-1]["result"] == "pass":
                continue
        pending.append(n)
    return pending


def present(db, registry, work):
    c = card(db, registry, work)
    c["needs"] = pending_needs(db, registry, c)
    if c["handoff"]:
        c["state"] = "awaiting_acceptance"
    elif c["state"] in ("waiting", "paused") and not c["needs"]:
        c["state"] = "ready"
    if c["state"] == "finished":
        # Даже запись «подтверждено» в учебном сообщении не заменяет сверку с внешним журналом.
        c["outstanding"] = [k for k, allowed in (("publication", ("not_required", "local_only")),
                                                 ("cleanup", ("none",)))
                            if c[k]["state"] not in allowed]
    return c
