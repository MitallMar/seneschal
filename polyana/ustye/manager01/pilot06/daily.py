"""Один явный проход местной пробы. Нет таймера, сетевого клиента или запуска тредов."""
from datetime import timedelta
import json
from uuid import uuid4

import daily_stand as transport
from flow import PROJECT, monitor, protocol, require, storage
from receiver.store import writing

SECTIONS = {
    "decision": "Нужно решение", "review": "К просмотру", "ready": "Можно продолжить",
    "check": "Сверить", "result": "Итог", "hold": "Пауза",
}


def snapshot(memory, *, checked=None):
    """Текущие проверенные основания из разбора 06. Адрес получателя сюда не входит."""
    import idle
    done = idle.last(memory, "done")
    require(done, "Сначала нужна сверка")
    kinds = {"вопрос": "decision", "расхождение": "check", "наблюдение": "hold",
             "проверка": "result", "правило": "result"}
    items = []
    for key in done["facts"]:
        versions = list(memory.execute(f"SELECT * FROM {storage.SELECTED} WHERE subject=?", (key,)))
        require(len(versions) == 1, "Нужна сверка редакций")
        row = versions[0]
        if row["status"] in ("закрыто", "отменено"):
            continue
        require(row["id"] == key, "Изменились сведения обзора")
        section = "check" if row["status"] == "частично" else kinds[row["kind"]]
        items.append((key, section, row["title"]))
    require(checked is None or checked >= done["at"], "Устаревшая сверка")
    return done["at"] if checked is None else checked, items


def compose(day, checked, entries):
    """Сохранить номера пунктов по исходным ключам. Длинные пункты не разрезать."""
    when = monitor.as_msk(checked).strftime("%d.%m.%Y %H:%M")
    header = f"Устье · Сводка за {day:%d.%m.%Y}\nВыборочная сверка · {when} МСК"
    unique = {}
    for key, section, title in entries:
        protocol.line(key, 120)
        protocol.line(title, 300)
        require(section in SECTIONS, "Неизвестный раздел")
        require(unique.setdefault(key, (section, title)) == (section, title), "Две версии пункта")
    rank = list(SECTIONS)
    ordered = sorted(unique, key=lambda k: rank.index(unique[k][0]))
    lines = [header]
    included = []
    for key in ordered:
        section, text = unique[key]
        line = f"{len(included)+1}. {SECTIONS[section]} — {text}"
        if len(included) == 10 or len("\n".join([*lines, line])) > 955:
            break
        lines.append(line)
        included.append(key)
    if len(included) < len(ordered):
        lines.append(f"Ещё пунктов в обзоре — {len(ordered) - len(included)}.")
    if not ordered:
        lines.append("Новых пунктов нет.")
    body = "\n".join(lines)
    require(len(body) <= 1000, "Слишком длинная сводка")
    return body, storage.encode(included)


def install(db, first_day):
    db.executescript("""
        CREATE TABLE settings(first_day TEXT NOT NULL);
        CREATE TABLE editions(
          day TEXT PRIMARY KEY, issue TEXT UNIQUE NOT NULL, body TEXT NOT NULL, keys TEXT NOT NULL,
          checked INTEGER NOT NULL, phase TEXT NOT NULL CHECK(phase IN ('ready','pending','confirmed','retired')),
          target TEXT, epoch INTEGER, token TEXT UNIQUE, message INTEGER, sent INTEGER,
          CHECK(phase!='confirmed' OR (message IS NOT NULL AND sent IS NOT NULL)));
        CREATE UNIQUE INDEX uncertain ON editions(phase) WHERE phase='pending';
        CREATE TABLE events(seq INTEGER PRIMARY KEY, at INTEGER, issue TEXT, event TEXT, token TEXT, target TEXT);
    """)
    with db:
        db.execute("INSERT INTO settings VALUES(?)", (first_day.isoformat(),))


def event(db, now, item, name):
    db.execute("INSERT INTO events VALUES(NULL,?,?,?,?,?)",
               (now, item["issue"], name, item["token"], item["target"]))


def find(db, day):
    return db.execute("SELECT * FROM editions WHERE day=?", (day,)).fetchone()


def settle(db, chat, item, now):
    """Только подтверждённое сообщение или окончательный отказ снимает неопределённость."""
    hits = transport.evidence(chat, item["issue"])
    if hits is None:
        return "history_unavailable"
    if hits:
        if len(hits) != 1:
            return "conflict"
        hit = hits[0]
        if (hit["target"] not in transport.MANAGERS or hit["body"] != item["body"]
                or type(hit["sent"]) is not int or hit["sent"] > now
                or monitor.as_msk(hit["sent"]).date().isoformat() != item["day"]):
            return "conflict"
        if hit["kind"] == "final":
            # Без меток транспорта нужны собственная запись попытки и точный текст в исходном треде.
            claim = db.execute("SELECT at FROM events WHERE event='claimed' AND token=? AND target=?",
                               (item["token"], hit["target"])).fetchone()
            if not claim or hit["sent"] < claim["at"] or hit["target"] != item["target"]:
                return "conflict"
            hit.update(issue=item["issue"], epoch=item["epoch"], token=item["token"])
        elif (hit["signature"] != transport.signature(item)
              or (item["token"] and any(hit[k] != item[k] for k in ("target", "epoch", "token")))):
            return "conflict"
        db.execute("""UPDATE editions SET phase='confirmed',target=?,epoch=?,token=?,message=?,sent=?
            WHERE issue=?""", (hit["target"], hit["epoch"], hit["token"], hit["id"], hit["sent"], item["issue"]))
        event(db, now, hit, "confirmed")
        return "confirmed"
    if not item["token"]:
        return "ready"
    refusal = chat.execute("SELECT reason FROM cancelled WHERE token=?", (item["token"],)).fetchone()
    if not refusal:
        return "uncertain"
    event(db, now, item, "refused")
    db.execute("""UPDATE editions SET phase='ready',token=NULL,target=NULL,epoch=NULL
                  WHERE issue=?""", (item["issue"],))
    return "refused"


def claim(db, chat, now, source):
    local = monitor.as_msk(now)
    day = local.date()
    date = day.isoformat()
    due = (day if local.hour >= 8 else day - timedelta(days=1)).isoformat()
    with writing(db):
        if db.execute("SELECT 1 FROM editions WHERE day>?", (date,)).fetchone():
            return "clock_reversed", None
        pending = db.execute("SELECT * FROM editions WHERE phase='pending'").fetchone()
        if pending:
            state = settle(db, chat, pending, now)
            if state not in ("confirmed", "refused"):
                return state, None
        first = db.execute("SELECT first_day FROM settings").fetchone()[0]
        last = db.execute("SELECT max(day) FROM editions WHERE phase='confirmed'").fetchone()[0]
        if last and last >= date:
            return "already_sent", None
        if due < first or (last and last >= due):
            return "not_due", None
        # После пропуска выпуск в 07:30 уже занимает сегодняшний день.
        issue = f"{PROJECT}/manager/{date}"
        checked, entries = source
        require(type(checked) is int and 0 < checked <= now, "Недостоверная дата сверки")
        known = db.execute("SELECT max(checked) FROM editions").fetchone()[0]
        if known and checked < known:
            return "stale", None
        used = {key for row in db.execute("SELECT keys FROM editions WHERE phase='confirmed'")
                for key in json.loads(row["keys"])}
        body, keys = compose(day, checked, [x for x in entries if x[1] != "result" or x[0] not in used])
        item = find(db, date)
        if item and checked == item["checked"] and (body, keys) != (item["body"], item["keys"]):
            return "stale", None
        db.execute("UPDATE editions SET phase='retired' WHERE phase='ready' AND day<?", (date,))
        if not item or checked > item["checked"]:
            db.execute("""INSERT INTO editions(day,issue,body,keys,checked,phase) VALUES(?,?,?,?,?,'ready')
                ON CONFLICT(day) DO UPDATE SET body=excluded.body, keys=excluded.keys, checked=excluded.checked
                WHERE phase='ready'""", (date, issue, body, keys, checked))
            item = find(db, date)
            event(db, now, item, "prepared")
        require(item["phase"] == "ready", "Устаревший выпуск")
        state = settle(db, chat, item, now)
        if state != "ready":
            return state, None
        address, wait = transport.route(chat)
        if wait:
            return wait, None
        db.execute("UPDATE editions SET phase='pending',target=?,epoch=?,token=? WHERE day=?",
                   (*address, uuid4().hex, date))
        reserved = dict(find(db, date))
        event(db, now, reserved, "claimed")
        return "pending", reserved


def tick(db, chat, now, source, hook=None):
    """Граница двух независимых транзакций. После сбоя сначала сверка, без слепого повтора."""
    status, item = claim(db, chat, now, source)
    if item is None:
        return status
    if hook:
        hook("claimed", item)
    transport.post(chat, item, now)
    if hook:
        hook("posted", item)
    with writing(db):
        actual = find(db, item["day"])
        if actual["phase"] == "confirmed":
            return "already_sent"
        if actual["token"] != item["token"]:
            return "superseded"
        return settle(db, chat, actual, now)


def item_by_number(db, day, number):
    row = find(db, day)
    require(row and row["phase"] == "confirmed", "Нет подтверждённого выпуска")
    keys = json.loads(row["keys"])
    require(type(number) is int and 1 <= number <= len(keys), "Неверный номер")
    return keys[number-1]


def previous_brief(db, chat, actor):
    """Преемнику доступен последний доставленный выпуск. Чтение не создаёт сообщения."""
    address, _ = transport.route(chat)
    require(address and actor == address[0], "Нет действующего получателя")
    row = db.execute("SELECT * FROM editions WHERE phase='confirmed' ORDER BY day DESC LIMIT 1").fetchone()
    return dict(row) if row else None
