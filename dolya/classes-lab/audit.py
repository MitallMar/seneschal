"""Воспроизводит RESULTS.md. Стандартная библиотека, без сети и случайных чисел."""
from collections import Counter
from dataclasses import replace
from itertools import combinations_with_replacement
from pathlib import Path
from statistics import median
import argparse

from model import BASE, MAGIC, MUNDANE, TRIALS, Conditions, manual, measure, parties, route, two, variants

LIMITS = (155, 200, 65, 175, 260, 725)
SYSTEMS = dict(fixed="Готовые классы", guild="Класс и наставник", free="Свободная практика")
EXAMPLES = {
    "Первые поручения": ("G", "R", "V"),
    "После службы": ("GD", "RP", "VV"),
    "Ветераны": ("GGD", "RRP", "VVT"),
    "Универсалы": ("GHD", "GRH", "RPT"),
    "Дублёры на смену": ("GRH", "PHD", "RPT"),
    "Дублёр на вынос": ("GGH", "PPD", "RRH"),
    "Без мага": ("GGH", "GGP", "GRR"),
    "Без щита и выучки добычи": ("PHH", "RPP", "RRT"),
    "Ради образца": ("GDD", "RRP", "VVT"),
    "Только щиты и помощь": ("GGH", "GGH", "GGH"),
}


def frontier(vectors):
    """Пересечение масок «не медленнее» по каждому испытанию на уникальных строках."""
    rows = sorted(set(vectors))
    masks = []
    for col in zip(*rows):
        index = {}
        for i, t in enumerate(col):
            index[t] = index.get(t, 0) | 1 << i
        mask = 0
        for t in sorted(index):
            mask |= index[t]
            index[t] = mask
        masks.append(index)
    for row in rows:
        mask = -1
        for t, index in zip(row, masks):
            mask &= index[t]
        if mask.bit_count() == 1:
            yield row


def generalists(team):
    return sum(len(set(x)) == 3 for x in team)


def pass_all(row, percent=100):
    return all(a*100 <= b*percent for a, b in zip(row, LIMITS))


def common(teams):
    return "".join(x for x in MUNDANE + MAGIC if all(any(x in s for s in t) for t in teams)) if teams else None


def summarise(teams, c, percent=100):
    winners = [t for t in teams if pass_all(measure(t, c), percent)]
    return len(winners), sum(generalists(t) == 3 for t in winners), common(winners)


def csv(sequence):
    return " / ".join(map(str, sequence))


def late():
    # Верхняя оценка. Все добрали доступную выучку, специальное оснащение одно.
    all_skills = MUNDANE + MAGIC
    rows = [measure((MUNDANE + a, MUNDANE + b, all_skills + d))
            for a,b in combinations_with_replacement(MUNDANE,2) for d in all_skills]
    full = measure((MUNDANE*2, MUNDANE*2, all_skills*2))
    return rows, full


def report():
    lines = ["# 04 · Результаты перебора", "",
             "Воспроизводится командой `python -B -X utf8 audit.py --check`. "
             "Определения в [отчёте](REPORT.md). Все сроки пробные, время в игровых секундах.", ""]
    def table(headers, rows):
        for row in (headers, ["---"]*len(headers), *rows):
            assert len(row) == len(headers)
            lines.append("| " + " | ".join(map(str, row)) + " |")
        lines.append("")
    lines += ["## Три способа развития", "",
              "Две позиции без магической школы и одна с доступом. Ученик вправе обойтись без чар. "
              "Порядок двух обычных позиций не учитывается. Векторы считают разные результаты по времени.", ""]
    overview, medians, by_test = [], [], []
    for system, title in SYSTEMS.items():
        data = {t: measure(t) for t in parties(system)}
        wins = [t for t, z in data.items() if pass_all(z)]
        overview.append((title, *(len(variants(system, flag)) for flag in (False, True)), len(data),
                         len(set(data.values())), len(wins), common(wins) or "нет"))
        medians.append((title, *(f"{median(col):g}" for col in zip(*data.values()))))
        by_test.append((title, *(sum(x <= m for x in col) for m,col in zip(LIMITS,zip(*data.values())))))
        if system == "guild":
            guild = data
    table(("Схема", "Профили", "Со школой", "Тройки", "Векторы", "Все сроки", "Общие навыки успевших"), overview)
    lines += ["Медианы по всем тройкам", ""]
    table(("Схема", *TRIALS), medians)
    lines += ["Успели по каждой отдельной пробе", ""]
    table(("Схема", *TRIALS), [("Срок, с", *LIMITS), *by_test])
    early = Conditions(drill=False, exit=False, pack=False)
    tests = [
        ("Ранние правила", early, 100),
        ("Только укладка", replace(early, pack=True), 100),
        ("Только отход к укрытию", replace(early, exit=True), 100),
        ("Обе поправки, без тренировки", Conditions(drill=False), 100),
        ("Обе и тренировка", BASE, 100),
        ("Ошибка совмещения двух поручений", Conditions(solo=True), 100),
        ("Велис ослаблен", Conditions(weak=True), 100),
        ("Резерв закрыт", Conditions(spend=0), 100),
        ("Карта устарела", Conditions(known=False), 100),
        ("Сигнал недоступен", Conditions(signal=False), 100),
        ("Нет голоса, разучен шнур", Conditions(signal=False,line=True), 100),
        ("Сроки −10%", BASE, 90),
        ("Сроки +10%", BASE, 110)]
    lines += ["## Поправки и границы", "",
              "Те же тройки. Общие буквы проверены по всем шести срокам сразу. Пустая выборка отмечена прочерком.", ""]
    sensitivity = []
    for title, c, pct in tests:
        count, gen, must = summarise(guild, c, pct)
        sensitivity.append((title, count, gen, "—" if must is None else must or "нет"))
    table(("Условия", "Успели", "Из них три универсала", "Нужны у кого-либо"), sensitivity)
    types = Counter(map(generalists, guild))
    wins = [t for t,z in guild.items() if pass_all(z)]
    passed = Counter(map(generalists, wins))
    nd = set(frontier(guild.values()))
    efficient = [t for t,z in guild.items() if z in nd]
    useful = Counter(map(generalists, efficient))
    table(("Универсалов", "Всего", "Успели", "На границе Парето"),
          [(k, types[k], passed[k], useful[k]) for k in range(4)])
    ideal = tuple(map(min, zip(*guild.values())))
    lines += [f"Лучшие отдельные времена {csv(ideal)} с. "
              f"Троек сразу со всеми минимумами — {sum(z==ideal for z in guild.values())}. "
              f"На границе Парето {len(nd)} разных векторов, {len(efficient)} троек.", ""]
    lines += ["## Сколько раз нужна ручная расстановка", "",
              "Отдельный критерий сверх времени. Из 15 парных поручений после потери одного. "
              "Медиана и число троек на границе Парето по шести временам и этому критерию. "
              "Запрет чар касается только распоряжений, времена прежние.", ""]
    robustness = []
    for spells in (False, True):
        data = {t: z+(manual(t,spells),) for t,z in guild.items()}
        edge = set(frontier(data.values()))
        for k in range(4):
            group = [r for t,r in data.items() if generalists(t)==k]
            robustness.append(("да" if spells else "нет", k, min(r[-1] for r in group),
                               f"{median(r[-1] for r in group):g}", sum(r in edge for r in group)))
    table(("Чары разрешены", "Универсалов", "Минимум", "Медиана", "На границе"), robustness)
    table(("Пример", "Без чар в приказах", "С чарами"),
          [(n, manual(t,False), manual(t)) for n,t in list(EXAMPLES.items())[2:6]])
    lines += ["## Что дают ветви", "",
              "Исключаем только последнюю ступень у одного участника на границе Парето. "
              "Считаем случаи, где хотя бы один срок исполнения вырос. Отдельно проверяем, "
              "что удаление навыка не ускорило действие. Номера проб идут от 1 до 6.", ""]
    contributions = []
    for k in MUNDANE + MAGIC:
        for j in (1, 2):
            present = changed = 0
            impacts = set()
            for team in efficient:
                for i, s in enumerate(team):
                    if s.count(k) != j:
                        continue
                    present += 1
                    reduced = team[:i] + (s.replace(k, "", 1),) + team[i+1:]
                    before, after = guild[team], measure(reduced)
                    assert all(b <= a for b,a in zip(before, after))
                    changed += after != before
                    impacts.update(q for q,(b,a) in enumerate(zip(before, after),1) if b<a)
            contributions.append((k*j, present, changed, csv(sorted(impacts))))
    table(("Ступень", "Вхождений", "Изменили исход", "Где"), contributions)
    # Отсутствие общей буквы ещё не доказывает отсутствие обязательного класса.
    # Для каждого запрета заново ищем допустимую историю всех троих.
    lines += ["## Исключаем целый класс", "",
              "Считаем тройки с хотя бы одной допустимой историей без указанного начального класса. "
              "Дополнительная выучка у другого наставника разрешена. Последние две строки убирают и навыки.", ""]
    removed = []
    for skip in ("G","R","P","H","VT","!VT","!GD"):
        allowed = [{s for s, paths in variants("guild", f).items()
                    if (not set(skip[1:]) & set(s) if skip.startswith("!") else
                        any(p[0] not in skip for p in paths))} for f in (False, True)]
        ok = [t for t in guild if all(s in allowed[i==2] for i,s in enumerate(t))]
        passed = [t for t in ok if pass_all(guild[t])]
        removed.append((skip, len(ok), len(passed), csv(passed[0]) if passed else "—"))
    table(("Без", "Осталось", "Успели", "Пример"), removed)
    lines += ["## Контрольные составы", "",
              "Отдельные пробы. В пятой и шестой колонках времени взят худший из трёх случаев. "
              "Для новичков и после службы нет парной тренировки. Последующие строки используют её.", ""]
    table(("Состав", "Профили", *TRIALS),
          [(name, csv(t), *measure(t, Conditions(drill=i>=2))) for i,(name,t) in enumerate(EXAMPLES.items())])
    lines += ["Кого не хватает. В первых четырёх пробах работают двое на следующем выходе. "
              "В пятой они выносят выбывшего сейчас.", ""]
    rows = []
    for title in ("Ветераны", "Универсалы"):
        t = EXAMPLES[title]
        for i, s in enumerate(t):
            r = two(*(t[:i]+t[i+1:]), BASE)
            rows.append((title, s, *r, sum(r[:4])))
    table(("Состав", "Выбыл", *TRIALS[:5], "Сумма 1–4"), rows)
    lines += ["## Один запас на цепочку", "",
              "Ветераны. Сравнение четырёх работ подряд, без расхода на обратный путь внутри разрешённого лимита.", ""]
    linked = []
    for amount in range(8):
        elapsed, spend, log = route(EXAMPLES["Ветераны"], amount)
        linked.append((amount, spend, elapsed, *(p.method for p in log)))
    table(("Разрешено", "Потрачено", "Время, с", *TRIALS[:4]), linked)
    lines += ["## Предел долгой карьеры", "",
              "Все изучили всё доступное. Различается число одновременно подготовленных перков. "
              "Крайний случай, без оценки нужных лет обучения.", ""]
    late_rows, full = late()
    limits = []
    for label, rows in (("Все сразу",[full]), ("Один на человека",late_rows)):
        ideal = tuple(map(min,zip(*rows)))
        limits.append((label,len(rows),len(set(rows)),len(set(frontier(rows))),
                       sum(map(pass_all,rows)),sum(v==ideal for v in rows),csv(ideal)))
    table(("Перки","Тройки","Векторы","Граница","Успели","Все минимумы","Минимумы, с"),limits)
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write", action="store_true")
    flags = parser.parse_args()
    target = Path(__file__).with_name("RESULTS.md")
    result = report()
    if flags.check:
        if result != target.read_text(encoding="utf-8"):
            raise SystemExit("RESULTS.md расходится с расчётом")
        print("RESULTS.md совпадает с повторным расчётом")
    elif flags.write:
        target.write_bytes(result.encode("utf-8"))
    else:
        print(result, end="")
