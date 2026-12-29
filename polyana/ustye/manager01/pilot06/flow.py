"""Одна учебная работа. Нет доступа к Codex, рабочим каталогам и отправке сообщений."""
from pathlib import Path
import json
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / name) for name in ("memory", "monitor", ".")]
import history
import journal
import lookup
import monitor
import points
import storage
from receiver import mail, observe, protocol
from storage import encode, require, sha

PROJECT = "pilot-06"
WORK = "pilot.lamp"
RULE = "pilot.glass"
SCOPE = "Учебный макет маяка"
STUDIO, MAKER, OFFICE = 1, 2, 3
NAMES = {STUDIO: "Совет", MAKER: "Мастер макета", OFFICE: "Управляющий"}
IDS = {i: f"00000000-0000-0000-0000-0000000006{i:02}" for i in NAMES}
# Предыдущее состояние, источник, роль реплики, новый статус, адресат, показ в 05.
STEPS = {
    "decision": ("waiting", STUDIO, "U", "передано", MAKER, "ready"),
    "received": ("decision", MAKER, "A", "приём", None, "ready"),
    "result": ("received", MAKER, "A", "сдано", OFFICE, "review"),
    "returned": ("result", OFFICE, "A", "приём", None, "review"),
    "shown": ("returned", MAKER, "A", "сдано", None, "decision"),
    "partial": ("shown", OFFICE, "U", "частично", MAKER, "active"),
    "noted": ("partial", MAKER, "A", "частично", None, "active"),
}
# Строгая форма учебного первоисточника, не распознавание команд в свободном тексте.
TEXT = {
    "decision": "Для макета {version} выбираю {value}. Передай Управляющему.",
    "received": "Получил решение по макету {version} ({base}).",
    "result": "Итог по макету {version} ({base}). {value}",
    "returned": "Получил итог по макету {version} ({base}).",
    "shown": "Показал автору макет {version} ({base}).",
    "partial": "У макета {version} ({base}) принимаю стекло. {value}",
    "noted": "Получил замечание по макету {version} ({base}).",
}
REPORT = re.compile(r"Итог по макету (v[1-9]\d*) \((pilot\.lamp@\d+)\)\. (.+)")


def binding(db, actor):
    row = db.execute("SELECT * FROM threads WHERE alias=?", (actor,)).fetchone()
    require(row and actor in IDS and row["uuid"] == IDS[actor] and row["root"] == PROJECT
            and row["role"] == "review" and row["source"] == "codex" and row["host"] == "local",
            "Нет учебной привязки")
    return row


def current(db):
    rows = db.execute(f"SELECT * FROM {storage.SELECTED} WHERE subject=?", (WORK,)).fetchall()
    require(len(rows) == 1, "Нужна одна действующая редакция")
    row = dict(rows[0])
    row.update(json.loads(row.pop("extra")))
    return row


def inbox(db, actor):
    """Адресная ссылка доступна до подтверждения. Само чтение ничего не запускает."""
    binding(db, actor)
    row = current(db)
    if row.get("to") != actor:
        return None
    return lookup.detail(db, row["id"])


def packet(actor, turn, item, kind, base, version, value="", *, ticket=None):
    data = dict(schema=1, project=PROJECT, work=WORK, sender=IDS[actor], turn=turn, item=item,
                kind=kind, base=base, version=version, value=value)
    return dict(data, ticket=ticket or sha(encode(data)))


def validate(actor, data):
    protocol.fields(data, "schema project work sender turn item kind base version value ticket")
    require(type(data["schema"]) is int and data["schema"] == 1 and data["project"] == PROJECT
            and data["work"] == WORK, "Неверный проект, работа или формат")
    protocol.fingerprint(data["ticket"])
    for key in ("turn", "item", "kind"):
        protocol.token(data[key])
    for key in ("base", "version", "value"):
        if key != "value" or data[key] != "":
            protocol.line(data[key], 240)
    kind = data["kind"]
    if kind in points.KINDS:
        expected = OFFICE if kind == "answer" else STUDIO
        require(actor == expected and data["sender"] == IDS[expected] and data["value"],
                "Неверный отправитель пункта")
        return kind
    require(kind in STEPS and STEPS[kind][1] == actor and data["sender"] == IDS[actor],
            "Отправитель не уполномочен")
    require(("{value}" in TEXT[kind]) == bool(data["value"]), "Проверьте содержание")
    if kind == "decision":
        require(re.fullmatch(r"[а-яё]+ стекло", data["value"]), "Нет однозначного выбора стекла")
    if kind == "partial":
        require(re.fullmatch(r"Мастеру [а-яё ,–-]*крепление[а-яё ,–-]*\.", data["value"]),
                "Нужно явное замечание к креплению")
    return kind


def put(root, actor, data):
    """Неизменяемый файл у источника остаётся доступен и без приёмника."""
    path = observe.folder(root / NAMES[actor])
    raw = encode(data).encode()
    require(len(raw) <= protocol.LIMIT, "Пакет слишком велик")
    name = sha(raw) + ".json"
    mail.atomic(path / name, raw)
    return name


def scan(db, api, root):
    """Не разрешаем чтение вне трёх учебных ID. Разбор и чтение отмечаются отдельно."""
    for actor in IDS:
        binding(db, actor)
    problems = history.sync(db, api, aliases=set(IDS))["problems"]
    for actor in IDS:
        if actor in problems:
            continue
        try:
            batch, receipt = history.collect(db, api, actor, maximum=30, retry=True)
            if not receipt:
                continue
            for _, n, _, state, messages, _ in batch:
                if actor != MAKER or state != "completed" or len(messages) != 1:
                    continue
                role, flags, body = messages[0]
                match = REPORT.fullmatch(body)
                if role == "A" and not flags and match and len(body) <= 400:
                    # Единственное автоматическое восстановление — точный отчёт исполнителя.
                    ref = lookup.ref(db, f"{actor}.{n}.1")
                    version, base, value = match.groups()
                    data = packet(actor, ref["turn"], ref["item"], "result", base, version, value)
                    try:
                        validate(actor, data)
                    except ValueError:
                        continue  # Длинный или неоднозначный итог останется на сверку.
                    # Ищем сам пункт, даже если его отправили с другой квитанцией.
                    queued, errors = pending_files(db, root, (actor,))
                    if not errors and not any(p["turn"] == ref["turn"] for _, p in queued):
                        put(root, actor, data)
                        with db:
                            storage.observe(db, actor, "pilot.reconstructed", dict(turn=ref["turn"]))
            with db:
                history.acknowledge(db, receipt)
                work = current(db)
                if actor == STUDIO and work["stage"] == "received":
                    for _, n, _, state, messages, _ in batch:
                        if state == "completed":
                            points.index(db, work, actor, n, messages)
        except (ValueError, OSError) as exc:
            problems[actor] = str(exc)
    return problems


def proof(db, actor, data, kind):
    row = binding(db, actor)
    require(row["checked"] and not row["error"], "Источник недоступен")
    source = db.execute("""SELECT v.n,v.read_at,v.state,v.gap,i.role,i.digest,i.flags,
        (SELECT count(*) FROM items j WHERE j.t=v.t AND j.n=v.n) AS size
        FROM turns v JOIN items i USING(t,n)
        WHERE v.t=? AND v.uid=? AND i.uid=? AND i.k=1""",
        (actor, data["turn"], data["item"])).fetchone()
    require(source and source["read_at"] and not source["gap"] and source["state"] == "completed"
            and source["size"] == 1 and source["flags"] == "[]", "Нет полного основания")
    require(source["role"] == STEPS[kind][2] and
            source["digest"] == sha(TEXT[kind].format(**data)), "Не совпала роль или реплика")
    return source["n"]


def advance(db, old, actor, n, data, kind):
    previous, _, _, status, target, display = STEPS[kind]
    require(old["stage"] == previous and data["base"] == old["id"], "Не та редакция поручения")
    version = data["version"]
    expected = f"v{int(old['version'][1:]) + 1}" if kind == "decision" else old["version"]
    require(version == expected, "Не та версия макета")
    require(old.get("to") in (actor, None), "Не тот получатель")
    key = f"{WORK}@{old['rev'] + 1}"
    ref = f"{actor}.{n}.1"
    opts = dict(owner=MAKER, stage=kind, version=version, to=target, display=display,
                rule=RULE+"@2", ticket=data["ticket"])
    facts, links = [], [[key, "переход", old["id"]], [key, "зависит", opts["rule"]]]
    value = data["value"]
    if kind == "decision":
        title = f"Для макета {version} выбрано {value}."
        facts.append([opts["rule"], PROJECT, "правило", "принято", SCOPE, title,
                      "Автор изменил выбор и поручил передачу.", ref, {"version": version}])
        links.append([opts["rule"], "замена", RULE])
        follow = "Мастеру макета подтвердить получение решения."
    elif kind == "received":
        title = f"Мастер получил решение для {version}."
        follow = "Мастеру проверить стекло и крепление, вернуть итог Управляющему."
    elif kind == "result":
        title = f"Макет {version} сдан. {value}"
        follow = "Управляющему подтвердить получение отчёта."
        opts["report"] = key
    elif kind == "returned":
        title = f"Управляющий получил отчёт по {version}."
        follow = "Мастеру показать макет автору."
    elif kind == "shown":
        title = f"Автору показан макет {version}."
        follow = "Автору оценить стекло и крепление."
    elif kind == "partial":
        title = f"Автор принял стекло макета {version}. Крепление требует доработки."
        opts.update(accepted="стекло", left="крепление", revision=value)
        follow = "Подтвердить получение замечания. " + value
    else:
        title = f"Стекло макета {version} принято. Мастер получил замечание к креплению."
        opts.update({k: old[k] for k in ("accepted", "left", "revision")})
        links.append([key, "основано", old["id"]])
        follow = old["revision"]
    if old.get("report"):
        opts["report"] = old["report"]
        links.append([key, "основано", old["report"]])
    opts["next"] = follow
    facts.append([key, PROJECT, "работа", status, SCOPE, title, NAMES[actor], ref, opts])
    journal.apply(db, dict(facts=facts, links=links, review=[[actor, n, n]], note=kind))
    return key


def receive(db, actor, data):
    """Транзакция включает ссылку для адресата, смену редакции и квитанцию."""
    kind = validate(actor, data)
    ticket = data["ticket"]
    fingerprint = sha(encode({k: v for k, v in data.items() if k != "ticket"}))
    with db:
        db.execute("BEGIN IMMEDIATE")
        seen = db.execute("""SELECT value FROM observations WHERE what='pilot.receipt'
            AND json_extract(value,'$.ticket')=?""", (ticket,)).fetchone()
        if seen:
            receipt = json.loads(seen[0])
            require(receipt["fingerprint"] == fingerprint, "Конфликт квитанции")
            return receipt["fact"]
        if kind in points.KINDS:
            binding(db, actor)
            n, part = points.match(db, actor, data)
        else:
            n, part = proof(db, actor, data, kind), None
        slot = part["slot"] if part else None
        # У нескольких пунктов одного хода разные квитанции. Смена ID не меняет пункт.
        earlier = db.execute("""SELECT value FROM observations WHERE what='pilot.receipt'
            AND t=? AND json_extract(value,'$.n')=? AND json_extract(value,'$.slot') IS ?""",
            (actor, n, slot)).fetchone()
        if earlier:
            receipt = json.loads(earlier[0])
            require(receipt["fingerprint"] == fingerprint, "Конфликт операции")
            key = receipt["fact"]
        else:
            earlier = [r[0] for r in db.execute("SELECT n FROM turns WHERE t=? AND n<? AND reviewed IS NULL",
                                                (actor, n))]
            require(not earlier or points.questions_only(db, earlier, part), "Пробел в предыдущем ходе")
            if kind in points.KINDS:
                key = points.record(db, current(db), actor, n, data, part)
            else:
                key = advance(db, current(db), actor, n, data, kind)
        storage.observe(db, actor, "pilot.receipt",
                        dict(n=n, slot=slot, ticket=ticket, fingerprint=fingerprint, fact=key,
                             file=sha(encode(data))))
        return key


def pending_files(db, root, actors=IDS):
    """По имени уже учтённого файла достаточно сверить квитанцию его отправителя."""
    known = {(r[0], r[1]) for r in db.execute(
        "SELECT t,json_extract(value,'$.file') FROM observations WHERE what='pilot.receipt'")}
    todo, errors = [], {}
    for actor in actors:
        try:
            folder = observe.folder(root / NAMES[actor])
            files = sorted(path for path in folder.iterdir() if path.suffix == ".json")
        except (ValueError, OSError):
            errors[actor] = "Нет доступа к очереди «" + NAMES[actor] + "»."
            continue
        for path in files:
            if (actor, path.stem) in known:
                continue
            try:
                raw = observe.read_file(path, protocol.LIMIT)
                data = protocol.decode(raw)
                require(path.stem == sha(raw) and encode(data).encode() == raw, "Изменён пакет")
                validate(actor, data)
                todo.append((actor, data))
            except observe.BAD_INPUT as exc:
                errors[path.name] = str(exc)
            except OSError:
                errors[path.name] = "Пакет недоступен."
    return todo, errors


def drain(db, root):
    todo, errors = pending_files(db, root)
    # Возможна доставка подтверждения раньше его основания. Порядок задают переходы.
    order = [*STEPS, *points.KINDS]
    sequence = {(t, uid): n for t, uid, n in db.execute("SELECT t,uid,n FROM turns")} if todo else {}
    for actor, data in sorted(todo, key=lambda x: (order.index(x[1]["kind"]),
                                                   sequence.get((x[0], x[1]["turn"]), 0))):
        try:
            receive(db, actor, data)
        except ValueError as exc:
            errors[data["ticket"]] = str(exc)
    return errors


def publish(db, root, issues):
    """Снимок всегда выводится из действующей редакции 03, даже после обрыва записи 05."""
    row = current(db)
    owner = binding(db, row["owner"])
    uid = owner["uuid"]
    stamp = max(int(time.time()), owner["updated"])
    snapshot_time = monitor.as_msk(stamp)
    people = {uid: dict(owner)}
    listing = {uid: dict(cwd=PROJECT, section=dict(name=monitor.SECTION),
                         name=owner["title"], updatedAt=owner["updated"])}
    pending = [f"{t}.{n}" for t, n in db.execute(
        "SELECT t,n FROM turns WHERE reviewed IS NULL ORDER BY t,n")]
    warnings = []
    note, follow = points.summary(db)
    if note:
        warnings.append(note)
    if row["stage"] in ("returned", "shown"):
        warnings.append(lookup.detail(db, row["report"])["title"])
    if issues:
        reason = " ".join(next(iter(issues.values())).split())[:160].rstrip(".")
        warnings.append("Сверить источник или пакет. " + reason + ".")
    indexed = {f"{p['t']}.{p['n']}" for p in points.ledger(db)[0]}
    other = [r for r in pending if r not in indexed]
    if other:
        warnings.append("Ожидают сверки " + ", ".join(other[:5]) + ".")
    if row.get("to"):
        warnings.append("Нет подтверждения от адресата «" + NAMES[row["to"]] + "».")
    display = "active" if follow else row["display"]
    record = dict(id=uid, status="check" if pending or issues else display,
                  stamp=stamp, title=SCOPE, line=row["status"].capitalize() + " · " + row["version"],
                  result=" ".join([row["title"], *warnings]), next=follow or row["follow"],
                  fact=row["id"], hold=True, label="Проба 06 · " + row["id"])
    records = {}
    monitor.register(record, records, people, listing, {PROJECT}, stamp)
    facts = {r[0] for r in db.execute(f"SELECT id FROM {storage.SELECTED}")}
    cards = monitor.select(listing, people, records, facts, snapshot_time, {PROJECT})
    checked = storage.progress(db)["checked"]
    return monitor.save(root, cards, snapshot_time, checked, include_steps=True)


def refresh(db, api, root):
    issues = scan(db, api, root)
    issues.update(drain(db, root))
    points.reconcile(db)
    publish(db, root, issues)
    return read_view(db, root)


def read_view(db, root):
    """Проверка перед выдачей за пределы окна. При рассинхронизации нужна новая сверка."""
    folder = observe.folder(root / monitor.CURRENT)
    data = protocol.decode(observe.read_file(folder / monitor.SNAPSHOT))
    brief = observe.read_file(folder / monitor.SUMMARY).decode("utf-8")
    card, = data["cards"]
    require(data["brief"] + "\n" == brief and card["next"] in brief and card["result"] in brief,
            "Разошлись окно и сводка")
    if not card["unverified"]:
        actual = current(db)
        note, follow = points.summary(db)
        require(card["fact"] == actual["id"] and card["next"] == (follow or actual["follow"])
                and (not note or note in card["result"]),
                "Снимок отстал от памяти")
    return data
