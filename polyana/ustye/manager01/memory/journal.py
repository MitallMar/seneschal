"""Human-curated atomic statements. There is deliberately no auto-approval by keywords."""
from datetime import datetime
import json
import re

from storage import encode, now, require, sha, when

KINDS = {"правило", "работа", "передача", "вопрос", "документ", "реализация",
         "проверка", "наблюдение", "расхождение", "основание", "версия"}
STATES = set(("идея обсуждение проба предварительно принято утверждено отклонено отменено заменено "
              "отложено неясно открыто записано реализовано испытано частично обнаружено нет "
              "передано приём начато пауза сдано принято-заказчиком закрыто продолжается").split())
DECISIVE = set("проба предварительно принято утверждено отклонено отменено заменено принято-заказчиком".split())
RELATIONS = set(("подтверждение уточнение дополнение исключение замена отмена противоречие переход "
                 "проверяет реализует описывает зависит использует требует продолжает выделяет "
                 "отвечает связано основано отчёт исправляет сверено").split())
SUPERSEDES = {"замена", "отмена", "переход", "уточнение"}


def evidence(c, src):
    if re.fullmatch(r"d[0-9]+\.[0-9]+", src):
        d, line = map(int, src[1:].split("."))
        row = c.execute("SELECT id FROM sections WHERE doc=? AND line<=? AND until>=?",
                        (d, line, line)).fetchone()
        require(row, f"Нет строки документа {src}")
        return "doc", None
    require(re.fullmatch(r"\d+\.\d+\.\d+", src), f"Нужна точная ссылка {src}")
    t, n, k = map(int, src.split("."))
    row = c.execute("""SELECT role,moment,started,read_at,gap,flags FROM items JOIN turns USING(t,n)
                      WHERE t=? AND n=? AND k=?""", (t, n, k)).fetchone()
    # The two original anchors remain valid during an interrupted full read and journal replay.
    require(row and (row["read_at"] or (k <= 2 and c.execute(
        "SELECT 1 FROM reads WHERE t=? AND n=? AND outcome='opening'", (t, n)).fetchone())),
        f"Нет прочитанного основания {src}")
    require(not {"empty", "truncated"}.intersection(json.loads(row["flags"])),
            "Пустая или обрезанная реплика не доказывает выбор")
    return row["role"], when(row["moment"] / 1000 if row["moment"] else row["started"])


def add_fact(c, seq, fact):
    key, domain, kind, status, scope, title, why, sources, opts = fact
    require(re.fullmatch(r"[\w.-]+(?:@[1-9]\d*)?", key) and scope and title and sources,
            "Нужны ID, область, одно положение и основания")
    subject, _, rev = key.partition("@")
    rev = int(rev or 1)
    require(kind in KINDS and status in STATES, f"Проверьте вид и статус {key}")
    refs = {s: evidence(c, s) for s in sources.split()}
    actors = {v[0] for v in refs.values()}
    moments = [x[1] for x in refs.values() if x[1]]
    if "time_ref" in opts:
        require(opts["time_ref"] in refs and refs[opts["time_ref"]][1], "Проверьте время события")
        date = refs[opts["time_ref"]][1]
    else:
        date = opts.get("date") or max(moments, default=None)
    require(date, f"Нет даты события {key}")
    datetime.fromisoformat(date)
    level = opts.get("level", "автор" if "U" in actors else "документ" if "doc" in actors else "сообщение")
    require(level in ("автор", "контекст", "документ", "сообщение", "вывод", "неясно"), "Источник")
    if level in ("автор", "контекст") or status in DECISIVE:
        require("U" in actors, "Выбор автора без его реплики")
    if status in DECISIVE or level == "контекст":
        require(why, "Нужно основание трактовки")
    if level == "контекст":
        require(len(refs) >= 2, "Нужен контекст согласия")
    if kind in ("проверка", "реализация", "версия"):
        require(opts.get("version"), "Укажите проверенную версию")
    if kind == "передача":
        require(all(k in opts for k in ("owner", "other", "next", "left", "return", "mode"))
                and opts["mode"] in ("продолжение", "часть", "отчёт")
                and opts["owner"] != opts["other"], "Проверьте границы и условия передачи")
        if status == "приём":
            require(any(s.startswith(str(opts["owner"]) + ".") and r[0] == "A" for s, r in refs.items()),
                    "Нет подтверждения от получателя")
    if kind == "работа" and status not in ("закрыто", "принято-заказчиком"):
        require("owner" in opts and opts.get("next"), "Для работы нужны ответственный и следующий шаг")
    if kind in ("расхождение", "вопрос") and status in ("открыто", "неясно"):
        require(opts.get("next"), "Укажите предмет сверки")
    rowid = c.execute("INSERT INTO facts VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (key, domain, subject, rev, kind, status, scope, title, why, opts.get("next"),
                       date, level, opts.get("version"), opts.get("owner"), opts.get("other"),
                       encode(opts), seq)).lastrowid
    c.executemany("INSERT INTO evidence VALUES(?,?,?,?)", [(key, s, *v) for s, v in refs.items()])
    body = " ".join(x for x in (why, opts.get("next"), opts.get("tags"), opts.get("version"),
                                opts.get("left"), opts.get("return")) if x)
    c.execute("INSERT INTO words(rowid,label,body,scope) VALUES(?,?,?,?)",
              (rowid, title, body, f"{key} {scope} {domain} {kind} {status}"))


def relate(c, key, relation, target):
    require(relation in RELATIONS, "Неизвестный тип связи")
    f, g = (c.execute("SELECT * FROM facts WHERE id=?", (a,)).fetchone() for a in (key, target))
    require(f and g, f"Нет одного из оснований {key} {target}")
    if relation == "сверено":
        require(f["kind"] == "проверка" and f["why"] and f["status"] == "испытано",
                "Нужны версия и результат повторного сравнения")
    if relation in SUPERSEDES:
        require(f["scope"] == g["scope"] and f["subject"] == g["subject"] and
                f["rev"] > g["rev"] and f["at"] >= g["at"], "Не совпали область, порядок или предмет")
        require(c.execute("SELECT 1 FROM current_facts WHERE id=?", (target,)).fetchone(),
                "Уже есть новая редакция")
        if g["kind"] == "правило":
            require(f["kind"] == "правило" and f["status"] in (DECISIVE | {"отложено"}) and f["why"] and
                    f["level"] in ("автор", "контекст") and relation != "переход",
                    "Сомнение или догадка не отменяют правила")
            require(g["status"] not in ("утверждено", "принято") or
                    f["status"] not in ("проба", "предварительно"), "Проба не отменяет норму")
        if relation == "переход":
            require(f["kind"] == g["kind"], "Смена вида при переходе")
    c.execute("INSERT INTO links VALUES(?,?,?)", (key, relation, target))


def bind_extra(c, t, n, seq, stamp):
    delivery = c.execute("""SELECT value FROM observations WHERE seq=? AND t=?
                            AND what='extra_delivery'""", (seq, t)).fetchone()
    require(delivery and sha(delivery[0]) == stamp, "Не совпала квитанция дополнения")
    data = json.loads(delivery[0])
    require(n == data["n"] and c.execute("""SELECT 1 FROM threads JOIN turns ON alias=t
            WHERE t=? AND n=? AND digest=? AND role='review' AND read_at IS NOT NULL AND gap IS NULL""",
            (t, n, data["base"])).fetchone(), "Не подтверждено чтение исходного хода")
    for k, uid, role, moment, size, digest, pos in data["entries"]:
        require(role in ("D", "H") and pos > 0, "Неизвестный вход")
        record = (t, n, k, uid, role, moment, size, digest, "[]")
        c.execute("INSERT OR IGNORE INTO items VALUES(?,?,?,?,?,?,?,?,?)", record)
        actual = c.execute("SELECT * FROM items WHERE t=? AND n=? AND k=?", (t,n,k)).fetchone()
        require(actual and tuple(actual) == record, "Конфликт прежнего адреса")


def apply(c, event, *, recorded_at=None):
    require(set(event) <= {"domains", "facts", "links", "review", "note", "times", "terms", "supplements", "move",
                           "priority"},
            "Неизвестный раздел")
    raw = encode(event)
    stamp = sha(raw)
    if c.execute("SELECT 1 FROM changes WHERE stamp=?", (stamp,)).fetchone():
        return "уже учтено"
    recorded_at = recorded_at or now()
    seq = c.execute("INSERT INTO changes(at,stamp,payload) VALUES(?,?,?)", (recorded_at, stamp, raw)).lastrowid
    for extra in event.get("supplements", []):
        require(event.get("note"), "Нужен разбор дополнения")
        bind_extra(c, *extra)
    for domain in event.get("domains", []):
        c.execute("INSERT INTO domains VALUES(?,?,?,?)", domain)
    for key, old, new in event.get("move", []):
        require(event.get("note") and old != new and
                c.execute("SELECT 1 FROM domains WHERE id=?", (new,)).fetchone(),
                "Нужны основание и другое направление")
        row = c.execute("SELECT rowid,scope,kind,status FROM facts WHERE id=? AND domain=?",
                        (key, old)).fetchone()
        require(row, "Изменилось направление записи")
        c.execute("UPDATE facts SET domain=? WHERE id=?", (new, key))
        c.execute("UPDATE words SET scope=? WHERE rowid=?",
                  (f"{key} {row['scope']} {new} {row['kind']} {row['status']}", row["rowid"]))
    # A sender can report an event after the receiver has already acknowledged it.
    # Retain both sources and the original timestamp in the immutable event log.
    for key, old, source, why in event.get("times", []):
        role, moment = evidence(c, source)
        require(moment and why and not c.execute(
            "SELECT 1 FROM links WHERE (fact=? OR target=?) AND relation IN "
            "('переход','замена','отмена','уточнение')", (key, key)).fetchone(),
            "Нужна ручная проверка цепочки")
        require(c.execute("UPDATE facts SET at=? WHERE id=? AND at=?",
                          (moment, key, old)).rowcount, "Устаревшая поправка")
        c.execute("INSERT OR IGNORE INTO evidence VALUES(?,?,?,?)", (key, source, role, moment))
    for fact in event.get("facts", []):
        add_fact(c, seq, fact)
    # A prototype may still be useful as evidence while no longer guiding current work.
    # Scope the display hint to the exact revision. Preserve its status, date and sources.
    for key, mode in event.get("priority", []):
        require(event.get("note") and mode in ("история", "обычный"),
                "Нужны причина и приоритет выдачи")
        row = c.execute("SELECT extra FROM facts WHERE id=?", (key,)).fetchone()
        require(row, "Нет редакции для приоритета")
        opts = json.loads(row["extra"])
        if mode == "история":
            opts["historical"] = True
        else:
            opts.pop("historical", None)
        c.execute("UPDATE facts SET extra=? WHERE id=?", (encode(opts), key))
    for key, words in event.get("terms", []):
        require(event.get("note") and isinstance(words, str) and 0 < len(words.strip()) <= 240,
                "Нужны краткие поисковые слова и причина")
        require(c.execute("""UPDATE words SET body=body||' '||?
                          WHERE rowid=(SELECT rowid FROM facts WHERE id=?)""",
                          (words.strip(), key)).rowcount, "Нет редакции для поисковых слов")
    for link in event.get("links", []):
        relate(c, *link)
    for t, first, last in event.get("review", []):
        require(1 <= first <= last and event.get("note"), "Укажите границы и итог разбора")
        for n in range(first, last + 1):
            require(c.execute("""UPDATE turns SET reviewed=? WHERE t=? AND n=? AND reviewed IS NULL
                                 AND read_at IS NOT NULL AND gap IS NULL""", (recorded_at, t, n)).rowcount,
                    f"Разбор до чтения, повтор или пробел {t}.{n}")
            c.execute("INSERT INTO reviews VALUES(?,?,?)", (t, n, seq))
    return seq


def replay(c):
    """Call only on an isolated copy. No external actions, no Codex calls."""
    journal = list(c.execute("SELECT * FROM changes ORDER BY id"))
    # Older snapshots sampled the clock once per turn, sometimes crossing
    # a second boundary. Keep that metadata only for the same replayed review.
    times = list(c.execute("""SELECT v.reviewed, v.t, v.n, r.change
        FROM turns v JOIN reviews r USING(t,n) JOIN changes j ON j.id=r.change
        WHERE v.reviewed<>j.at"""))
    for name in ("words", "reviews", "links", "evidence", "facts", "domains", "changes"):
        c.execute(f"DELETE FROM {name}")
    c.execute("UPDATE turns SET reviewed=NULL")
    for row in journal:
        require(sha(row["payload"]) == row["stamp"], "Повреждён журнал")
        require(apply(c, json.loads(row["payload"]), recorded_at=row["at"]) == row["id"],
                "Смещение журнала")
    c.executemany("""UPDATE turns SET reviewed=? WHERE t=? AND n=? AND EXISTS
                     (SELECT 1 FROM reviews r WHERE r.t=turns.t AND r.n=turns.n AND r.change=?)""",
                  times)
    return len(journal)
