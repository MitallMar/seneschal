"""Локальная очередь предложений. Код не обращается к Codex, сети или системным уведомлениям."""
import json
import sqlite3
from datetime import date

from receiver import protocol as p, store
from coordination.relay import snapshot
from notices import authority

# В пробе три места для обычного ответа и один Управляющий. У всех один автор.
CHATS = ("studio-a", "bench-b", "old-c")
MANAGER = "manager"
CHANNELS = (*CHATS, MANAGER)
QUESTIONS = ("finding", "basis", "impact", "consequence")
DDL = """
CREATE TABLE coverage(channel TEXT PRIMARY KEY, head INTEGER, reviewed INTEGER, available INTEGER);
CREATE TABLE proposals(
    id TEXT PRIMARY KEY, work TEXT NOT NULL, topic TEXT NOT NULL, version INTEGER NOT NULL,
    request TEXT NOT NULL, state TEXT NOT NULL, gate TEXT, claim TEXT, answer TEXT, outcome TEXT,
    UNIQUE(work, topic, version));
CREATE INDEX queue ON proposals(state,claim);
CREATE TABLE notices(
    turn TEXT PRIMARY KEY, channel TEXT NOT NULL, phase TEXT NOT NULL,
    prepared TEXT NOT NULL, rendered TEXT, confirmed TEXT UNIQUE);
CREATE TABLE replies(ref TEXT PRIMARY KEY, proposal TEXT NOT NULL, data TEXT NOT NULL);
CREATE TABLE allocations(proposal TEXT PRIMARY KEY, answer TEXT UNIQUE NOT NULL, job TEXT UNIQUE NOT NULL);
CREATE TABLE lists(ref TEXT PRIMARY KEY, ids TEXT NOT NULL);
CREATE TABLE log(n INTEGER PRIMARY KEY, time TEXT NOT NULL, kind TEXT NOT NULL, data TEXT NOT NULL);
"""


def install(db):
    db.row_factory = sqlite3.Row
    db.executescript(DDL)
    with store.writing(db):
        db.executemany("INSERT INTO coverage VALUES(?,0,0,0)", [(c,) for c in CHANNELS])


def _log(db, kind, **data):
    db.execute("INSERT INTO log(time,kind,data) VALUES(?,?,?)", (p.now(), kind, p.encode(data)))


def progress(db, channel, head, reviewed, *, available=True):
    """Вход от сверки. reviewed означает непрерывную проверку до указанного хода."""
    p.require(channel in CHANNELS and type(available) is bool, "unknown_channel")
    p.number(head)
    p.number(reviewed)
    p.require(reviewed <= head, "bad_coverage")
    with store.writing(db):
        old = db.execute("SELECT head,reviewed,available FROM coverage WHERE channel=?", (channel,)).fetchone()
        p.require(head >= old[0] and reviewed >= old[1], "older_check")
        if (head, reviewed, available) != tuple(old):
            db.execute("UPDATE coverage SET head=?,reviewed=?,available=? WHERE channel=?",
                       (head, reviewed, int(available), channel))
            _log(db, "coverage", channel=channel, head=head, reviewed=reviewed, available=available)


def _missing(db):
    ok = {r[0] for r in db.execute("SELECT channel FROM coverage WHERE available=1 AND head=reviewed")}
    return sorted(set(CHANNELS) - ok)


def _get(db, key):
    row = db.execute("SELECT * FROM proposals WHERE id=?", (p.fingerprint(key),)).fetchone()
    p.require(row is not None, "unknown_proposal")
    return row


def consider(db, request, *, checked=False, answered=False, underway=False, material=False):
    """Один повод в одной работе. Значение фактов предварительно устанавливает читатель."""
    p.fields(request, "work topic version action goal source", " ".join((*QUESTIONS, "budget")))
    for k in ("work", "topic", "source", "action"):
        p.token(request[k])
    p.number(request["version"])
    p.line(request["goal"])
    if "budget" in request:
        limit = request["budget"]
        p.fields(limit, "unit value")
        p.require(limit["unit"] in ("checks", "minutes"), "unknown_budget")
        p.number(limit["value"])
        p.require(limit["value"] > 0, "empty_budget")
    p.require(request["action"] in authority.REQUESTS, "not_proposable")
    for field in QUESTIONS:
        if request.get(field):
            p.line(request[field])
    key = p.digest(request)
    with store.writing(db):
        old = db.execute("""SELECT * FROM proposals WHERE work=? AND topic=?
                            ORDER BY version DESC LIMIT 1""", (request["work"], request["topic"])).fetchone()
        same = old and old["id"] == key
        if old and not same:
            p.require(request["version"] > old["version"], "stale_or_conflicting")
        reason = None
        if checked is not True or _missing(db):
            reason = "incomplete_check"
        elif answered or underway:
            reason = "known_answer" if answered else "already_underway"
            if same and old["state"] in ("pending", "discussion", "due", "deferred"):
                db.execute("UPDATE proposals SET state='settled',outcome=? WHERE id=?", (reason, key))
                _log(db, "settled", id=key, evidence=request["source"])
        elif same:
            return key
        elif any(not request.get(k) for k in QUESTIONS):
            reason = "insufficient_basis"
        elif old and old["state"] == "deferred":
            reason = "deferred"
        elif old and (material is not True or json.loads(old["request"])["source"] == request["source"]):
            reason = "no_new_evidence"
        if reason:
            # Наблюдение не создаёт уведомления. Повтор того же разбора ничего не добавляет.
            data = {"request": request, "reason": reason}
            if not db.execute("SELECT 1 FROM log WHERE kind='observation' AND data=?", (p.encode(data),)).fetchone():
                _log(db, "observation", **data)
            return None
        if old:
            db.execute("UPDATE proposals SET state='superseded' WHERE id=?", (old["id"],))
        # Изменившееся основание требует нового решения, но не всплывает в каждом треде.
        state = "due" if old and (old["claim"] or old["answer"] or old["state"] == "due") else "pending"
        db.execute("""INSERT INTO proposals(id,work,topic,version,request,state)
                      VALUES(?,?,?,?,?,?)""",
                   (key, request["work"], request["topic"], request["version"], p.encode(request), state))
        _log(db, "proposal", id=key, replaces=old["id"] if old else None)
    return key


def details(db, channel, key):
    """Чтение карточки по запросу не подтверждает согласия или показа подсказки."""
    p.require(channel in CHANNELS, "unknown_channel")
    row = _get(db, key)
    return {"id": key, "state": row["state"], "request": json.loads(row["request"]),
            "waiting_for": row["gate"], "answer": row["answer"], "outcome": row["outcome"]}


def reserve(db, channel, turn, *, author_turn=False):
    """Только при подготовке обычного ответа автору, один победитель на всю группу."""
    p.require(channel in CHANNELS, "unknown_channel")
    p.token(turn)
    if author_turn is not True:
        return 0
    with store.writing(db):
        if _missing(db) or db.execute("SELECT 1 FROM notices WHERE turn=?", (turn,)).fetchone():
            return 0
        ids = [r[0] for r in db.execute("""SELECT id FROM proposals
                 WHERE state='pending' AND claim IS NULL ORDER BY rowid""")]
        if not ids:
            return 0
        db.execute("INSERT INTO notices(turn,channel,phase,prepared) VALUES(?,?,'reserved',?)",
                   (turn, channel, p.encode(ids)))
        db.executemany("UPDATE proposals SET claim=? WHERE id=?", [(turn, k) for k in ids])
        _log(db, "reserved", turn=turn, channel=channel, ids=ids)
        return len(ids)


def _notice(db, channel, turn):
    row = db.execute("SELECT * FROM notices WHERE turn=?", (turn,)).fetchone()
    p.require(row and row["channel"] == channel, "wrong_notice_owner")
    return row


def render(db, channel, turn):
    """Выдать строку не более раза. Обрыв после этого места не ведёт к выдаче в другом треде."""
    with store.writing(db):
        notice = _notice(db, channel, turn)
        if notice["phase"] != "reserved":
            return None
        current = [r[0] for r in db.execute("""SELECT id FROM proposals
                       WHERE claim=? AND state='pending' ORDER BY rowid""", (turn,))]
        if _missing(db):
            current = []
        phase = "issued" if current else "withheld"
        db.execute("UPDATE notices SET phase=?,rendered=? WHERE turn=?", (phase, p.encode(current), turn))
        _log(db, phase, turn=turn, ids=current)
        if current:
            return f"Управляющий · новых предложений — {len(current)}"


def confirm(db, channel, turn, message):
    """Только по подтверждённому присутствию подсказки в фактическом ответе."""
    p.token(message)
    with store.writing(db):
        notice = _notice(db, channel, turn)
        if notice["phase"] == "shown" and notice["confirmed"] == message:
            return
        p.require(notice["phase"] == "issued", "not_issued")
        db.execute("UPDATE notices SET phase='shown',confirmed=? WHERE turn=?", (message, turn))
        _log(db, "shown", turn=turn, message=message)


def missing_message(db, channel, turn, *, verified=False):
    """Сверка установила, что ответ не попал в историю. Не переадресовывать в другой тред."""
    p.require(channel == MANAGER and verified is True, "manager_check_needed")
    with store.writing(db):
        row = db.execute("SELECT phase FROM notices WHERE turn=?", (turn,)).fetchone()
        p.require(row and row[0] in ("reserved", "issued", "withheld") and not _missing(db),
                  "cannot_reconcile")
        db.execute("UPDATE notices SET phase='absent' WHERE turn=?", (turn,))
        db.execute("UPDATE proposals SET state='due' WHERE claim=? AND state='pending'", (turn,))
        _log(db, "missing_message", turn=turn)


def shown_list(db, channel, ref, keys):
    """Запомнить именно показанную нумерацию. Подсказка с количеством не задаёт порядок."""
    p.require(channel in CHANNELS and type(keys) is list and keys, "bad_list")
    p.token(ref)
    with store.writing(db):
        for key in keys:
            _get(db, key)
        p.require(len(set(keys)) == len(keys), "repeated_item")
        previous = db.execute("SELECT ids FROM lists WHERE ref=?", (ref,)).fetchone()
        if previous:
            p.require(previous[0] == p.encode(keys), "list_collision")
            return
        db.execute("INSERT INTO lists VALUES(?,?)", (ref, p.encode(keys)))
        db.executemany("UPDATE proposals SET state='due' WHERE id=? AND state='pending'",
                       [(key,) for key in keys])
        _log(db, "list", channel=channel, ref=ref)


def item(db, ref, number):
    row = db.execute("SELECT ids FROM lists WHERE ref=?", (ref,)).fetchone()
    p.require(row and type(number) is int and 1 <= number <= len(json.loads(row[0])), "unclear_item")
    return json.loads(row[0])[number-1]


def answer(db, key, *, channel, ref, role, verified, action, choice, previous=None,
           condition=None, reason=None):
    """Вход после сверки исходной реплики. Обычный текст никогда не является командой."""
    p.require(channel in CHANNELS and verified is True and role == "author", "not_authorized")
    p.token(ref)
    states = {"discuss": "discussion", "approve": "approved",
              "decline": "declined", "defer": "deferred"}
    p.require(choice in states and (choice == "defer") == (condition is not None), "unclear_answer")
    if condition is not None:
        p.token(condition)
    if reason is not None:
        p.line(reason)
    data = p.encode({"channel": channel, "action": action, "choice": choice,
                     "previous": previous, "condition": condition, "reason": reason})
    with store.writing(db):
        old = db.execute("SELECT proposal,data FROM replies WHERE ref=?", (ref,)).fetchone()
        if old:
            p.require(tuple(old) == (key, data), "reply_collision")
            return
        row = _get(db, key)
        p.require(row["state"] not in ("superseded", "done", "settled"), "obsolete")
        p.require(action == json.loads(row["request"])["action"], "different_action")
        p.require(previous == row["answer"], "check_previous_answer")
        db.execute("INSERT INTO replies VALUES(?,?,?)", (ref, key, data))
        db.execute("UPDATE proposals SET state=?,gate=?,answer=? WHERE id=?",
                   (states[choice], condition, ref, key))
        _log(db, "answer", id=key, ref=ref, state=states[choice])


def due(db, key, condition, *, verified=False):
    """Возвращается только в список Управляющего, без второго показа в рабочих тредах."""
    with store.writing(db):
        row = _get(db, key)
        p.require(verified is True and row["state"] == "deferred" and row["gate"] == condition,
                  "wrong_condition")
        db.execute("UPDATE proposals SET state='due',gate=NULL WHERE id=?", (key,))
        _log(db, "due", id=key, condition=condition)


def settle(db, key, *, evidence, conclusion, verified=False):
    """Существующий ответ/исполнитель снимает вопрос, но не подменяет согласие автора."""
    p.require(verified is True, "unverified")
    p.token(evidence)
    p.line(conclusion)
    with store.writing(db):
        row = _get(db, key)
        p.require(row["state"] in ("pending", "discussion", "due", "deferred", "approved"), "obsolete")
        state = "done" if row["state"] == "approved" else "settled"
        db.execute("UPDATE proposals SET state=?,outcome=? WHERE id=?", (state, conclusion, key))
        _log(db, state, id=key, evidence=evidence)


def _permission(db, request):
    action = request["action"]
    if action not in authority.REQUESTS:
        return authority.decide(action)
    if _missing(db):
        return "verify"
    key = p.digest(request)
    row = db.execute("SELECT state FROM proposals WHERE id=?", (key,)).fetchone()
    if not row or row[0] != "approved":
        return "ask_author" if not row or row[0] in ("pending", "discussion", "due") else "hold"
    if db.execute("SELECT 1 FROM allocations WHERE proposal=?", (key,)).fetchone():
        return "already_assigned"
    if action == "helper" and not request.get("budget"):
        return "needs_budget"
    return "approved_scope"


def permission(db, request):
    """Сверка разрешённой цели на этот момент. Не выдаёт команду исполнителю."""
    with snapshot(db):
        return _permission(db, request)


def allocate(db, request, *, answer_ref, job):
    """Один согласованный объём — одно поручение на стенде. Исполнения здесь нет."""
    p.token(job)
    key = p.digest(request)
    with store.writing(db):
        if _permission(db, request) != "approved_scope":
            return False
        if _get(db, key)["answer"] != answer_ref:
            return False
        if db.execute("SELECT 1 FROM allocations WHERE job=?", (job,)).fetchone():
            return False
        db.execute("INSERT INTO allocations VALUES(?,?,?)", (key, answer_ref, job))
        _log(db, "allocated", id=key, answer=answer_ref, job=job)
        return True


def digest(db, channel, *, day=None):
    """Список по запросу. Необязательная сводка событий за московский календарный день."""
    p.require(channel == MANAGER, "manager_only")
    with snapshot(db):
        missing = _missing(db)
        result = {"missing": missing, "new": [], "verify": [], "remind": [], "deferred": []}
        for r in db.execute("""SELECT p.id,p.state,p.gate,p.claim,n.phase
                                FROM proposals p LEFT JOIN notices n ON n.turn=p.claim
                                WHERE p.state IN ('pending','discussion','due','deferred')
                                ORDER BY p.rowid"""):
            if r["state"] == "deferred":
                result["deferred"].append({"id": r["id"], "condition": r["gate"]})
            elif missing:
                result["verify"].append(r["id"])
            elif r["state"] in ("discussion", "due") or r["phase"] == "shown":
                result["remind"].append(r["id"])
            elif r["claim"] is not None:
                result["verify"].append(r["id"])
            else:
                result["new"].append(r["id"])
        if day is not None:
            p.require(date.fromisoformat(day).isoformat() == day, "bad_day")
            result["day"] = day
            result["totals"] = dict(db.execute("""SELECT kind, COUNT(*) FROM log
                WHERE date(time,'+3 hours')=? AND kind IN ('proposal','answer','done','settled')
                GROUP BY kind""", (day,)))
        return result
