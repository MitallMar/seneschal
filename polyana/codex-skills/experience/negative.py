"""Evidence-backed project setbacks. Search and review cannot run a trial."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import guide as G
import learn as L
from shadow import index_document

SEEDS = Path("polyana/codex-skills/experience/setbacks")
INBOX = Path("outputs/experience-setbacks/records")
FACTORS = {"input", "method", "conditions", "measurement", "sample", "version"}
KINDS = {
    "limit": "граница метода",
    "corrected": "проверено исправление",
    "unresolved": "причина не установлена",
}
FIELDS = {
    "id",
    "scope",
    "trial",
    "attempts",
    "kind",
    "match",
    "observed",
    "cause",
    "alternative",
    "factors",
    "test",
    "sources",
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def plain(s):
    require(
        isinstance(s, str)
        and s.strip() == s
        and not re.search(
            r"(?i)\b[A-Z]:/|[\w.+-]+@[\w.-]+\.[a-z]+|\b[\da-f]{8}-[\da-f]{4}-[\da-f]{4}-|gh[pousr]_|(?:ключ|token)\s*[:=]",
            s,
        ),
        "Только краткое техническое наблюдение",
    )
    return L.clean(s)


def unique(items):
    result = dict(items)
    require(len(items) == len(result), "Повтор поля JSON")
    return result


def validate(r):
    require(isinstance(r, dict) and set(r) == FIELDS, "Сверьте поля с negative.md")
    require(re.fullmatch("[a-z][a-z0-9-]{2,52}", r["id"]), "Нужен короткий ID")
    require(
        r["scope"] in set(G.SCOPES) - {"all", "harness"} and r["kind"] in KINDS,
        "Область или тип",
    )
    require(
        r["attempts"] is None or type(r["attempts"]) is int and r["attempts"] > 0,
        "Число попыток или null",
    )
    for k in ("trial", "observed", "alternative", "test"):
        plain(r[k])
    if r["kind"] == "unresolved":
        require(r["cause"] is None, "Причина не установлена")
    if r["cause"] is not None:
        plain(r["cause"])
    require(
        isinstance(r["factors"], dict)
        and r["factors"]
        and r["factors"].keys() <= FACTORS,
        "Факторы",
    )
    for v in r["factors"].values():
        plain(v)
    require(
        isinstance(r["match"], list) and 1 <= len(r["match"]) <= 10,
        "Нужны поисковые сочетания",
    )
    for phrase in r["match"]:
        require(len(G.tokens(plain(phrase))) >= 2, "Нужны два слова в сочетании")
    require(
        isinstance(r["sources"], list) and 1 <= len(r["sources"]) <= 5,
        "Нужны первичные основания",
    )


def positions(root, path, cache):
    if path not in cache:
        branch, sep, name = path.rpartition(":")
        require(
            re.fullmatch(r"(?:[\w.-]+/)*[\w.-]+\.md", name)
            and all(not x.startswith(".") for x in name.split("/"))
            and G.selected(name)
            and not name.startswith(
                ("outputs/", "polyana/codex-skills/experience/setbacks/")
            ),
            "Недопустимый путь",
        )
        if sep:
            require(
                branch in G.BRANCHES and branch != "codex/ustye", "Ветка вне области"
            )
            if branch in G.USTYE_PATHS:
                require(
                    any(
                        name.startswith(prefix.rstrip("/") + "/") or name == prefix
                        for prefix in G.USTYE_PATHS[branch]
                    ),
                    "Каталог вне области",
                )
            raw = G.git(root, "show", "origin/" + branch + ":" + name)
        else:
            require(name.startswith(("polyana/", "Ork/")), "Нужен отчёт проекта")
            raw = L.read(L.safe(root, name))
        require(len(raw) <= G.DOC_MAX, "Слишком большой отчёт")
        cache[path] = (raw.decode("utf-8-sig").splitlines(), index_document(raw)[1])
    return cache[path]


def prepare(root, row):
    validate(row)
    anchors = []
    cache = {}
    for source in row["sources"]:
        name, _, n = source.rpartition(":")
        lines, index = positions(root, name, cache)
        require(
            re.fullmatch("[1-9][0-9]{0,5}", n) and int(n) <= len(lines), "Нет строки"
        )
        line = lines[int(n) - 1].strip()
        h = L.digest(line.encode())
        require(
            len(line) >= 15 and not line.startswith("#") and index[h] == int(n),
            "Нужна уникальная содержательная строка",
        )
        anchors.append({"path": name, "sha256": h})
    require(len({a["sha256"] for a in anchors}) == len(anchors), "Повтор основания")
    return dict(row, sources=anchors)


def inventory(root, scope="all"):
    active, warnings = [], []
    cache = {}
    for folder in (SEEDS, INBOX):
        try:
            directory = L.safe(root, folder)
        except (ValueError, OSError, RuntimeError):
            warnings.append("Каталог недоступен " + folder.as_posix())
            continue
        for p in sorted(directory.glob("*.json")):
            try:
                obj = json.loads(
                    L.read(L.safe(root, p.relative_to(root))).decode("utf-8-sig"),
                    object_pairs_hook=unique,
                )
                validate(obj)
                if scope != "all" and obj["scope"] != scope:
                    continue
                require(p.stem == obj["id"], "ID расходится с именем файла")
                refs = []
                for a in obj["sources"]:
                    name = a["path"]
                    loc = positions(root, name, cache)[1].get(a["sha256"])
                    require(loc, "Источник изменён, удалён или повторяется")
                    refs.append(f"{name}:{loc}")
                check_duplicate(active, obj)
                active.append(dict(obj, refs=refs))
            except (
                ValueError,
                OSError,
                KeyError,
                TypeError,
                AttributeError,
                subprocess.SubprocessError,
            ) as err:
                warnings.append(
                    p.stem
                    + " · "
                    + (str(err) if type(err) is ValueError else "перепроверьте данные")
                )
    return active, warnings


def check_duplicate(rows, row):
    for old in rows:
        require(old["id"] != row["id"], "ID уже используется")
        require(
            old["sources"][0]["sha256"] != row["sources"][0]["sha256"],
            "Этот эпизод уже записан",
        )


def record(root, row):
    new = prepare(root, row)
    folder = L.safe(root, INBOX)
    folder.mkdir(parents=True, exist_ok=True)
    with L.lock(L.safe(root, INBOX / ".lock")):
        active, _ = inventory(root)
        path = L.safe(root, INBOX / (new["id"] + ".json"))
        if path.exists() and L.read(path) == L.encode(new):
            return "Повтор пропущен"
        require(
            not path.exists() and not L.safe(root, SEEDS / path.name).exists(),
            "ID занят, проверьте историю",
        )
        check_duplicate(active, new)
        require(prepare(root, row) == new, "Отчёт изменился во время записи")
        L.write_once_changed(path, L.encode(new))
    return "Сохранено локально"


def search(rows, query, scope="all"):
    tokens = G.tokens(query)
    require(tokens and len(query) <= 200, "Уточните запрос")

    def term(t):
        return t in tokens or (
            len(t) >= 5
            and not any(c.isdigit() for c in t)
            and any(
                w.startswith(t[:5]) and not any(c.isdigit() for c in w) for w in tokens
            )
        )

    hits = []
    for r in rows:
        if scope not in ("all", r["scope"]):
            continue
        sizes = [
            len(G.tokens(s)) for s in r["match"] if all(term(t) for t in G.tokens(s))
        ]
        if sizes:
            hits.append((max(sizes), r["id"], r))
    return [r for _, _, r in sorted(hits, key=lambda v: (-v[0], v[1]))]


def route(row, changes, control=False):
    if control:
        require(not changes, "Для контрольного повтора не меняйте фактор")
        return (
            "Контроль воспроизводимости. Не считать новым независимым подтверждением."
        )
    meaningful = []
    seen = set()
    unknown = []
    for change in changes:
        axis, _, value = change.partition("=")
        require(
            axis in FACTORS and axis not in seen, "Неизвестный или повторный фактор"
        )
        seen.add(axis)
        value = plain(value.strip())

        def normalized(s):
            return " ".join(s.casefold().replace("ё", "е").split()).removesuffix(".")

        require(
            normalized(value)
            not in ("новый", "изменено", "другое", "неизвестно", "нет данных", "??"),
            "Опишите конкретное отличие",
        )
        if axis not in row["factors"]:
            unknown.append(axis)
        elif normalized(value) != normalized(row["factors"][axis]):
            meaningful.append(axis)
    if unknown:
        return (
            "Нет исходного значения для "
            + ", ".join(unknown)
            + ". Сначала сверить условия по первоисточнику."
        )
    if not meaningful:
        return "Существенное изменение не указано. Сначала сверьте прежний результат и альтернативу."
    if len(meaningful) > 1:
        return "Изменено несколько условий. Разделите причины или оценивайте пакет целиком."
    return (
        "Заявлено отличие по "
        + meaningful[0]
        + ". Проверьте его на малой парной пробе. Применимость оценивает агент."
    )


def display(r):
    print(r["id"], "·", r["trial"], "·", KINDS[r["kind"]])
    print(
        "Попыток —", r["attempts"] if r["attempts"] is not None else "нет точного числа"
    )
    print("Наблюдение —", r["observed"])
    if r["cause"] is not None:
        print("Объяснение в отчёте —", r["cause"])
    print("Альтернатива —", r["alternative"])
    print("Прежние условия —", ", ".join(k + "=" + v for k, v in r["factors"].items()))
    print("Как проверить —", r["test"])
    print("Основания —", ", ".join(r["refs"]))


def hint(root, scope, query):
    rows, warnings = inventory(root, scope)
    hits = search(rows, query, scope)
    if hits:
        r = hits[0]
        print(
            "Прежний опыт ·", r["id"], "·", r["trial"], "·", r["observed"], r["refs"][0]
        )
        print("Подробнее — negative.py review", r["id"])
    if warnings:
        print("Вне выдачи до сверки —", len(warnings), "· negative.py list")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("record")
    q = sub.add_parser("find")
    q.add_argument("query", nargs="+")
    q.add_argument("--scope", choices=G.SCOPES, default="all")
    rev = sub.add_parser("review")
    rev.add_argument("id")
    rev.add_argument("--change", action="append", default=[])
    rev.add_argument("--control", action="store_true")
    a = cli.parse_args()
    root = L.ROOT
    if a.command == "record":
        raw = sys.stdin.buffer.read(16385)
        require(len(raw) <= 16384, "Длинная запись")
        print(
            record(root, json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique))
        )
        return 0
    rows, issues = inventory(root)
    for msg in issues:
        print("Проверить ·", msg, file=sys.stderr)
    if a.command == "list":
        for r in rows:
            print(r["id"], "·", r["scope"], "·", KINDS[r["kind"]], "·", r["trial"])
        print("Активны", len(rows), "· на сверку", len(issues))
    elif a.command == "find":
        hits = search(rows, " ".join(a.query), a.scope)
        if not hits:
            print("Точного сочетания нет. Это не доказывает отсутствие прежней пробы.")
        for r in hits[:3]:
            display(r)
    else:
        selected = next((r for r in rows if r["id"] == a.id), None)
        require(selected is not None, "Нет актуальной карточки с этим ID")
        display(selected)
        print(route(selected, a.change, a.control))
    return int(bool(issues))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        AttributeError,
        subprocess.SubprocessError,
    ) as err:
        sys.exit("Разбор остановлен. " + str(err))
