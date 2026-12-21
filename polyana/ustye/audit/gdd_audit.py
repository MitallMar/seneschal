"""Проверки аудита редакции 01. Только чтение отчёта, архива и Git.

Запуск из любой папки с Python 3.11+. Движок и модель игры не вызываются.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction as F
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
GDD_SHA256 = "2e90c1c56c2f150296e4f8cf99fb53e1d22c3b079bea0c1ea14b4a74cfbf5dde"
PARTS = "summary systems issues scope decisions structure tests matrix".split()
COUNTS = [4, 24, 12, 5]
ANCHOR = re.compile(r'<a id="([^"]+)"></a>')
LINK = re.compile(r"\]\(([^)]+)\)")
SOURCE = re.compile(
    r'^\| <a id="(g\d\d-\d\d)"></a>\*\*(\d\d\.\d\d)\*\* \| (Принято|Для пробы) \| \*\*(.+?)\*\*',
    re.M,
)
GIT_LINK = re.compile(r"https://github.com/MitallMar/seneschal/blob/([a-f0-9]{40})/([^#]+)(?:#(.+))?")


def require(ok, message: str) -> None:
    if not ok:
        raise ValueError(message)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def ids(prefix: str, amount: int) -> list[str]:
    return [f"{prefix}{i:02}" for i in range(1, amount + 1)]


def fields(line: str) -> list[str]:
    return [v.strip() for v in line.strip("|").split("|")]


def section(s: str, key: str) -> str:
    return s.split(f'<a id="{key}"></a>', 1)[1].split('<a id="', 1)[0]


def check_target(doc: str, suffix: str, desc: str) -> None:
    lines = re.fullmatch(r"L(\d+)(?:-L(\d+))?", suffix)
    if lines:
        a, b = int(lines[1]), int(lines[2] or lines[1])
        require(0 < a <= b <= len(doc.splitlines()), "Неверные строки " + desc)
        return
    anchors = set(ANCHOR.findall(doc))
    anchors.update(re.sub(r"[^\w -]", "", v.lower()).replace(" ", "-")
                   for v in re.findall(r"^#+ (.+)$", doc, re.M))
    require(unquote(suffix) in anchors, "Нет якоря " + desc)


def verify_links(s: str, git: bool) -> int:
    anchors = ANCHOR.findall(s)
    require(len(anchors) == len(set(anchors)), "Повтор якоря в отчёте")
    require([a for a in anchors if a in PARTS] == PARTS, "Нарушен порядок частей")
    require(len(re.findall(r"^## ", s, re.M)) == len(PARTS), "Не восемь частей")
    docs = {}
    refs = LINK.findall(s)
    for href in sorted(set(refs)):
        if href.startswith("#"):
            require(href[1:] in anchors, "Нет перехода " + href)
            continue
        path, _, suffix = href.partition("#")
        if href.startswith("https://"):
            ref = GIT_LINK.fullmatch(href)
            if "github.com/MitallMar/" in href:
                require(ref, "Незакреплённая версия " + href)
            if not (git and ref):
                continue
            if path not in docs:
                data = subprocess.run(
                    ["git", "show", f"{ref[1]}:{unquote(ref[2])}"],
                    cwd=ROOT, capture_output=True, check=True,
                )
                docs[path] = data.stdout.decode("utf-8-sig")
        else:
            local = (ROOT / path).resolve()
            require(local.is_relative_to(ROOT) and local.is_file(), "Нет файла " + path)
            if path not in docs:
                docs[path] = read(local)
        if suffix:
            check_target(docs[path], suffix, href)
    return len(refs)


def matrix(s: str, gdd: str) -> None:
    expected = SOURCE.findall(gdd)
    require(len(expected) == 119 and len({r[1] for r in expected}) == 119, "Исходных пунктов не 119")
    require(Counter(r[2] for r in expected) == {"Принято": 95, "Для пробы": 24}, "Статусы GDD")
    require(hashlib.sha256(gdd.encode()).hexdigest() == GDD_SHA256, "Для проверки нужна исходная редакция 01")
    anchors = ANCHOR.findall(s)
    for prefix, total in (("aud-", 45), ("d", 15), ("t", 18), ("m", 12), ("ch", 28)):
        found = [i for i in anchors if re.fullmatch(prefix + r"\d\d", i)]
        require(found == ids(prefix, total), "Нарушена нумерация " + prefix)
    audit_by_rule = defaultdict(set)
    blocks = defaultdict(set)
    for i, key in enumerate(ids("aud-", 45)):
        block = section(s, key)
        if i < 40:
            title = re.match(r"\s*### (AUD-\d\d) · (.+)", block)
            require(title and title[1].lower() == key, "Заголовок " + key)
            require(all(t in block for t in (
                "**А.**", "**Б.**", "**Рекомендация.**", "**Проверка.**",
                "**Автору**", "Уверенность", "[Разбор]", "](#d", "](#t",
            )), "Неполная карточка " + key)
            priority = re.search(r"\*\*P([012])\*\* · \*\*(.+?)\*\*", block)
            require(priority and priority[2].strip(), "Нет темы или P " + key)
            expected_p = 0 if i < 4 else (2 if i + 1 in (10, 13, 19, 25, 27, 30, 31, 34, 36, 38, 39, 40) else 1)
            require(int(priority[1]) == expected_p, "Изменился приоритет " + key)
            for x in re.findall(r"\]\(#([td]\d\d)\)", block):
                blocks[x].add(key)
        else:
            block = block.split("\n", 1)[0]
            require(key.upper() in block, "Подпись " + key)
        related = set(re.findall(r"\]\(GDD.md#(g\d\d-\d\d)\)", block))
        require(related, "Нет связи с GDD " + key)
        for ref in related:
            audit_by_rule[ref].add(key)
    for key in ids("d", 15) + ids("t", 18):
        block = section(s, key)
        links = set(re.findall(r"\]\(#(aud-\d\d)\)", block))
        require(links == blocks[key] and bool(links), "Нет взаимной ссылки " + key)
        labels = ("**Сравнение.**", "**Критерий.**") if key[0] == "t" else (
            "**Выбор.**", "**Предлагаю**", "**Зависимости.**")
        require(all(v in block for v in labels), "Неполное описание " + key)
    destinations = {}
    for key in ids("ch", 28):
        first_line = section(s, key).split("\n", 1)[0]
        code = first_line.split("**")[1].split(" · ")[0]
        for ref in re.findall(r"\]\(GDD.md#(g\d\d-\d\d)\)", first_line):
            require(ref not in destinations, "Две основные главы " + ref)
            destinations[ref] = f"[{code}](#{key})"
    require(set(destinations) == {e[0] for e in expected}, "Неполное распределение глав")
    table = s.split('<a id="matrix"></a>', 1)[1]
    lines = [fields(line) for line in table.splitlines() if line.startswith("| [")]
    require(len(lines) == 119, "Неверное число строк матрицы")
    results = set()
    for (ref, num, status, title), row in zip(expected, lines, strict=True):
        require(len(row) == 6 and row[0] == f"[{num}](GDD.md#{ref}) {title}", "Номер или название " + num)
        require(row[1] == status, "Неверный статус " + num)
        require(len(row[2]) >= 36 and row[2] not in results, "Пропуск или дубль оценки " + num)
        results.add(row[2])
        links = re.findall(r"\[(AUD-\d\d)\]\(#(aud-\d\d)\)", row[3])
        require(all(a.lower() == b for a, b in links) and
                {b for _, b in links} == audit_by_rule[ref] and links, "Связь с AUD " + num)
        require(row[4] == destinations[ref], "Назначение главы " + num)
        require("](#t" in row[5] or row[5] == "Справка", "Нет следующего действия " + num)
        if status == "Для пробы":
            require("](#t" in row[5], "Проба без проверки " + num)
    trials = "\n".join(fields(line)[1] for line in section(s, "status").split("**У принятых", 1)[0].splitlines()
                       if line.startswith("| ") and "](GDD.md#g" in line)
    trial_numbers = [e[0] for e in expected if e[2] == "Для пробы"]
    require(sorted(re.findall(r"GDD.md#(g\d\d-\d\d)", trials)) == trial_numbers,
            "Классификация 24 проб отличается от GDD")
    require(len([l for l in section(s, "journeys").splitlines() if re.match(r"^\| \d+\. ", l)]) == 12,
            "Не все мысленные прохождения")
    require(len([l for l in section(s, "conflicts").splitlines() if re.match(r"^\| \d+ \|", l)]) == 14,
            "Не все исторические расхождения")
    require(not re.search(r"(?i)codex://|chatgpt\.com/(?:c|share)/|[A-Z]:[\\/]Users[\\/]", s),
            "Личный адрес в отчёте")
    columns = None
    for line in s.splitlines():
        if line.startswith("|"):
            require(line.endswith("|"), "Обрыв строки таблицы")
            if columns is None:
                columns = len(fields(line))
            else:
                require(len(fields(line)) == columns, "Число ячеек в " + line[:60])
        else:
            columns = None


def arithmetic() -> None:
    """Независимая сверка примеров. Дробные медяки не округляются до выдачи."""
    for hours, trips, battles, minutes, spare in [
        (40, 50, 2, 3, 1860), (30, 55, 3, 4, 960), (20, 60, 3, 4, 360),
        (20, 60, 4, 5, -120), (20, 36, 2, 4, 72 + 36 * 20), (32, 55, 3, 4, 133 + 55 * 17),
    ]:
        require(hours * 54 - trips * battles * minutes == spare, "Бюджет времени")
    for counts, rests, total in [((35, 15, 5), (4, 10, 18), 1480),
                                 ((15, 30, 10), (5, 12, 24), 2325),
                                 ((5, 25, 25), (10, 14, 40), 3700)]:
        days = sum(n * (d + r) for n, d, r in zip(counts, (10, 30, 60), rests, strict=True))
        require(sum(counts) == 55 and days == total, "Календарь")
    intervals = [(15, 25), (25, 40), (40, 55), (55, 70), (70, 90), (90, 120), (90, 120)]
    limits = [(60, 100), (185, 300), (385, 575), (660, 925),
              (1010, 1375), (1460, 1975), (1910, 2575)]
    for level, bounds in zip(range(5, 36, 5), limits, strict=True):
        result = tuple(sum(intervals[(i - 1) // 5][end] for i in range(2, level + 1)) for end in (0, 1))
        require(result == bounds, f"Стоимость уровня {level}")
    require(tuple(a - b for a, b in zip(limits[5], limits[0])) == (1400, 1875), "Старт с пятого")

    def cargo(n, days, water_days=1, litres=3, reserve=1):
        water = n * (water_days + reserve) * litres
        return (n * (32 - 14) - 23 - water - (n * 9 + 5) * F(days + reserve, 10),
                n * 25 - 37 - water - (n * 14 + 6) * F(days + reserve, 10))

    for n, d, kg10, l10 in [(3, 3, -222, -328), (4, 5, -201, -292),
                             (5, 6, -180, -256), (6, 7, -159, -220)]:
        require(min(cargo(n, d)) >= 0 > min(cargo(n, d + 1)), "Радиус снабжения")
        require(cargo(n, 10) == (F(kg10, 10), F(l10, 10)), "Масса или объём")
    require(cargo(6, 30) == (F(-1339, 10), -202) and
            cargo(6, 60) == (F(-3109, 10), -472), "Дальняя экспедиция")
    require(min(cargo(6, 3, reserve=2)) >= 0 > min(cargo(6, 4, reserve=2)), "Резерв двое суток")
    require(min(cargo(6, 2, 2)) >= 0 > min(cargo(6, 3, 3)), "Нет источника")
    require(cargo(6, 2, litres=4) == (F(193, 10), 38), "Контроль четырёх литров")
    require(cargo(6, 2) == (F(313, 10), 50) and cargo(6, 4) == (F(195, 10), 32), "Контроль трёх литров")

    for sales, net, cash, simple in [(6000, 2640, 792, "231"), (4800, 1800, 540, "157.5"),
                                      (3600, 960, 288, "84"), (2400, 120, 36, "10.5"),
                                      (1800, -300, -300, "0"), (0, -1560, -1560, "0")]:
        gross = sales * F(7, 10) - 1560
        share = max(0, gross) * F(7, 80)
        require(gross == net and share == F(simple) and net == cash + 8 * share, "Делёж")
    require(3 * 540 - 2 * 1560 == -300 * 5 and 3 * 1800 - 2 * 1560 == 456 * 5,
            "Доля успехов 60%")
    require([round(100 * F(loss, gain + loss), 1) for gain, loss in
             ((1800, 1560), (540, 1560), (540, 1200))] == [F("46.4"), F("74.3"), 69], "Самоокупаемость")
    require([F(2 * 1260, w) for w in (7, 8, 9)] == [360, 315, 280], "Доля капитана")
    require([F(p * 7 * 360, 80 * d) for p, d in
             ((1250, 42), (1700, 42), (1700, 60), (2000, 60), (2000, 84))]
            == [F("937.5"), 1275, F("892.5"), 1050, 750], "Выплаты за год")
    thresholds = [(15, 1, 476), (15, 2, 952), (15, 3, 1429), (42, 4, 5333),
                  (42, 6, 8000), (84, 8, 21333), (84, 15, 40000), (84, 20, 53333)]
    for days, k, goal in thresholds:
        require(round(F(k * days * 80000, 360 * 7)) == goal, "Сравнение с подёнщиком")
    require(45 * 540 - 10 * 1560 == 8700 and 60 * 240 == 14400, "Оружие")
    require(1 - F(7, 10) * F(6, 10) == F("0.58"), "Две защиты")
    require([round(100 * (scale ** (1 / years) - 1), 1) for years in (6.46, 15, 25)
             for scale in (6, 10)] == [32.0, 42.8, 12.7, 16.6, 7.4, 9.6], "Рост поселения")
    require([36 * 60 - (30 * 60 + route + 180) for route in [165, 225]] == [15, -45], "Пост Дары")


def numbers(cell: str) -> list[F]:
    plain = cell.replace("−", "-").replace(",", ".").replace("\u00a0", " ").replace("**", "")
    return [F(n.replace(" ", "")) for n in re.findall(r"-?\d+(?: \d{3})*(?:\.\d+)?", plain)]


def table(s: str, prefix: str) -> list[list[str]]:
    where = s.index("| " + prefix)
    rows = s[where:].split("\n\n", 1)[0].splitlines()
    require(len(rows) > 2 and rows[1].startswith("|---"), "Нет таблицы " + prefix)
    return [fields(line) for line in rows[2:]]


def tables(s: str) -> None:
    """Читаем числа из самого Markdown. Общая контрольная смета проверяется отдельно."""
    for row in table(s, "Проверка границ"):
        h, n, b, m, cycle, town, underground, extra, hours = sum((numbers(c) for c in row[1:]), [])
        require([round(h * q / n, 2) for q in (60, 6, 54)] == [cycle, town, underground]
                and round(h * 54 / n - b * m, 2) == extra and n * b * m == hours * 60,
                "Таблица времени " + row[0])
    for row in table(s, "Сценарий | Короткие"):
        counts = numbers(row[1])
        days = numbers(row[2])
        total, years, deficit = sum((numbers(c) for c in row[3:]), [])
        require(len(counts) == 3 and sum(counts) == 55 and len(days) == 6 and
                sum(n * (d + r) for n, d, r in zip(counts, days[::2], days[1::2])) == total and
                round(total / 360, 2) == years and round((5400 - total) / 55, 2) == deficit,
                "Таблица календаря " + row[0])
    lower = upper = 0
    for row in table(s, "Уровень | Интервал"):
        level, = numbers(row[0])
        low, high = numbers(row[1])
        lower += low * (4 if level == 5 else 5)
        upper += high * (4 if level == 5 else 5)
        h1, m1, h2, m2 = numbers(row[3])
        require([lower, upper] == numbers(row[2]) == [h1 * 60 + m1, h2 * 60 + m2],
                "Таблица уровней " + row[0])
    for row in table(s, "Состав | После снаряжения"):
        n, weight, volume, days, kg, litres, free = sum((numbers(c) for c in row), [])
        per_kg = F(9, 10) * n + F(1, 2)
        per_l = F(14, 10) * n + F(6, 10)
        require(weight == n * 18 - 23 and volume == n * 25 - 37 and
                min((weight - 6 * n) // per_kg, (volume - 6 * n) // per_l) - 1 == days and
                kg == weight - 6 * n - 11 * per_kg and litres == volume - 6 * n - 11 * per_l and
                free == n - 3, "Таблица снабжения " + row[0])
    for row in table(s, "Шестёрка, R = 1"):
        d, litres, lack_kg, lack_l, visits = sum((numbers(c) for c in row), [])
        require(litres == d * 18 and lack_kg == (d + 1) * F("5.9") - 49 and
                lack_l == (d + 1) * 9 - 77 and visits == (d - 1) // 7, "Длинная дорога " + row[0])
    for row in table(s, "Продажи | Чистый результат"):
        sales, net, team, captain, one = sum((numbers(c) for c in row), [])
        require(net == sales * F("0.7") - 1560 and team == net - 8 * one and
                one == max(0, net) * F(7, 80) and captain == 2 * one, "Таблица кассы " + row[0])
    for row in table(s, "Кто капитан |"):
        shares, cap, one, target = sum((numbers(c) for c in row[1:]), [])
        require(one * shares == 1260 and cap == 2 * one and
                round(360 * shares / F("1.4"), 2) == target, "Цена капитана " + row[0])
    for row in table(s, "Условие | Цикл"):
        net, days, one, cap = sum((numbers(c) for c in row[:-1]), [])
        require(one == net * 360 * F(7, 80) / days and cap == 2 * one, "Годовой доход " + row[0])
    for row in table(s, "Проба из [12.07]"):
        factors = numbers(row[0])
        days, = numbers(row[1])
        require(numbers(row[2]) == [round(1000 * days * k / 360 / F(7, 80)) for k in factors],
                "Сравнение с подённой работой " + row[0])


def data(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def compare(before, after):
    require(set(before) == set(after), "Несопоставимые пары")
    diffs = [after[i] - before[i] for i in sorted(before)]
    return [sum(v < 0 for v in diffs), diffs.count(0), sum(v > 0 for v in diffs)]


def archive(root: Path, s: str) -> None:
    lab = root / "_work/Ustye"
    x = data(lab / "Layer02/verified/roads.csv")
    keys = [(int(r["seed"]), int(r["depth"]), int(r["month_or_trip_offset"]), r["goal"]) for r in x]
    worlds = range(81001, 81061)
    stairs = ("first", "second", "third")
    expected = set(itertools.product(worlds, range(1, 10), (1, 6, 12), (*stairs, "camp", "cache")))
    expected |= set(itertools.product(worlds, [10], (1, 6, 12), stairs))
    require(len(keys) == 8640 and set(keys) == expected, "Состав дорог")
    roads = dict(zip(keys, x, strict=True))
    for k in ("through", "within60", "exact_edges"):
        require({r[k] for r in x} == {"0", "1"}, "Неизвестный ответ " + k)
    months = [(99.84, 288, 291, 295), (99.37, 265, 279, 287), (97.78, 222, 240, 264),
              (95.21, 181, 200, 228), (89.84, 100, 140, 201), (79.14, 51, 83, 146), (57.25, 2, 22, 81)]
    monthly_text = table(s, "Ярус | Старые шаги открыты")
    for depth, target in enumerate(months, 3):
        part = [r for (w, d, when, goal), r in roads.items() if d == depth and when == 1]
        got = (round(statistics.mean(float(r["steps_pct"]) for r in part), 2),
               *(sum(int(r[k]) for r in part) for k in ("exact_edges", "through", "within60")))
        require(got == target, f"Месячный срез {depth}: {got}")
        source = monthly_text[depth-3]
        require(float(numbers(source[1])[0]) == got[0] and
                [numbers(cell) for cell in source[2:]] == [[v, 300] for v in got[1:]],
                f"Числа в таблице дорог на ярусе {depth}")

    def linked(last, when, key, goals):
        return sum(all(any(roads[w, d, when, g][key] == "1" for g in goals)
                       for d in range(3, last + 1)) for w in worlds)

    joint = [(51, 55, 33, 30, 59), (40, 46, 19, 15, 55), (27, 41, 13, 10, 45),
             (13, 29, 3, 2, 26), (4, 21, 0, 0, 6)]
    combined_text = table(s, "Набор участков")
    for last, target in enumerate(joint, 5):
        got = (*(linked(last, t, k, ("first",)) for t, k in
                 ((1, "through"), (1, "within60"), (6, "through"), (12, "through"))),
               linked(last, 1, "through", stairs))
        require(got == target, f"Набор дорог до {last}: {got}")
        require([numbers(c) for c in combined_text[last-5][1:]] == [[v, 60] for v in got],
                f"Числа в таблице совместной сохранности до {last}")
    print("Ярусы 02 · 8 640 строк, 60 миров, III–VIII", joint[3])

    base = lab / "WickTactics01/qa/stage_01"
    rows = json.loads(read(base / "series.json"))
    require(int(read(base / "series.log.code")) == 0 and not read(base / "series.log.err").strip(),
            "Состояние журнала WickTactics01")
    require("WICK_SERIES wins=75 checks=274184 failures=0" in read(base / "series.log"), "Завершение серии")
    require(len(rows) == 80 and all(len(r) == 10 for r in rows), "Число записей боя")
    # Порядок полей и кодировка условий взяты из scene/tests/series.gd, строки 18–40.
    battles = {(r[0], r[1]): r for r in rows}
    require(set(battles) == set(itertools.product(range(8), range(10))), "Ключи боёв")
    require({r[2] for r in rows} == {"won", "lost"}, "Неучтённый исход боя")
    sums = [(10, 35, 0, 1216), (10, 42, 5, 3238), (10, 36, 7, 1189), (5, 64, 49, 3629),
            (10, 35, 0, 1216), (10, 40, 3, 3021), (10, 35, 3, 1133), (10, 53, 26, 2855)]
    combat_text = table(s, "Состояние | Побед без даров")
    for i, expected_sum in enumerate(sums):
        part = [battles[i, j] for j in range(10)]
        outcomes = (sum(r[2] == "won" for r in part), *(sum(r[k] for r in part) for k in (3, 5, 6)))
        require(outcomes == expected_sum, f"Бои {i}: {outcomes}")
        visible = [numbers(c)[i // 4] for c in combat_text[i % 4][1:]]
        require(visible == [outcomes[0], *(F(v, 10) for v in outcomes[1:])], f"Таблица боёв {i}")
    require(all(battles[7, j][5] > 0 for j in range(10)), "Засада без падений")
    for field, counts in ((5, [13, 25, 2]), (6, [17, 20, 3])):
        old, new = [{(a, b): battles[a + shift, b][field] for a in range(4) for b in range(10)}
                    for shift in (0, 4)]
        require(compare(old, new) == counts, f"Бой, поле {field}")
    print("WickTactics01 · 40 пар, падений меньше / равно / больше 13 / 25 / 2")

    trades = data(root / "Dolya/qa/Economy06/result/bench.csv")
    require(len(trades) == len({(r["tag"], r["seed"]) for r in trades}) == 320, "Экономика 06")
    base_teams, unchanged = [{r["seed"]: int(r["t240"]) for r in trades if r["tag"] == tag}
                             for tag in ("main", "fixedSites")]
    require(len(base_teams) == 8 and sum(base_teams.values()) == 0 and
            sum(unchanged.values()) == 21 and compare(base_teams, unchanged) == [0, 3, 5], "Парные города")
    require(sum(int(r["t240"]) > 0 for r in trades) == 5, "Выжившие к месяцу 240")
    merchants = [Decimal(r["merchantProfit"]) for r in trades if r["tag"] == "main"]
    require((round(min(merchants)), round(max(merchants))) == (-6754, -2461), "Прибыль купца")
    require(sum(int(r["t12"]) for r in trades if r["tag"] == "main") == 9, "Первый год")
    print("Экономика 06 · 320 строк, 8 пар, разница 21/8 к месяцу 240")

    vigil = lab / "u19-combat/out/stage2/field-final/all.jsonl"
    raw = [json.loads(v) for v in read(vigil).splitlines()]
    pair_rows = [r for r in raw if r["mode"] == "live" and r["site"] == 2 and r["plan"] in (1, 2)]
    a, b = [{r["seed"]: r["delivered"] for r in pair_rows if r["plan"] == p} for p in (1, 2)]
    require(len(pair_rows) == 48 and len(a) == 24 and compare(a, b) == [12, 1, 11], "Кладка")
    diff = sum(b.values()) - sum(a.values())
    require(a[3530] == 0 and b[3530] == 42000 and 0 < diff < 42000, "Кладка, смена знака")
    require((round(diff / 24000, 3), statistics.median(b[i] - a[i] for i in a),
             round((diff - 42000) / 23000, 3)) == (0.914, -1181.5, -0.873), "Кладка, статистика")
    people = json.loads(read(lab / "u19-world/out/stage2/paired.json"))["pairs"]
    sample = [r for r in people if r["growth"] == 0 and r["thaw"] == 0 and r["model"] in ("archive", "learn")]
    a, b = [{r["seed"]: r["empty"] for r in sample if r["model"] == k} for k in ("archive", "learn")]
    require(len(sample) == 16 and len(a) == 8 and compare(a, b) == [8, 0, 0] and
            sum(a.values()) == 22120 and sum(b.values()) == 5465, "Пустые возвраты")
    print("Кладка · 24 пары, знак меняется без 3530. Конкуренты · 8 пар")


class Reader(HTMLParser):
    """Проверка статического документа, не заменяет проверку взаимодействия в браузере."""
    def __init__(self) -> None:
        super().__init__()
        self.names = []
        self.links = []
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.names.append(values["id"])
        if tag == "a" and "href" in values:
            self.links.append(values["href"])
        if tag == "meta" and "name" in values:
            self.meta[values["name"]] = values.get("content")


def validate_html(s: str, markup: str) -> None:
    html = Reader()
    html.feed(markup)
    html.close()
    require(html.meta.get("audit-sha256") == hashlib.sha256(s.encode()).hexdigest(),
            "Устаревший просмотр, соберите отчёт заново")
    require(html.meta.get("gdd-sha256") == GDD_SHA256, "Редакция первоисточника в HTML")
    names = set(html.names)
    require(len(names) == len(html.names), "Повтор id в HTML")
    missing = (set(ANCHOR.findall(s)) | {"q", "priority", "topic", "reset", "reader", "source"}) - names
    require(not missing, f"Пропущенные элементы HTML {sorted(missing)}")
    for href in html.links:
        if href.startswith("#"):
            require(href[1:] in names, "Неизвестный локальный адрес " + href)
        else:
            require(href.startswith("https://"), "Неизвестный внешний адрес " + href)
    for num in SOURCE.findall(read(ROOT / "GDD.md")):
        require("src-" + num[0] in names, "Нет встроенного пункта " + num[1])
    require(set(re.findall(r"\]\((https://[^)]+)\)", s)) <= set(html.links), "Потерян внешний источник")
    print(f"HTML · {len(names)} уникальных id, {len(html.links)} ссылок, 119 первоисточников")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, help="родитель каталогов _work и Dolya")
    parser.add_argument("--git", action="store_true", help="проверить ссылки на доступные локально коммиты")
    parser.add_argument("--html", type=Path, help="сверить автономный просмотр с Markdown")
    parser.add_argument("--negative", action="store_true", help="контрольные подмены в памяти")
    args = parser.parse_args()
    gdd = read(ROOT / "GDD.md")
    audit = read(ROOT / "GDD-AUDIT.md")
    matrix(audit, gdd)
    count = verify_links(audit, args.git)
    print(f"8 частей · 119 пунктов (95 + 24) · P0–P3 {COUNTS} · 15 обсуждений · 18 проверок · {count} ссылок")
    arithmetic()
    tables(audit)
    print("Арифметика и таблицы · время, рост, груз, делёж, рынок, защита, срок")
    if args.archives:
        archive(args.archives, audit)
    if args.html:
        validate_html(audit, read(args.html))
    if args.negative:
        changes = [
            ("Первый караул | Для пробы |", "Первый караул | Принято |", "Неверный статус 02.05"),
            ('id="aud-44"', 'id="aud-43"', "Нарушена нумерация aud-"),
            ("[И09](#t09)", "[И09](#t99)", "Нет перехода #t99"),
            ("[11.2](#ch25)", "[11.2](#ch24)", "Назначение главы"),
            ("**Проверка.** Считать все минуты", "Считать все минуты", "Неполная карточка aud-01"),
            ("| +540 | 315 | 157,50 |", "| +541 | 315 | 157,50 |", "Таблица кассы"),
        ]
        for old, new, why in changes:
            altered = audit.replace(old, new, 1)
            require(altered != audit, "Нет мишени подмены " + old)
            try:
                if why.startswith("Нет перехода"):
                    verify_links(altered, False)
                elif why.startswith("Таблица"):
                    tables(altered)
                else:
                    matrix(altered, gdd)
            except ValueError as exc:
                require(why in str(exc), f"Ожидалось {why}, получено {exc}")
            else:
                raise ValueError("Подмена не обнаружена " + old)
        print(f"Отрицательные проверки в памяти · {len(changes)} из {len(changes)} отклонены по нужной причине")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        print(f"Ошибка проверки · {exc}", file=sys.stderr)
        sys.exit(1)
