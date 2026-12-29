"""Пилот 06. Сверка отдельных пунктов с прочитанным источником, без отправки поручений."""
import json
import re

import journal
import storage
from storage import require, sha

KINDS = ("resolution", "question", "answer")
DECISION = re.compile(r"(Раму|Крышу|Стойку) делаем [а-яё-]+\.")
DIRECT = re.compile(r"(?i)(?:а\s+)?(?:кто|что|как|где|когда|сколько|зачем|почему|чем|кому|куда|"
                    r"какой|какое|какая|какие|какую|нужно ли|нужен ли|надо ли|можно ли|стоит ли)\s+")
ANSWER = "Ответ по макету {version} ({base}). {value}"


def split(text):
    """Одно предложение на пункт. За пределами узкой формы сохраняем пробел."""
    start = 0
    quote_line = False
    expected = []
    pairs = {"«": "»", "„": "“", "“": "”", '"': '"', "\x60": "\x60", "'": "'"}
    for boundary in re.finditer(r"""[.!?…][»“”"']*(?=\s|\Z)|\n|\Z""", text):
        left = start
        fragment = text[left:boundary.end()]
        start = boundary.end()
        if not left or text[left-1] == "\n":
            quote_line = fragment.lstrip().startswith(">")
        phrase = fragment.strip()
        if not phrase:
            continue
        inside = bool(expected)
        for char in phrase:
            if expected and char == expected[-1]:
                expected.pop()
            elif char in pairs:
                expected.append(pairs[char])
        safe = (not inside and not expected and not quote_line
                and len(phrase) <= 240 and phrase.isprintable()
                and not any(c in phrase for c in '«»„“”"\x60<>'))
        if safe and DECISION.fullmatch(phrase):
            kind = "resolution"
        elif (safe and DIRECT.match(phrase) and phrase.endswith("?") and phrase.count("?") == 1
              and not any(c in phrase for c in ".!;")):
            kind = "question"
        else:
            kind = "unknown"
        yield left + fragment.index(phrase), phrase, kind


def index(db, work, actor, n, messages):
    """Вызывается в той же транзакции, что отметка чтения, до сопоставления с отчётами."""
    if not messages or any(flags for _, flags, _ in messages):
        return
    for k, (role, _, body) in enumerate(messages, 1):
        ref = f"{actor}.{n}.{k}"
        for i, (start, phrase, kind) in enumerate(split(body), 1):
            if role not in ("U", "A") or (role != "U" and kind == "resolution"):
                kind = "unknown"
            slot = f"{ref}.{i}"
            point = dict(slot=slot, t=actor, n=n, k=k, offset=start, digest=sha(phrase), kind=kind,
                         base=work["id"], version=work["version"])
            if kind == "question":
                point["question"] = phrase
            storage.observe(db, actor, "pilot.point", point)


def ledger(db):
    parts = [json.loads(r[0]) for r in db.execute(
        "SELECT value FROM observations WHERE what='pilot.point' ORDER BY seq")]
    covered = {r[0] for r in db.execute(
        "SELECT json_extract(value,'$.slot') FROM observations WHERE what='pilot.receipt'")}
    # У ответа своё основание. При закрытии пропуска не приписываем отправителю квитанцию.
    covered.update(r[0] for r in db.execute(f"""SELECT json_extract(extra,'$.answered_slot')
        FROM {storage.SELECTED} WHERE kind='вопрос' AND status='закрыто' AND subject LIKE 'pilot.q.%'"""))
    return parts, covered


def keep_question(db, point, reported):
    key = "pilot.q." + point["slot"]
    # Проверяем и историю — после ответа исходную карточку нельзя открыть заново.
    if db.execute("SELECT 1 FROM facts WHERE id=?", (key,)).fetchone():
        return key
    work = db.execute("SELECT * FROM facts WHERE id=?", (point["base"],)).fetchone()
    require(work and work["version"] == point["version"] and sha(point["question"]) == point["digest"],
            "Не совпало основание вопроса")
    ref = point["slot"].rsplit(".", 1)[0]
    opts = dict(point, owner=point["t"], level="вывод",
                next="Совету сверить вопрос с источником и получить ответ.")
    question = opts.pop("question")
    why = "Вопрос передан в итоге." if reported else "При сверке в итоге не было этого вопроса."
    journal.apply(db, dict(facts=[[key, work["domain"], "вопрос", "открыто", work["scope"],
                                   question, why, ref, opts]],
                           links=[[key, "связано", work["id"]]], note="Учёт вопроса"))
    return key


def reconcile(db):
    """Может идти после перезапуска, когда все присланные решения уже применены."""
    parts, covered = ledger(db)
    with db:
        for p in parts:
            if p["kind"] == "question" and p["slot"] not in covered:
                keep_question(db, p, False)


def match(db, actor, data):
    kind = data["kind"]
    row = db.execute("""SELECT v.n,i.k,i.role,i.digest FROM turns v JOIN items i USING(t,n)
        JOIN threads h ON h.alias=v.t WHERE v.t=? AND v.uid=? AND i.uid=?
        AND v.state='completed' AND v.read_at IS NOT NULL AND v.gap IS NULL
        AND h.checked IS NOT NULL AND h.error IS NULL AND i.flags='[]'""",
        (actor, data["turn"], data["item"])).fetchone()
    require(row, "Нет прочитанного пункта")
    n, k, role, digest = row
    if kind == "answer":
        require(role == "U" and digest == sha(ANSWER.format(**data)) and db.execute(
            "SELECT count(*) FROM items WHERE t=? AND n=?", (actor, n)).fetchone()[0] == 1,
            "Ответ автора не подтверждён")
        return n, None
    parts, _ = ledger(db)
    matches = [p for p in parts if p["n"] == n and p["k"] == k and p["kind"] == kind
               and p["digest"] == sha(data["value"]) and p["base"] == data["base"]
               and p["version"] == data["version"] and p["t"] == actor]
    require(len(matches) == 1, "Не найден однозначный пункт этой редакции")
    return n, matches[0]


def questions_only(db, earlier, part):
    """Учесть независимый пункт позднего хода, не сдвигая границу через пропущенный вопрос."""
    if not part:
        return False
    parts, covered = ledger(db)
    for n in earlier:
        gaps = [p for p in parts if p["n"] == n and p["t"] == part["t"] and p["slot"] not in covered]
        if not gaps or any(p["kind"] != "question" or p["base"] != part["base"] for p in gaps):
            return False
    return True


def complete_turn(db, part):
    """Вернуть интервал только для последнего ещё не учтённого пункта."""
    parts, covered = ledger(db)
    if part["slot"] in covered:
        return []
    covered.add(part["slot"])
    if any(p["t"] == part["t"] and p["n"] == part["n"] and p["slot"] not in covered for p in parts):
        return []
    return [[part["t"], part["n"], part["n"]]]


def record(db, work, actor, n, data, part):
    """Запись вопроса в отчёте покрывает пункт. Закрыть его может только связанный ответ."""
    kind = data["kind"]
    if kind == "answer":
        old = db.execute(f"""SELECT * FROM {storage.SELECTED} WHERE id=? AND kind='вопрос'
            AND status='открыто' AND domain=? AND version=?""",
            (data["base"], work["domain"], data["version"])).fetchone()
        require(old and old["id"].startswith("pilot.q.") and old["version"] == work["version"],
                "Нет такого открытого вопроса этой версии")
        # Закрываем только явное назначение проверяющего для того же предмета.
        subject = re.fullmatch(r"Кто проверит ([а-яё-]+)(?: перед показом)?\?", old["title"])
        answer = re.fullmatch(r"([А-ЯЁ][а-яё-]+) проверяет (мастер макета|мастер|Совет)\.", data["value"])
        require(subject and answer and subject[1] == answer[1].lower(), "Нужен явный ответ по предмету")
        key = old["id"] + "@2"
        original = json.loads(old["extra"])
        opts = dict(version=old["version"], owner=old["owner"], answered_slot=original["slot"])
        journal.apply(db, dict(facts=[[key, old["domain"], "вопрос", "закрыто", old["scope"],
            old["title"], data["value"], f"{actor}.{n}.1", opts]],
            links=[[key, "переход", old["id"]]], review=[[actor, n, n], *complete_turn(db, original)],
            note="Ответ автора"))
        return key

    slot = part["slot"]
    event = dict(review=complete_turn(db, part), note="Учтён пункт " + slot)
    if kind == "resolution":
        key = "pilot.d." + slot
        event.update(facts=[[key, work["domain"], "правило", "принято", work["scope"],
                     data["value"], "Решение автора совпало с пунктом итога.",
                     f"{actor}.{n}.{part['k']}", part]],
                     links=[[key, "связано", part["base"]]])
    else:
        key = keep_question(db, part, True)
    journal.apply(db, event)
    return key


def summary(db):
    """Два независимых результата — что вошло в отчёт и у каких вопросов ещё нет ответа."""
    parts, covered = ledger(db)
    if not parts:
        return "", ""
    open_questions = dict(db.execute(f"""SELECT id,title FROM {storage.SELECTED}
        WHERE kind='вопрос' AND status='открыто' AND subject LIKE 'pilot.q.%'"""))
    lines = []
    missing = [p for p in parts if p["slot"] not in covered]
    if missing and len(parts) > 1:
        lines.append(f"Учтено {len(parts)-len(missing)} из {len(parts)} пунктов.")
    for p in sorted(parts, key=lambda p: (p["slot"] in covered, p["kind"] != "question")):
        slot = p["slot"]
        question = open_questions.get("pilot.q." + slot)
        if question:
            state = "Ожидает ответа" if slot in covered else "Пропущен вопрос"
            lines.append(f"{state} «{question}»")
        elif slot not in covered:
            lines.append("Сверить пункт " + slot + ".")
    if not lines:
        return "", ""
    if any(p["kind"] == "question" for p in missing):
        follow = "Совету проверить, есть ли уже ответ."
    elif missing:
        follow = "Совету сверить пропущенный фрагмент."
    else:
        follow = "Совету получить ответ на открытый вопрос."
    note = " ".join(lines)
    if len(note) > 460:
        note = note[:420] + "… Остальные пункты в памяти."
    return note, follow
