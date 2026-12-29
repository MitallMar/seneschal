"""Проба 06. Один проход по учебной копии. Ни фоновой службы, ни вызова модели."""
import json
import re

from flow import STUDIO, PROJECT, IDS, binding, current, history, journal, points, storage
from flow import mail, observe, protocol, monitor
from storage import encode, require, sha

DELAY = 72 * 3600
TAIL = 3
MAX_SCREEN = 100
MAX_EXTRA = 2
MAX_TEXT = 4000
MAX_ITEM = 650
REFERENCE = re.compile(r"\b(?:ход|ходе|хода)\s*№?\s*(\d{1,6})\b", re.I)


def last(db, kind):
    row = db.execute("SELECT value FROM observations WHERE t=? AND what=? ORDER BY seq DESC LIMIT 1",
                     (STUDIO, "idle." + kind)).fetchone()
    return json.loads(row[0]) if row else None


def inspect(db, api, now):
    """Только метаданные. Считаем полные часы от последнего завершения, не от updatedAt."""
    require(type(now) is int and now > 0, "Нужно время сверки в секундах Unix")
    binding(db, STUDIO)
    try:
        problems = history.sync(db, api, aliases={STUDIO})["problems"]
    except (OSError, ValueError):
        return dict(state="unavailable")
    row = binding(db, STUDIO)
    if problems or row["archived"]:
        return dict(state="unavailable")
    turns = list(db.execute("SELECT * FROM turns WHERE t=? ORDER BY n", (STUDIO,)))
    if not turns or any(x["state"] not in ("completed", "interrupted", "failed") for x in turns):
        return dict(state="busy" if turns else "empty")
    if any(not x["ended"] or not x["started"] or not 0 < x["started"] <= x["ended"] <= now
           for x in turns):
        return dict(state="unknown_time")
    latest = turns[-1]
    end = max(x["ended"] for x in turns)
    due = end + DELAY
    head = latest["uid"]
    pending = [x["n"] for x in turns if not x["reviewed"]]
    state = dict(head=head, due=due, end=end, pending=pending, revision=row["revision"])
    if not pending:
        return dict(state="covered", **state)
    done = last(db, "done")
    if done and done["head"] == head:
        return dict(state="sampled", **state)
    if now < due:
        return dict(state="waiting", **state)
    draft = last(db, "draft")
    if draft and draft["head"] == head:
        return dict(state="prepared", **state)
    # Прежний остаток не попадает в следующую выборку при каждом новом сообщении.
    floor = max((x["through"] for x in (draft, done) if x), default=0)
    eligible = [x["n"] for x in turns if x["n"] > floor and not x["reviewed"] and not x["read_at"]]
    return dict(state="due" if eligible else "needs_check", tail=eligible[-TAIL:],
                through=latest["n"], **state)


def extract(db, api, n, remaining):
    batch, receipt = history.collect(db, api, STUDIO, retry=True, only=n)
    require(len(batch) == 1 and batch[0][1] == n, "Изменился остаток")
    _, _, _, state, messages, _ = batch[0]
    rows = []
    incomplete = not messages or state != "completed"
    for k, (role, flags, text) in enumerate(messages, 1):
        if role not in ("U", "A") or flags or not text.strip() or len(text) > min(MAX_ITEM, remaining):
            incomplete = True
            continue
        rows.append(dict(ref=f"{STUDIO}.{n}.{k}", role=role, text=text))
        remaining -= len(text)
    return rows, receipt, incomplete, remaining


def same_head(plan, other):
    return all(k in other and plan[k] == other[k] for k in ("head", "end", "revision", "pending"))


def get_packet(root, ticket):
    protocol.fingerprint(ticket)
    raw = observe.read_file(root / (ticket + ".json"))
    require(sha(raw) == ticket, "Изменилась выборка")
    return protocol.decode(raw)


def direct(item):
    return any(kind == "question" for _, _, kind in points.split(item["text"]))


class PassReader:
    """Повторно использовать страницы реестра только внутри одной выборки."""
    def __init__(self, source):
        self.source = source
        self.pages = {}

    def call(self, method, params):
        if method != "thread/list":
            return self.source.call(method, params)
        key = encode(params)
        if key not in self.pages:
            self.pages[key] = self.source.call(method, params)
        return self.pages[key]


def prepare(db, api, root, now, *, screen=False):
    """Создать или найти одну выборку для читателя. Содержимое остаётся у стенда."""
    reader = PassReader(api)
    plan = inspect(db, reader, now)
    if plan["state"] == "prepared":
        return last(db, "draft")["ticket"]
    if plan["state"] != "due":
        return None
    work = current(db)
    items, receipts, partial = [], [], []
    selected = list(plan["tail"])
    remaining = MAX_TEXT

    def read(n):
        nonlocal remaining
        rows, receipt, incomplete, remaining = extract(db, reader, n, remaining)
        items.extend(rows)
        receipts.append(receipt)
        if incomplete:
            partial.append(n)

    for n in reversed(selected):
        read(n)
    # Только номер более раннего непрочитанного хода этого же учебного источника.
    references = {int(m[1]) for item in items if item["role"] == "U"
                  for m in REFERENCE.finditer(item["text"])}
    eligible = {x[0] for x in db.execute(
        "SELECT n FROM turns WHERE t=? AND n<? AND read_at IS NULL", (STUDIO, min(selected)))}
    focus = sorted(references & eligible)
    if len(focus) == 1 and remaining:
        read(focus[0])
        selected.append(focus[0])
    if screen:
        # Альтернативная проба. Короткий контекст для читателя, больше местных чтений.
        # Не обходить старый остаток повторно при каждом следующем периоде простоя.
        previous = last(db, "draft")
        floor = previous["through"] if previous else 0
        older = [n for n in sorted(eligible, reverse=True) if n not in selected and n > floor]
        extra = 0
        for n in older[:MAX_SCREEN-len(selected)]:
            rows, receipt, incomplete, space = extract(db, reader, n, remaining)
            receipts.append(receipt)
            if not incomplete and extra < MAX_EXTRA and any(map(direct, rows)):
                selected.append(n)
                items.extend(rows)
                remaining = space
                extra += 1
    # Перед выдачей всегда свежие метаданные, без страниц из начала прохода.
    require(same_head(plan, inspect(db, api, now)) and current(db)["id"] == work["id"],
            "Новая активность во время чтения")
    items.sort(key=lambda i: tuple(map(int, i["ref"].split("."))))
    signals = [item["ref"] for item in items if direct(item)]
    context = [dict(r) for r in db.execute(f"""SELECT id,title,status,follow FROM {storage.SELECTED}
        WHERE domain=? ORDER BY at DESC,id LIMIT 5""", (PROJECT,))]
    packet = dict(project=PROJECT, thread=IDS[STUDIO], head=plan["head"], end=plan["end"],
                  base=work["id"], version=work["version"], context=context, selected=sorted(selected),
                  partial=sorted(partial), outside=sorted(set(plan["pending"])-set(selected)),
                  messages=items, direct_questions=signals, chars=MAX_TEXT-remaining)
    body = encode(packet).encode()
    ticket = sha(body)
    mail.atomic(root / (ticket + ".json"), body)
    with db:
        for receipt in receipts:
            history.acknowledge(db, receipt)
        storage.observe(db, STUDIO, "idle.draft", dict(
            ticket=ticket, head=plan["head"], through=plan["through"], at=now,
            end=plan["end"], revision=plan["revision"], pending=plan["pending"],
            screen=screen, opened=len(receipts)))
    return ticket


# Результат смыслового разбора поступает отдельно. Скрипт проверяет основания и границы.
TYPES = {
    "decision": ("правило", "принято", "U"),
    "conflict": ("расхождение", "неясно", ""),
    "question": ("вопрос", "открыто", ""),
    "unfinished": ("проверка", "частично", "UA"),
    "hold": ("наблюдение", "отложено", "U"),
}


def record(db, api, root, now, report):
    protocol.fields(report, "ticket findings context next")
    ticket = protocol.fingerprint(report["ticket"])
    fingerprint = sha(encode(report))
    done = last(db, "done")
    if done and done["ticket"] == ticket:
        require(done["fingerprint"] == fingerprint, "Конфликт одного разбора")
        return done
    draft = last(db, "draft")
    require(draft and draft["ticket"] == ticket, "Нет такой выборки")
    packet = get_packet(root, ticket)
    state = inspect(db, api, now)
    require(state["state"] == "prepared" and same_head(draft, state), "Тред изменился")
    require(packet["thread"] == IDS[STUDIO] and packet["project"] == PROJECT, "Чужая выборка")
    protocol.line(report["next"], 200)
    require(type(report["findings"]) is list and len(report["findings"]) <= 8
            and type(report["context"]) is list, "Состав разбора")
    messages = {x["ref"]: x for x in packet["messages"]}
    reviewed = sorted(set(packet["selected"]) - set(packet["partial"]))
    used = set(report["context"])
    facts, links = [], []
    with db:
        db.execute("BEGIN IMMEDIATE")
        work = current(db)
        require(work["id"] == packet["base"] and work["version"] == packet["version"],
                "Сменилась редакция работы")
        for ref, item in messages.items():
            src = db.execute("SELECT role,digest FROM items WHERE t=? AND n=? AND k=?",
                             tuple(map(int, ref.split(".")))).fetchone()
            require(src and tuple(src) == (item["role"], sha(item["text"])), "Изменилось основание")
        for i, finding in enumerate(report["findings"], 1):
            protocol.fields(finding, "kind title refs why", "next compare")
            for name in ("title", "why"):
                protocol.line(finding[name], 180)
            code, refs = finding["kind"], finding["refs"]
            require(code in TYPES and type(refs) is list and refs and set(refs) <= messages.keys(),
                    "Основание вне выборки")
            kind, status, roles = TYPES[code]
            require(set(roles) <= {messages[r]["role"] for r in refs}, "Не подтверждена роль")
            require(all(int(r.split(".")[1]) in reviewed for r in refs), "Неполный ход")
            used.update(refs)
            key = f"pilot.idle.{draft['through']}.{i}"
            opts = dict(version=work["version"], level="автор" if code in ("decision", "hold") else "вывод")
            if code != "decision":
                protocol.line(finding.get("next"), 180)
                opts["next"] = finding["next"]
            facts.append([key, PROJECT, kind, status, work["scope"], finding["title"], finding["why"],
                          " ".join(refs), opts])
            links.append([key, "связано", work["id"]])
            if code == "conflict":
                other = finding.get("compare")
                require(other in {x["id"] for x in packet["context"]} and db.execute(
                    f"SELECT 1 FROM {storage.SELECTED} WHERE id=?", (other,)).fetchone(),
                    "Не подтверждено прежнее решение")
                links.append([key, "противоречие", other])
        require(used == messages.keys(), "Не все реплики разобраны")
        require(sum(len(x[5]) + 1 for x in facts) <= 1100, "Сократите сведения для сводки")
        journal.apply(db, dict(note="Выборочная ревизия " + ticket, facts=facts, links=links,
                               review=[[STUDIO, n, n] for n in reviewed]))
        result = dict(ticket=ticket, fingerprint=fingerprint, head=state["head"],
                      through=draft["through"], reviewed=reviewed, left=sorted(set(state["pending"])-set(reviewed)),
                      next=report["next"], facts=[x[0] for x in facts], at=now)
        storage.observe(db, STUDIO, "idle.done", result)
    return result


def publish(db, root):
    """Локальный снимок 05. Старая дата обсуждения сохраняется при показе результата."""
    done = last(db, "done")
    require(done, "Нет завершённой ревизии")
    row = binding(db, STUDIO)
    require(not row["error"] and db.execute("SELECT uid FROM turns WHERE t=? ORDER BY n DESC LIMIT 1",
            (STUDIO,)).fetchone()[0] == done["head"], "Ревизия устарела")
    uid = row["uuid"]
    facts = dict(db.execute(f"SELECT id,title FROM {storage.SELECTED}"))
    require(all(key in facts for key in done["facts"]), "Устаревший результат")
    seen = len(done["reviewed"])
    size = seen + len(done["left"])
    coverage = f"Разобрано {seen} из {size} ходов."
    lines = [coverage] + [facts[k] for k in done["facts"]]
    stamp = done["at"]
    live = {uid: dict(cwd=PROJECT, section=dict(name=monitor.SECTION), name=row["title"],
                      updatedAt=row["updated"])}
    people = {uid: dict(row)}
    records = {}
    patch = dict(id=uid, status="check", title=current(db)["scope"], stamp=stamp,
                 line="Лёгкая ревизия · 72 часа", result=" ".join(lines), next=done["next"],
                 fact=done["facts"][0] if done["facts"] else current(db)["id"],
                 hold=True, label="Учебная ревизия после простоя")
    monitor.register(patch, records, people, live, {PROJECT}, stamp)
    clock = monitor.as_msk(stamp)
    cards = monitor.select(live, people, records, facts, clock, {PROJECT})
    return monitor.save(root, cards, clock, storage.when(stamp), include_steps=True)
