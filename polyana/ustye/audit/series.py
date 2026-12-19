"""Планы и контрольные равенства для архивов Route05, Layer02 и Economy06."""

from itertools import chain, product
from statistics import mean

from labs import WORLD_SEEDS
from pairs import finite, matrix, read, require, rows


def transitions(folder, count, replay=None):
    results = {}
    repeats = 0
    for path in sorted(folder.glob("*.jsonl")):
        for case in rows(path):
            number, start, goals, legs, _, _ = case
            require(type(number) is int and 0 <= number < count and len(legs) == 2,
                    f"{path.name} · номер или режимы {number}")
            for mode, leg in enumerate(legs):
                key = (number, mode)
                require(key not in results, f"повтор перехода {key}")
                if leg["timeout"] and replay:
                    replacement, = rows(replay / f"{number}.jsonl")
                    require(replacement[:3] == case[:3] and
                            replacement[3][mode]["distance"] == leg["distance"], f"{key} · другой повтор")
                    leg = replacement[3][mode]
                    repeats += 1
                require(leg["timeout"] is False and 0 <= leg["goal_error"] < .01,
                        f"{key} · цель не достигнута")
                results[key] = (start, goals, leg)
    require(len(results) == count * 2, f"{folder.name} · неполная серия переходов")
    return results, repeats


def movement(qa):
    old, fix, auto = (qa / f for f in ("Stress05-10000", "Fix05-10000", "Auto05"))
    base, first = transitions(old / "main", 5000, old / "replay")
    corrected, second = transitions(fix / "main", 5000, fix / "replay")
    control, _ = transitions(auto / "control/main", 5000)
    smooth, _ = transitions(auto / "review/task1", 5000)
    fog, _ = transitions(auto / "review/fog", 200)
    for key, (start, goals, leg) in base.items():
        for other in (corrected, control, smooth):
            a, b, test = other[key]
            require((a, b, test["distance"]) == (start, goals, leg["distance"]),
                    f"{key} · разные начальные условия")
            require(test["minsep"] >= .72 and test["unsafe_ticks"] == 0, f"{key} · сближение или стена")
        require(smooth[key][2]["seconds"] == control[key][2]["seconds"], f"{key} · изменилось время")
    for key, (_, _, leg) in chain(smooth.items(), fog.items()):
        require(leg["minsep"] >= .72 and leg["unsafe_ticks"] == 0 and 0 <= leg["jump"] <= .20,
                f"{key} · шаг, сближение или стена")
    before = [control[k][2]["jump"] for k in base]
    after = [smooth[k][2]["jump"] for k in base]
    return {"transitions": len(base), "fog": len(fog), "replays": [first, second],
            "old_close": sum(r["minsep"] < .72 for _, _, r in base.values()),
            "old_unsafe": sum(r["unsafe_ticks"] > 0 for _, _, r in base.values()),
            "jumps_over_20cm": [sum(x > .20 for x in group) for group in (before, after)],
            "max_step_cm": [round(max(group) * 100, 2) for group in (before, after)],
            "increased_over_1cm": sorted(k for k in base if
                                         smooth[k][2]["jump"] - control[k][2]["jump"] > .01)}


def routes(root):
    plan = {"site": (range(4200, 4230), (0, 40, 75, 100)),
            "layer": (range(2520, 2524), (0, 75, 100))}
    expected = ((kind, s, p) for kind, dims in plan.items() for s, p in product(*dims))
    cases = matrix(rows(root / "Route05/series/result/series.jsonl"),
                   ("kind", "seed", "pressure"), expected)
    for key, r in cases.items():
        whole = key[0] == "layer"
        require("error" not in r and r["accepted"] is True and r["failures"] == 0,
                f"{key} · отклонённая карта")
        require(r["minPaths"] >= (2 if whole else 1)
                and len(r["lengths"]) == (6 if whole else 16)
                and all(v > 0 for v in r["lengths"]), f"{key} · маршруты")
        edits = sum(t != 0 for _, t in r["sites"])
        require(edits == r["changes"] and bool(edits) == (r["before"] != r["after"])
                and bool(edits) == bool(r["closed"] + r["alternatives"] + r["missing"]),
                f"{key} · правки преград")
    return {"maps": len(cases), "edits": sum(r["changes"] for r in cases.values())}


def bit(row, field):
    require(row[field] in ("0", "1"), f"{row['seed']} · {field} не 0/1")
    return int(row[field])


def roads(root):
    folder = root / "Layer02"
    goals = ("first", "second", "third", "camp", "cache")
    ages = ("1", "6", "12")
    seeds = range(81001, 81061)
    expected = ((str(seed), str(d), g, t) for seed in seeds for d in range(1, 11)
                for g in (goals if d < 10 else goals[:3]) for t in ages)
    fields = ("seed", "depth", "goal", "month_or_trip_offset")
    cases = matrix(rows(folder / "verified/roads.csv"), fields, expected)
    near, asymmetric = [], []
    for key, r in cases.items():
        light, cargo, both, wide, exact = (bit(r, k) for k in
            ("light20", "cargo20", "through", "within60", "exact_edges"))
        require(both == light * cargo and exact <= both <= wide, f"{key} · путь туда и обратно")
        edges, closed = int(r["edges"]), int(r["closed"])
        require(edges > 0 and 0 <= closed <= edges and exact == (closed == 0),
                f"{key} · рёбра")
        pct = finite(r["steps_pct"])
        require(abs(pct - 100 * (edges - closed) / edges) < 1e-8, f"{key} · доля шагов")
        require(finite(r["fast_s"]) > 0 and finite(r["base_s"]) > 0 and
                (finite(r["near20_s"]) >= finite(r["fast_s"]) - .01 if both else not r["near20_s"]),
                f"{key} · время обхода")
        if not both and pct >= 99:
            near.append((round(pct, 4), *key, wide))
        if light != cargo:
            asymmetric.append((*key, light, cargo))
    study = read(folder / "verified/study.json")
    require(study["seeds"] == list(seeds) and study["schema"] == "dolya.seasons/1", "состав миров")
    levels = matrix(study["rows"], ("depth",), product(range(1, 11)))
    for (d,), level in levels.items():
        cells = matrix(level["cells"], ("age",), product((1, 6, 12)))
        for (age,), cell in cells.items():
            group = [cases[str(s), str(d), g, str(age)] for s in seeds
                     for g in (goals if d < 10 else goals[:3])]
            require(cell["n"] == len(group) and
                    abs(cell["steps"] - mean(finite(r["steps_pct"]) for r in group)) <= .000501,
                    f"{d}/{age} · объём серии или шаги")
            for label, field in (("through", "through"), ("wide", "within60"), ("exact", "exact_edges")):
                require(cell[label] == sum(int(r[field]) for r in group), f"{d}/{age} · {label}")
    # Repeated observations of the same worlds are not additional independent trials.
    repeat = matrix(rows(folder / "returns/observations.csv"), fields[:3],
                    product(map(str, range(81001, 81016)), "34567", goals))
    better, worse, shared = [], [], 0
    for key, r in repeat.items():
        for t in ages:
            require(r["m" + t] == cases[key + (t,)]["through"], f"{key}/{t} · повтор")
        months = [bit(r, f"m{m}") for m in range(1, 13)]
        require(all(months) == bit(r, "all12"), f"{key} · непрерывная доступность")
        if key[1] == "6":
            change = bit(r, "fresh11_12") - months[-1]
            shared += int(months[-1] and change == 0)
            if change:
                (better if change > 0 else worse).append(key)
    return {"rows": len(cases), "repeated_goals": len(repeat),
            "old_steps_99_but_no_roundtrip": sorted(near, reverse=True),
            "asymmetric": sorted(asymmetric), "fresh_gains_6": len(better), "fresh_losses_6": sorted(worse),
            "both_records_6": shared, "usable_either_6": shared + len(better) + len(worse)}


TAGS = """bigPack bigTrade bust charm charmRope cheap compact dear five fixedSites fixedTrade
freeSub heavy lessWater lively lowLoad main mass moreBuyers noCache noCraft noGuests noOrders
noRisk noStore noSub noTrade plain porter porterRope posted rareWater rich road scarce staticTown
ten thirdRope thirdShop twoAlchemists""".split()
GOODS = """cap chip essence fist gland horn hot light meat moss nut resin rock root salt skin
small spore vein water""".split()
MONTHS = "1 3 6 12 36 60 72 84 120 240".split()
SERVICES = "alchemy depot forge healer inn mage shop supply tavern".split()


def economy(folder):
    # The original experiment predates the ordinary food correction.
    fields = ("tag", "seed")
    worlds = matrix(rows(folder / "bench.csv"), fields, product(TAGS, map(str, WORLD_SEEDS)))
    goods = matrix(rows(folder / "goods.csv"), fields + ("good",),
                   (key + (g,) for key in worlds for g in GOODS))
    services = matrix(rows(folder / "services.csv"), fields + ("month", "service"),
                      (key + (m, s) for key in worlds for m, s in product(MONTHS, SERVICES)))
    tol = 1e-6
    for key, r in goods.items():
        units = [int(r[k]) for k in ("raw", "inputs", "exported", "waste", "stock")]
        require(min(units) >= 0 and sum(units) == int(r["delivered"]), f"{key} · движение товара")
    for key, r in services.items():
        counts = [finite(r[k]) for k in ("served", "missing", "busy", "quality")]
        require(min(counts) >= -tol and abs(sum(counts) - finite(r["want"])) <= tol,
                f"{key} · спрос и причины отказов")
        require(r["teams"] == worlds[key[:2]]["t" + r["month"]], f"{key} · число артелей")
    for key, r in worlds.items():
        for k in ("cashError", "stockError", "businessError", "overweight", "earlySales", "partialKits", "capHits"):
            require(abs(finite(r[k])) <= tol, f"{key} · {k}")
        for column, detail in (("local", "localCash"), ("external", "exportCash")):
            total = sum(finite(goods[key + (g,)][detail]) for g in GOODS)
            require(abs(total - finite(r[column])) <= tol, f"{key} · выручка {column}")
        net = finite(r["local"]) + finite(r["external"]) - finite(r["cost"]) - finite(r["fees"])
        require(abs(net - finite(r["net"])) <= tol and
                abs(finite(r["start"]) + finite(r["entrant"]) + net - finite(r["end"])) <= tol,
                f"{key} · денежный баланс")
        require(10 + int(r["entered"]) - int(r["exited"]) == int(r["t240"]), f"{key} · артели")
    return {"worlds": len(worlds), "goods": len(goods), "services": len(services),
            "nonempty_240": sorted(k for k, r in worlds.items() if int(r["t240"]) > 0)}
