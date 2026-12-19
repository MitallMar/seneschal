"""Доля искателя · 04. Секунды и условные расходы исключительно для лаборатории."""
from dataclasses import dataclass, replace
from functools import cache
from itertools import combinations_with_replacement, product
from typing import NamedTuple

# Буква = ступень практики. GG обозначает навык с выбранным перком.
MUNDANE = "GRPHD"
MAGIC = "VT"
ROOTS = "GRPHVT"
TRIALS = ("разведка", "плита", "засада", "добыча", "раненый", "потеря")
# Два готовых выпуска из школы. Второй строится на совместной практике.
SCHOOL = dict(G=("GGH", "GDD"), R=("RRG", "RPD"), P=("PPD", "PGH"),
              H=("HHP", "HDG"), V=("VVR", "VRT"), T=("TTP", "TPD"))
# Практикумы с другим наставником. Обучение добыче доступно всем.
PAIR = dict(G="H", R="P", P="G", H="P", V="R", T="P")


def key(s):
    if set(s) - set(MUNDANE + MAGIC) or any(s.count(x) > 2 for x in s):
        raise ValueError(s)
    return "".join(sorted(s, key=(MUNDANE + MAGIC).index))


def variants(system, gifted):
    """Уникальные профили и пути к ним. Третий член команды имеет доступ к школе."""
    permitted = MUNDANE + (MAGIC if gifted else "")
    result = {}
    for a in ROOTS:
        if a not in permitted:
            continue
        if system == "fixed":
            rows = SCHOOL[a]
        elif system == "guild":
            rows = [a + b + c for b in a + PAIR[a] + "D" for c in permitted
                    if a + b != c + c]
        elif system == "free":
            rows = [a + b + c for b, c in product(permitted, repeat=2)
                    if a + b != c + c]
        else:
            raise ValueError(system)
        for row in rows:
            result.setdefault(key(row), []).append(row)
    return result


def parties(system="guild", gifted=1):
    basic, school = [sorted(variants(system, x)) for x in (False, True)]
    for left in combinations_with_replacement(basic, 3 - gifted):
        for right in combinations_with_replacement(school, gifted):
            yield left + right


@dataclass(frozen=True)
class Conditions:
    # Независимая проба. spend уже исключает неприкосновенный остаток.
    spend: int = 4
    weak: bool = False   # Велис ослаблен, например рядом сухой гном
    solo: bool = False   # черновая ошибка совмещения двух поручений одним
    pack: bool = True   # третий свободен для укладки добычи
    exit: bool = True   # отход к проверенному укрытию
    drill: bool = True  # разучены сигналы с данной парой
    broken: tuple = ()  # индексы новых людей без совместной тренировки
    known: bool = True   # подтверждены поворот и длинная дорога
    signal: bool = True
    line: bool = False   # шнур доступен вдоль всего подхода и выучен знак
    tool: bool = True
    rig: bool = True
    visible: bool = True
    loud: bool = False


BASE = Conditions()


class Plan(NamedTuple):
    seconds: int
    spend: int
    method: str
    actors: tuple = ()


class Ore(NamedTuple):
    seconds: int
    units: int
    grade: str


def extract(skill, *, tool=True, stock=4, grams=4000, ml=4000):
    """Одна осмотренная друза, единица 500 г / 300 мл. Числа заменяемы."""
    n = key(skill).count("D")
    if min(stock, grams, ml) < 0:
        raise ValueError("Отрицательный остаток")
    count = min((2, 3, 4)[n], stock, grams // 500, ml // 300)
    if not tool or not count:
        return None
    return Ore((180, 125, 85)[n], count, ("обычный", "чистый", "отборный")[n])


@cache
def pair(left, right, c=BASE):
    """Работа по ролям, порядок важен. Все способы приводят к одной локальной цели."""
    a, b = key(left).count, key(right).count
    g, r, h, v, t = map(a, "GRHVT")
    guard, eye, rope, light = map(b, "GRPV")
    # Цена ослабления в стенде выражена большей затратой времени.
    dim = 55 if c.weak else 0
    cord = c.line and c.rig and c.drill and not c.signal
    # Уложить шнур до ухода передового. Сигнал при тревоге уже подготовлен.
    call = 0 if c.signal or cord else 45
    setup = 30 if cord else 0
    chart = (105, 65, 35)[rope] if c.known else (130, 95, 70)[rope]
    # Показать след на видимом краю и привязать его к развилке.
    shared = c.drill and (c.signal or cord)
    # Второй умеет читать след либо первый сам умеет вести привязку.
    orient = shared and r and rope and (eye or a("P"))
    sight = max(55, (160, 95, 55)[r] - (20 if orient else 0))
    scout = [Plan(sight + chart + call, 0, "след + сверка")]
    if v:
        scout.append(Plan((0, 100, 50)[v] + dim + chart + call, 1, "косой свет + сверка"))
    if c.known and r and light:
        scout.append(Plan((0, 120, 80)[r] + (0, 65, 35)[light] + dim + call, 1,
                          "след + подсветка ориентира"))
    if setup:
        scout = [Plan(p.seconds + setup, p.spend, p.method + " + шнур") for p in scout]
    # Безопасное попадание за плиту. Подкладка остаётся и после расхода Тектума.
    slab = []
    if c.known:
        slab.append(Plan((410, 340, 265)[rope], 0, "проверенный обход"))
    if c.rig:
        slab.append(Plan((190, 130, 90)[g] + (145, 90, 50)[rope], 0, "рычаг + снасть"))
        if c.loud:
            slab.append(Plan((135, 95, 65)[g] + (70, 55, 40)[rope], 0, "раскол · шум"))
    if t:
        slab.append(Plan((0, 90, 45)[t] + (100, 70, 45)[rope], 4 if t == 1 else 3,
                         "сдвиг + место под камень"))
    # Две открытые стороны. Время до сбора под прикрытием, ударов здесь нет.
    swap = shared and g and eye and (guard or r)
    face = max(25, (75, 43, 25)[g] - (18 if swap else 0))
    alarm = [Plan(face + (60, 38, 22)[eye] + call, 0, "прикрыть + дозор")]
    if c.exit and c.known and a("P") and eye:
        alarm.append(Plan((0, 52, 39)[a("P")] + (0, 34, 24)[eye] + call, 0,
                          "к укрытию + дозор"))
    if v:
        alarm.append(Plan((0, 45, 28)[v] + (60, 38, 22)[eye] + dim + call, 2, "щит + дозор"))
    if light:
        alarm.append(Plan((75, 43, 25)[g] + (0, 40, 20)[light] + dim + call, 2, "прикрыть + свет"))
    # Одна рабочая смена с выставлением сторожа, до двух образцов обязательно.
    batch = extract(left, tool=c.tool)
    mine = []
    if batch:
        watch = min((80, 48, 30)[guard], (80, 45, 28)[eye])
        mine.append(Plan(batch.seconds + watch, 0, "снять + караул"))
        if light:
            mine.append(Plan(batch.seconds + (0, 42, 25)[light] + dim, 2, "снять + покров"))
    # Оказание помощи и подготовка выноса, затем оба несут до ближней ниши.
    aid = (165, 95, 55)[h]
    carry = min((170, 115, 80)[guard], (170, 120, 75)[rope] if c.rig else 170)
    save = [Plan(aid + carry, 0, "перевязка + вынос")]
    return tuple(tuple(p for p in jobs if p.spend <= c.spend) if c.visible else ()
                 for jobs in (scout, slab, alarm, mine, save))


def options(team, scene, c=BASE):
    """Планы с индексами участников. Решение о цене остаётся снаружи."""
    if len(team) < 2:
        return []
    plans = []
    for i, x in enumerate(team):
        for j, y in enumerate(team):
            if i == j and not c.solo:
                continue
            settings = replace(c, drill=False) if i in c.broken or j in c.broken else c
            for p in pair(x, y, settings)[scene]:
                plans.append(p._replace(actors=(i, j)))
                if scene == 3 and c.pack and len(team) == 3 and i != j:
                    gain = packing(x)
                    if gain:
                        plans.append(Plan(p.seconds - gain, p.spend, p.method + " + укладка",
                                          (i, j, 3-i-j)))
    return sorted(plans)


def packing(worker):
    return (40, 15, 0)[worker.count("D")]


@cache
def two(x, y, c):
    candidates = [pair(x, y, c), pair(y, x, c)]
    if c.solo:
        candidates += [pair(x, x, c), pair(y, y, c)]
    return tuple(min(p.seconds for group in groups for p in group)
                 for groups in zip(*candidates))


def measure(team, c=BASE):
    """Три работоспособных участника, три поочерёдных исключения."""
    if c.broken:
        raise ValueError("Для частичной тренировки используйте options с исходными индексами")
    a, b, d = team
    rows = (two(b, d, c), two(a, d, c), two(a, b, c))
    best = [min(col) for col in list(zip(*rows))[:4]]
    if c.pack:
        best[3] = min(best[3], packed(a, b, c), packed(a, d, c), packed(b, d, c))
    return (*best, max(row[4] for row in rows), max(sum(row[:4]) for row in rows))


@cache
def packed(x, y, c):
    return min(plan.seconds - packing(worker) for worker, watcher in ((x, y), (y, x))
               for plan in pair(worker, watcher, c)[3])


@cache
def gaps(x, y, spells):
    """Нет пары для заранее разрешённой работы. Ручной приказ всегда возможен."""
    if not spells:
        x, y = (profile.replace("V", "").replace("T", "") for profile in (x, y))
    routines = (
        (("RV", "P"), ("R", "V")),
        (("GT", "P"),),
        (("GV", "R"), ("G", "V"), ("P", "R")),
        (("D", "GRV"),),
        (("H", "GP"),),
    )
    return tuple(i for i, methods in enumerate(routines) if not any(
        any(k in u for k in first) and any(k in v for k in second)
        for u, v in ((x, y), (y, x)) for first, second in methods))


def manual(team, spells=True):
    return sum(len(gaps(*team[:i], *team[i+1:], spells)) for i in range(3))


def route(team, allowance, c=BASE):
    """Связанный пример для первых четырёх проб. Один запас, без пополнения."""
    states = {0: (0, ())}
    for i in range(4):
        next_states = {}
        for plan in options(team, i, c):
            for used, (elapsed, log) in states.items():
                k = used + plan.spend
                if k <= allowance:
                    row = elapsed + plan.seconds, log + (plan,)
                    if k not in next_states or row < next_states[k]:
                        next_states[k] = row
        states = next_states
    return min(((s, k, log) for k, (s, log) in states.items()), default=None)
