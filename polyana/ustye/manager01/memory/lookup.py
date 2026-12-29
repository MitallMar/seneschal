"""Read side of project memory. Single-level links by default, full provenance on demand."""
import json
import re
from collections import defaultdict

from journal import KINDS
from storage import ALL_SELECTED, DOMAINS, SELECTED, excluded_branches, progress, require

STOP = set(("а о в во что как где по на при к со это кто из у от чем для был была или про мы ли и с не "
            "почему какой какая какие можно сейчас какие есть нам теперь за решили решения когда которому "
            "говорили принятое действует будет уже еще наш будет бы каких чем какую").split())
ALIASES = (("картограф", "карт", "план ярус"), ("харч", "провиант", "паек", "питани", "снабжен"),
           ("гдд", "gdd", "геймдизайн"), ("бой", "боя", "боев", "сражен"), ("косоход", "перевозчик", "осыпник"),
           ("снаряжен", "экипировк", "доспех"), ("травм", "ранен"), ("отравлен", "яд"),
           ("мокап", "mocap", "захват движен"), ("передач", "продолжен"),
           ("доказ", "свидетельств", "подтвержд", "подтверд"), ("прототип", "п01"),
           ("монстр", "твар", "существ"), ("оплат", "плат", "вознагражд"),
           ("отказ", "исключил", "отверг", "отклон"), ("отлож", "перенес", "перспектив"),
           ("поход", "экспедиц", "выход"), ("маршрут", "линии", "линию", "путь"),
           ("поклаж", "инвентар"), ("объем", "объём"), ("наем", "наём"),
           ("вода", "воды", "воде", "водой", "воду"), ("еда", "еду", "еды", "едой", "пищ", "провиант"),
           ("уход", "отставк"), ("заместител", "заместитель"), ("преемник", "наследник"),
           ("дневник", "личные запис"), ("спасен", "поиск пропавш"), ("наем", "найм", "наним"),
           ("легендарн", "выдающ"), ("преемствен", "преемник"), ("выигр", "побед"))


def normalize(s):
    return s.casefold().replace("ё", "е")


def tokens(s):
    normalized = normalize(s).replace("без капитана", "заместитель")
    raw = re.findall(r"\w+(?:\.\d+)*", normalized)
    return list(dict.fromkeys(x for x in raw if x not in STOP))[:14]


def prefix(s):
    if s in ("объем", "прием", "наем", "отъем"):
        return s
    if re.fullmatch("[а-я]{5,}", s):
        stem = re.sub(r"(иями|ого|его|ому|ему|ами|ями|ыми|ими|ая|яя|ия|ий|ой|ое|ее|ый|ые|ых|их|ую|ах|ях|ов|ев|ей|ом|ям|ам|ем|ы|и|а|у|е|я|ю|о|ь)$", "", s)
        return stem if len(stem) >= 3 else s
    return s


def spelling(part):
    # unicode61 keeps е and ё distinct. Expand one vowel per word, never
    # all combinations across the query. Leave the source index intact.
    term = normalize(part)
    yield term
    if len(term) <= 64:
        for i, char in enumerate(term):
            if char == "е":
                yield term[:i] + "ё" + term[i+1:]


def match_expr(parts):
    return " AND ".join("(" + " OR ".join(f'"{v}"*' for v in spelling(p)) + ")" for p in parts)


def form_key(word):
    # Keep the и in -ие/-ия and their oblique forms. Otherwise a name ending
    # in -ень and a term ending in -ение can collapse to the same prefix.
    noun = re.fullmatch(r"([а-я]{3,}и)(?:е|я|й|и|ю|ем|ям|ях|ями)", word)
    if noun:
        return noun[1]
    if re.fullmatch(r"[а-я]{3}[ыиауеяюоь]", word):
        return word[:-1]
    return prefix(word)


def search(index, c, query, limit=8, history=False):
    terms = tokens(query)
    if not terms:
        return []
    kinds = KINDS.intersection(terms) if index == "words" else set()
    codes = {term for term in terms if any(ch.isdigit() for ch in term)} if kinds else set()
    # A numbered topic has its own heading. References in the middle of
    # other headings, and subnumbers such as 07.2, are not the same topic.
    heading = (index == "words" and not history and not kinds
               and any(any(ch.isdigit() for ch in t) for t in terms)
               and any(any(ch.isalpha() for ch in t) for t in terms))
    # Only narrow the current brief. Keep fragment searches in find and docs.
    forms = set()
    if index == "words" and not history and not codes:
        forms = {form_key(t) for t in terms if re.fullmatch(r"[а-я]{3,}", t)}
    stems = [min((prefix(t), form_key(t)), key=len) if forms else prefix(t) for t in terms]
    sets = []
    for term in stems:
        alts = {term}
        for group in ALIASES:
            if any(term.startswith(x) or (len(term) >= 4 and x.startswith(term)) for x in group):
                alts.update(group)
        sets.append("(" + " OR ".join("(" + match_expr(a.split()) + ")" for a in sorted(alts)) + ")")
    strict = match_expr(stems)
    queries = [strict, " AND ".join(sets)]
    results = {}
    if index == "words":
        view = ALL_SELECTED if history else SELECTED
        order = "" if history else "historical, "
        if not history and "проверка" not in kinds:
            order += "EXISTS (SELECT 1 FROM links WHERE fact=f.id AND relation='сверено'), "
        fields = "words.label || ' ' || words.body || ' ' || words.scope AS indexed," if forms else ""
        sql = f"""SELECT f.*, {fields} json_extract(f.extra,'$.historical') IS 1 AS historical,
          bm25(words,5,1,3) AS weight FROM words
          JOIN facts f ON f.rowid=words.rowid JOIN {view} x ON x.id=f.id
          WHERE words MATCH ? ORDER BY {order}weight, f.at DESC LIMIT ?"""
    else:
        sql = """SELECT s.id,s.doc,s.line,s.heading,d.branch,d.rev,d.path,d.blob,
          snippet(paragraphs,1,'‹','›','…',34) AS snippet,
          bm25(paragraphs,2,1) AS weight FROM paragraphs JOIN sections s ON s.id=paragraphs.rowid
          JOIN docs d ON d.id=s.doc WHERE paragraphs MATCH ? AND d.active ORDER BY weight LIMIT ?"""
    fragments = {}
    for expression in dict.fromkeys(queries):
        # A short title mentioning a numbered task can outrank the task itself.
        # Compare exact kind and scope before discarding lower-ranked hits.
        size = -1 if codes or forms or heading else limit * (3 if index == 'words' else 16)
        for r in c.execute(sql, (expression, size)):
            key = r["id"] if index == "words" else (r["blob"], r["line"])
            row = dict(r)
            if forms:
                body = row.pop("indexed")
                if expression == strict:
                    words = re.findall(r"\b[а-я]+\b", normalize(body))
                    if not forms.issubset(form_key(w) for w in words):
                        fragments[key] = row
                        continue
                elif key in fragments:
                    continue
            results.setdefault(key, row)
        if sum(history or not r.get("historical") for r in results.values()) >= limit:
            break
    if fragments and not any(not r["historical"] for r in results.values()):
        results.update(fragments)
    matches = list(results.values())
    if index == "words" and not history:
        if heading:
            def topic_rank(row):
                if tokens(row["scope"].partition("·")[0]) != terms:
                    return (False, False, "")
                ongoing = (row["kind"] in ("работа", "передача")
                           and row["status"] in ("начато", "пауза", "продолжается"))
                return (True, ongoing, row["at"] if ongoing else "")
            matches.sort(key=topic_rank, reverse=True)
        matches.sort(key=lambda r: r["historical"])
    if codes:
        def direct(row):
            scope = re.findall(r"\w+(?:\.\d+)*", normalize(row["scope"]))
            return (row["kind"] in kinds, len(codes.intersection(scope)))
        matches.sort(key=direct, reverse=True)
    return matches[:limit]


def topic_words(text):
    return [form_key(t) for t in re.findall(r"\w+(?:\.\d+)*", normalize(text)) if t not in STOP]


def suggestions(c, query, limit):
    """Offer leads for long questions only, never a new match for find or docs."""
    terms = tokens(query)
    if len(terms) < 3 or limit < 1:
        return []
    kinds = set(terms) & KINDS
    keys = list(map(form_key, terms))
    wanted = set(keys)
    codes = {t for t in terms if any(ch.isdigit() for ch in t)}
    pairs = {frozenset((a, b)) for a, b in zip(keys, keys[1:]) if a != b and min(len(a), len(b)) >= 2}
    if not pairs:
        return []
    # Prefix hits are only candidates. Keep whole words near one another in
    # a title or scope. A code can also match a nonadjacent word in its scope.
    expr = " OR ".join(match_expr([t]) for t in sorted(codes or wanted))
    sql = f"""SELECT f.*, words.body AS indexed, json_extract(f.extra,'$.historical') IS 1 AS historical,
          bm25(words,5,1,3) AS weight FROM words
          JOIN facts f ON f.rowid=words.rowid JOIN {SELECTED} v ON v.id=f.id
          WHERE words MATCH ? AND NOT EXISTS
            (SELECT 1 FROM links WHERE fact=f.id AND relation='сверено')"""
    hits = []
    for item in c.execute(sql, (expr,)):
        row = dict(item)
        title, scope = topic_words(row["title"]), topic_words(row["scope"])
        body = row.pop("indexed")
        matched = wanted.intersection(title + scope)
        direct = bool(codes and row["kind"] in kinds and codes.issubset(scope))
        if direct:
            matched.add(form_key(row["kind"]))
        if len(matched) < 2:
            continue
        phrase = any(frozenset((a, b)) in pairs for field in (scope, title)
                     for d in (1, 2) for a, b in zip(field, field[d:]))
        if not phrase and not (codes and codes.issubset(scope)):
            continue
        all_hits = matched | wanted.intersection(topic_words(body))
        if not codes.issubset(all_hits):
            continue
        hints = [t for t, k in zip(terms, keys) if k in matched]
        score = (direct, not row["historical"], 0 if direct else len(all_hits), len(matched),
                 phrase, row["status"] != "закрыто", -row["weight"], row["at"])
        hits.append((score, hints, row))
    if not hits:
        return []
    hits.sort(key=lambda hit: hit[0], reverse=True)
    # Keep one topic. Two different forms of the same word count once.
    score, words, _ = hits[0]
    anchor = set(map(form_key, words))
    return [(w, row) for s, w, row in hits
            if s[0] == score[0] and len(anchor.intersection(map(form_key, w))) >= 2][:limit]


def ref(c, src):
    if src.startswith("d"):
        d, n = map(int, src[1:].split("."))
        row = c.execute("""SELECT d.*,s.heading FROM docs d JOIN sections s ON s.doc=d.id
                           WHERE d.id=? AND s.line<=? AND s.until>=?""", (d, n, n)).fetchone()
        require(row, "Нет строки")
        if row["branch"] in excluded_branches(c):
            return {"source": src, "excluded": True}
        copies = [dict(x) for x in c.execute(
            "SELECT id,branch,rev,path FROM docs WHERE blob=? AND active AND id<>?", (row["blob"], d))]
        return {"source": src, "branch": row["branch"], "commit": row["rev"], "same_text": copies,
                "path": row["path"], "line": n, "heading": row["heading"], "current": bool(row["active"])}
    t, n, k = map(int, src.split("."))
    row = c.execute("""SELECT h.role AS access,h.source,h.host,h.uuid AS thread,h.title,h.error,h.checked,v.uid AS turn,
      v.gap,i.uid AS item,i.role,i.moment,i.flags,i.digest FROM threads h JOIN turns v ON h.alias=v.t
      JOIN items i ON i.t=v.t AND i.n=v.n WHERE v.t=? AND v.n=? AND i.k=?""", (t, n, k)).fetchone()
    require(row, "Нет реплики")
    if row["access"] == "excluded":
        return {"source": src, "excluded": True}
    result = dict(row)
    result.pop("access")
    if row["role"] in ("D", "H"):
        for obs in c.execute("SELECT value FROM observations WHERE t=? AND what='extra_delivery'", (t,)):
            data = json.loads(obs[0])
            if data["n"] == n:
                for entry in data["entries"]:
                    if entry[0] == k and entry[1] == row["item"]:
                        result["supplement_position"] = entry[-1]
    return result


def edges(c, key):
    return [dict(r) for r in c.execute(f"""SELECT e.* FROM (
             SELECT relation,target AS id,'→' AS side FROM links WHERE fact=?
             UNION ALL SELECT relation,fact,'←' FROM links WHERE target=?) e
             JOIN {ALL_SELECTED} v ON v.id=e.id""", (key, key))]


def detail(c, key):
    f = c.execute(f"SELECT * FROM {ALL_SELECTED} WHERE id=?", (key,)).fetchone()
    require(f, "Нет записи")
    data = dict(f)
    data["extra"] = json.loads(f["extra"])
    data["sources"] = [ref(c, r[0]) for r in c.execute("SELECT src FROM evidence WHERE fact=?", (key,))]
    data["history"] = [dict(r) for r in c.execute(
        f"SELECT id,at,status,title,scope FROM {ALL_SELECTED} WHERE subject=? ORDER BY rev", (f["subject"],))]
    data["links"] = edges(c, key)
    data["warnings"] = warnings(c, f)
    data["owners"] = [dict(x) for x in c.execute(
        "SELECT alias,title,uuid FROM threads WHERE role!='excluded' AND alias IN (?,?)", (f["owner"], f["other"]))]
    data["current"] = bool(c.execute("SELECT id FROM current_facts WHERE id=?", (key,)).fetchone())
    return data


def rule_successors(c, key):
    """Follow explicit changes only. A matching title or newer date is not a replacement."""
    return c.execute(f"""WITH RECURSIVE successors(id) AS (
        SELECT id FROM {ALL_SELECTED} WHERE id=? AND kind='правило'
        UNION
        SELECT l.fact FROM successors old JOIN links l ON l.target=old.id
        JOIN {ALL_SELECTED} visible ON visible.id=l.fact
        WHERE l.relation IN ('замена','отмена','уточнение')
    )
    SELECT f.*,json_extract(f.extra,'$.historical') IS 1 AS historical
    FROM successors s JOIN {SELECTED} f ON s.id=f.id
    WHERE f.kind='правило' AND f.id<>? ORDER BY f.rev DESC""", (key, key))


def warnings(c, f, *, revised=None):
    result = []
    for (src,) in c.execute("SELECT src FROM evidence WHERE fact=?", (f["id"],)):
        r = ref(c, src)
        if r.get("excluded"):
            result.append("вне текущей области " + src)
        elif r.get("gap") == "только начало":
            result.append("только начало текущего треда")
        elif r.get("error") or r.get("gap"):
            result.append("пересверить " + src)
        elif not r.get("current", True):
            proof = c.execute(f"""SELECT 1 FROM links l JOIN {SELECTED} v ON l.fact=v.id
                JOIN evidence e ON e.fact=l.fact JOIN docs d ON e.src LIKE 'd'||d.id||'.%'
                WHERE l.target=? AND l.relation='сверено' AND d.active AND d.path=? AND d.branch=?""",
                (f["id"], r["path"], r["branch"])).fetchone()
            if not proof:
                result.append("пересверить " + src)
    for edge in edges(c, f["id"]):
        if edge["relation"] == "противоречие":
            result.append("противоречие " + edge["id"])
        elif edge["relation"] in ("зависит", "использует", "проверяет", "реализует", "описывает") and edge["side"] == "→":
            if not c.execute("SELECT 1 FROM current_facts WHERE id=?", (edge["id"],)).fetchone():
                result.append("сверить с новой редакцией " + edge["id"])
                if revised is not None:
                    for update in rule_successors(c, edge["id"]):
                        revised[update["id"]] = (edge["id"], update)
    return list(dict.fromkeys(result))


def graph(c, key, depth=2, limit=35):
    require(1 <= depth <= 4, "Глубина 1–4")
    seen, pending, result = {key}, [key], []
    for step in range(depth + 1):
        new = []
        for node in pending:
            row = c.execute(f"""SELECT id,status,title,scope,
                json_extract(extra,'$.historical') IS 1 AS historical FROM {ALL_SELECTED} WHERE id=?""", (node,)).fetchone()
            require(row, "Нет записи")
            links = edges(c, node)
            result.append(dict(row, depth=step, links=links, warnings=warnings(c, row)))
            for link in links:
                # Sharing a document check does not connect the subjects of the check.
                # Keep the proof in links and allow inspection via show.
                if link["relation"] == "сверено":
                    continue
                if link["id"] not in seen and len(seen) < limit:
                    new.append(link["id"])
                    seen.add(link["id"])
        pending = new
    return result


def handoff_report(c, f):
    """A later delivery by the recipient is evidence, not implicit acceptance."""
    if f["kind"] != "передача" or f["status"] not in ("начато", "приём", "продолжается", "пауза"):
        return None
    return c.execute(f"""SELECT x.*,json_extract(x.extra,'$.historical') IS 1 AS historical
        FROM links l JOIN {SELECTED} x ON x.id=l.fact
        WHERE l.target=? AND l.relation='отчёт' AND x.kind='работа' AND x.owner=?
          AND x.status IN ('сдано','принято-заказчиком','закрыто')
          AND julianday(x.at)>julianday(?)
        ORDER BY julianday(x.at) DESC,x.id LIMIT 1""", (f["id"], f["owner"], f["at"])).fetchone()


def line(c, f, report=None):
    proofs = " ".join(x[0] for x in c.execute("SELECT src FROM evidence WHERE fact=?", (f["id"],)))
    related = sorted(edges(c, f["id"]), key=lambda e: e["relation"] == "сверено")
    link = ", ".join(e["side"] + e["relation"] + " " + e["id"] for e in related[:4])
    mark = " · история проекта" if f["historical"] else ""
    next_label = "Шаг на момент передачи" if report else "Далее"
    fields = [f"[{f['id']}] {f['status']}{mark} · {f['level']} · {f['scope']} · {f['at'][:10]}",
              f["title"], f["why"], f["version"], next_label + " — " + f["follow"] if f["follow"] else None,
              f"Позднее — {report['status']} [{report['id']}]" if report else None,
              link, proofs]
    if f["kind"] == "передача" and f["rev"] > 1:
        history = list(c.execute(f"""SELECT id,status,title FROM {ALL_SELECTED} WHERE subject=? AND rev<?
                                 ORDER BY rev""", (f["subject"], f["rev"])))
        steps = [f"{r['id']} {r['status']}" for r in history]
        if steps:
            if len(steps) > 5:
                steps = steps[:3] + ["…"] + steps[-2:]
            fields.append("До этого — " + " → ".join(steps))
            first = next((r for r in history if r["status"] == "начато"), None)
            if first:
                fields.append(f"Первый запуск [{first['id']}] — {first['title']}")
    return "\n".join(x for x in fields if x) + "\n"


def concise(c, query, limit=5, domain=False, budget=4096):
    status = progress(c)
    advisory = (f"Срез {str(status['checked'] or 'не сверено')[:10]} · разобрано ходов "
                f"{status['reviewed']}/{status['seen']} · пробелов {status['gaps']} · ошибок "
                f"{status['issues'] + status['warnings']}. Отдельно по отчётам {status.get('reports', 0)}. "
                "Покрытие ограничено. Сверяйте версию и источник.\n")
    if status["unbound"]:
        advisory += f"Сверить входящие сообщения в {status['unbound']} ходах. См. unbound.\n"
    if domain:
        rows = [dict(r) for r in c.execute(f"""SELECT *,json_extract(extra,'$.historical') IS 1 AS historical
              FROM {SELECTED} WHERE domain=?
              ORDER BY historical,status IN ('открыто','пауза','неясно') DESC,at DESC LIMIT ?""", (query, limit))]
    else:
        rows = search("words", c, query, limit)
    docs, partial = [], []
    if not rows and not domain:
        docs = search("paragraphs", c, query, limit)
        if not docs:
            partial = suggestions(c, query, limit)
            rows = [r for _, r in partial]
    if rows:
        notes, shown = set(), set()
        if partial:
            advisory += ("По полному запросу совпадений нет. Ниже подсказки по части слов. "
                         "Уточните тему и сверьте основания.\n")
        blocks = []
        for i, f in enumerate(rows):
            if f["id"] in shown:
                continue
            revised = {}
            notes.update(warnings(c, f, revised=revised))
            label = "Совпали слова «" + " ".join(partial[i][0]) + "»\n" if partial else ""
            report = handoff_report(c, f)
            blocks.append(label + line(c, f, report))
            shown.add(f["id"])
            if report and report["id"] not in shown:
                notes.update(warnings(c, report))
                blocks.append("Связанный отчёт получателя\n" + line(c, report))
                shown.add(report["id"])
            for key, (old, rule) in revised.items():
                if key not in shown:
                    notes.update(warnings(c, rule))
                    blocks.append(f"По связи с {old} · новая редакция правила\n" + line(c, rule))
                    shown.add(key)
        if notes:
            advisory += "Внимание — " + ", ".join(sorted(notes)) + "\n"
    else:
        advisory += "В разобранных положениях совпадений нет. Это не доказывает отсутствия решения.\n"
        blocks = [f"Документ d{r['doc']}.{r['line']} · {r['branch']}@{r['rev'][:9]} {r['path']}\n"
                  f"{r['snippet']}\n" for r in docs]
        if docs:
            advisory += "Ниже подсказки из документов. Статус согласования по ним не установлен.\n"
    tail = "Ещё есть материалы. Уточните запрос или откройте карточку по ID.\n"
    out = advisory
    for block in blocks:
        if len((out + block + tail).encode()) > budget:
            out += tail
            break
        out += "\n" + block
    return out.strip()


def project(c):
    result = []
    for d in c.execute(f"SELECT * FROM {DOMAINS} ORDER BY id"):
        stats = defaultdict(int)
        for f in c.execute("SELECT * FROM current_facts WHERE domain=?", (d["id"],)):
            stats[f["kind"]] += 1
        result.append(dict(d, counts=dict(stats)))
    return result
