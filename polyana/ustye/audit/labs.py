"""Проверки архивов второго этапа u19. Никакого исполнения кода лабораторий."""

import math
import statistics
from itertools import product

from pairs import differences, finite, matrix, read, require, rows

WORLD_SEEDS = (1847, 7051, 11903, 24407, 39301, 41213, 55001, 67819)


def atlas(folder):
    full, field = read(folder / "atlas.json"), read(folder / "field.json")
    # Explicit public fields. A new field must be reviewed before it reaches the captain.
    public = {
        "sites": (15, "advice lead name quiet route"),
        "zones": (45, "floor name terrain test"),
        "families": (36, "floors name shape"),
        "animals": (108, "avoid false family floor home name reaction trace weak zone"),
        "lots": (120, "below buyer count false floor g grade kind method ml name process sign source spoil work_s zone"),
        "hazards": (45, "boundary counter effect floor name retreat warn zone"),
    }
    require(field.keys() == public.keys() | {"schema", "categories", "web"}, "разделы полевой книги")
    for section, (n, fields) in public.items():
        source = full[section]
        require(len(source) == n and source.keys() == field[section].keys(), f"{section} · состав")
        for key, card in source.items():
            require({k: card[k] for k in fields.split()} == field[section][key],
                    f"{section}/{key} · открытые поля не совпадают")
            if "floor" in card:
                require(card["floor"] in full["sites"], f"{key} · ярус")
            if "zone" in card:
                require(full["zones"][card["zone"]]["floor"] == card["floor"], f"{key} · район")
            if section == "animals":
                require(card["floor"] in full["families"][card["family"]]["floors"], f"{key} · семейство")
            if section == "lots":
                require(card["g"] > 0 and card["ml"] > 0, f"{key} · масса или объём")
    return {"public_cards": sum(n for n, _ in public.values())}


def combat(folder):
    modes = ("live", "transit", "equal", "fixed", "none")
    sites, plans, seeds = range(3), range(4), range(3417, 6017, 113)
    raw = folder / "field-final"
    trips = matrix(rows(raw / "all.jsonl"), ("mode", "site", "plan", "seed"),
                   product(modes, sites, plans, seeds))
    table = matrix(rows(folder / "field-summary.csv"), ("mode", "site", "plan"),
                   product(modes, map(str, sites), map(str, plans)))
    failed = []
    for (mode, site, plan, seed), r in trips.items():
        case = f"{seed}/{site}/{plan}/{mode}"
        require(r["case"] == case and r["same_field"] == 3417, f"{case} · опыт или карта")
        require(r["expiry"] is False and r["stalled"] is False, f"{case} · незавершён")
        require(type(r["returned"]) is bool and r["seconds"] > 0, f"{case} · возврат или время")
        require(all(type(r[k]) is int and r[k] >= 0 for k in ("dug", "delivered", "dropped")),
                f"{case} · масса в граммах")
        if r["returned"]:
            require(r["dug"] == r["delivered"] + r["dropped"], f"{case} · баланс груза")
        else:
            require(r["delivered"] == 0, f"{case} · доставлено без возврата")
            failed.append(case)
        if mode == "transit":
            require(r["paths"] and r["paths"] == trips[mode, site, 0, seed]["paths"]
                    and r["battles"] == r["harm"] == 0, f"{case} · изменился контроль без реакций")
        require(r["battles"] + r["avoided"] == r["meet"], f"{case} · встречи")
    for (mode, site, plan), record in table.items():
        g = [trips[mode, int(site), int(plan), s] for s in seeds]
        check = {"n": len(g), "returned": sum(r["returned"] for r in g),
                 "kg_h": statistics.mean(r["delivered"] * 3.6 / r["seconds"] for r in g)}
        for field in ("dug", "dropped", "delivered", "wounds", "lost", "seconds"):
            check[field] = statistics.mean(r[field] for r in g)
        for k, v in check.items():
            require(abs(finite(record[k]) - v) <= .00005001, f"{mode}/{site}/{plan} · таблица {k}")
    delta = {}
    for site in sites:
        delta[site] = differences([(trips["live", site, 1, s]["delivered"],
                                    trips["live", site, 2, s]["delivered"]) for s in seeds])
    return {"trips": len(trips), "groups": len(table), "no_return": sorted(failed),
            "two_vs_one_guard_g": delta}


def world(folder):
    data = read(folder / "paired.json")
    settings = list(product(("archive", "learn", "rate", "pause"), (0, 5, 20), [0]))
    settings.append(("learn", 0, 17520))
    cases = matrix(data["pairs"], ("model", "growth", "thaw", "seed"),
                   (s + (seed,) for s in settings for seed in WORLD_SEEDS))
    require(len(data["summary"]) == len(settings), "число вариантов мира")
    for setting in settings:
        name = "-".join(map(str, setting))
        g = [cases[setting + (seed,)] for seed in WORLD_SEEDS]
        for r in g:
            require(0 <= r["empty"] <= r["returns"] <= r["depart"]
                    and r["returns"] > 0 and r["kg"] >= 0, f"{name}/{r['seed']} · рейсы")
            require(math.isclose(100 * r["empty"] / r["returns"], r["pct"]), f"{name} · доля пустых")
        for k in ("depart", "returns", "empty", "kg", "pct", "waits"):
            require(math.isclose(statistics.mean(r[k] for r in g), data["summary"][name][k]),
                    f"{name} · сводка {k}")
    return {"rows": len(cases), **{
        k: differences([(cases["archive", 0, 0, s][k], cases["learn", 0, 0, s][k])
                        for s in WORLD_SEEDS]) for k in ("empty", "kg", "waits")}}


def classes(folder):
    cat = read(folder / "catalog.json")
    arts = cat["arts"]
    codes = {r["code"] for r in arts}
    require(len(cat["people"]) == 7 and len(cat["tracks"]) == 13, "народы или направления")
    require(len(codes) == len(arts) == 112, "повтор или пропуск кода приёма")
    for r in arts:
        branches = cat["people"] if r["born"] else cat["tracks"]
        require(r["branch"] in branches and r["id"] == "classes." + r["code"]
                and r["combo"] in codes, f"{r['id']} · направление или связка")
    examples = read(folder / "examples.json")
    require([examples["units"][k] for k in ("time", "mass", "volume")] == ["game_seconds", "g", "ml"],
            "единицы обмена")
    return {"arts": len(arts), "tracks": len(cat["tracks"])}


def depth(folder):
    seeds = [3417, 1847, 25, 1729, 2026] + [20001 + 97 * i for i in range(43)]
    profiles = "bound debtor hunter pro retired veteran worker".split()
    variants = ("off", "memory", "legacy")
    horizons = (30, 40, 50)
    cases = matrix(read(folder / "careers.json"), ("name", "drive", "seed", "horizon"),
                   product(profiles, variants, seeds, horizons))
    for key in product(profiles, variants, seeds):
        prev = None
        for h in horizons:
            r = cases[key + (h,)]
            require(0 <= r["active"] <= r["years"] <= h and 0 <= r["excess"] <= r["trips"],
                    f"{key}/{h} · годы или превышения")
            for k in ("trips", "workH", "active", "forecast", "excess", "events"):
                require(r[k] >= (prev[k] if prev else 0), f"{key}/{h} · убывает {k}")
            prev = r
    rates = {}
    for v in ("off", "memory"):
        g = [cases["bound", v, s, 50] for s in seeds]
        rates[v] = {k: sum(r[k] for r in g) for k in ("trips", "excess", "active")}
    return {"snapshots": len(cases), "lives": len(cases) // len(horizons), "bound_50": rates}


def charts(folder):
    summary = read(folder / "pairs.json")
    for k in ("phase", "jobs", "byMap"):
        require(sum(summary[k].values()) == summary["pairs"] == 864, f"пары · {k}")
    require(summary["eyesDiffer"] == summary["deliveredDiffer"] == 828, "сводка о передаче")
    data = read(folder / "years.json")
    settings = list(product((20, 35, 50), "sealed common paid heirs full flood".split(), [1]))
    settings.extend(product([35], ("common", "heirs", "flood"), (0, 2)))
    fields = ("span", "policy", "drift")
    groups = matrix(data["groups"], fields, settings)
    base = list(product(("amber", "amethyst", "azure"), (1847, 3417, 7049)))
    cases = matrix(data["data"], fields + ("map", "seed"), (s + k for s in settings for k in base))
    for key, r in cases.items():
        require(r["revenue"] == r["payments"] and r["useful"] + r["routine"] == r["surveys"],
                f"{key} · оплата или съёмки")
    for s, group in groups.items():
        require(group["n"] == len(base), f"{s} · число записей")
        for field in ("access", "fresh", "surveys", "trades"):
            avg = statistics.mean(cases[s + k][field] for k in base)
            require(abs(group[field] - avg) <= .005001, f"{s} · сводка {field}")
    return {"rows": len(cases), "pairs_summary_only": summary["pairs"]}


def prologue(folder):
    people, links = read(folder / "people.json"), read(folder / "links.json")
    ids = {x["id"] for x in people}
    edges = {frozenset((r["a"], r["b"])) for r in links}
    require(len(ids) == len(people) == 20 and len(edges) == len(links) == 20, "состав или пары")
    require(all(len(edge) == 2 and edge <= ids for edge in edges), "ссылка на спутника")
    return {"people": len(ids), "pairs": len(edges)}


def dara(root):
    def get(lab, name):
        return read(root / f"u19-{lab}" / "out/stage2" / (name + ".json"))

    request = get("prologue", "message")
    require(request["event_id"] == "dara-8-01" and request["level"] == 8
            and request["kind"] == "help_request", "номер просьбы")
    at = request["delivered_at_s"]
    require(at == 108000 and at - request["observed_at_s"] == 18000
            and at - request["due_at_s"] == 21600, "давность и просрочка")
    sources = {"world": get("world", "dara")["request"],
               "classes": get("classes", "examples")["dara"]["input_and_proposal"]["request"],
               "charts": get("charts", "exchange")["event"],
               "prologue": get("prologue", "Дара-контроль")["input"]}
    for name, value in sources.items():
        require(value == request, f"{name} · другая просьба")
    cases = get("depth", "rescue-cases")
    require(len(cases) == len({r["name"] for r in cases}) == 14
            and all(r["event"] == request for r in cases), "depth · список случаев или просьба")
    return {"labs": 5, "depth_cases": len(cases), "age_s": 18000, "late_s": 21600}
