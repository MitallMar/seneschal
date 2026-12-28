"""Audit an explicit paired design using the project's existing pairs library. Read only."""

import argparse
import csv
import hashlib
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

AUDIT = Path(__file__).resolve().parents[3] / "ustye/audit"
sys.path.insert(0, str(AUDIT))
import pairs


def check(ok, why):
    if not ok:
        raise ValueError(why)


def text(value):
    check(
        type(value) in (str, int, float)
        and str(value).strip()
        and str(value) == str(value).strip(),
        "Пустая метка, крайние пробелы или неверный тип",
    )
    return str(value)


def design(plan):
    check(
        isinstance(plan, dict)
        and set(plan) - {"split"}
        == {"question", "key", "factor", "variants", "metric", "unit", "cases"},
        "Проверьте поля плана",
    )
    for k in ("question", "factor", "metric", "unit"):
        check(isinstance(plan[k], str) and text(plan[k]), "Нужен текст " + k)
    key = plan["key"]
    check(
        type(key) is list and key and all(isinstance(k, str) and text(k) for k in key),
        "Проверьте состав ключа",
    )
    if "split" in plan:
        check(plan["split"] in key, "Разрез должен входить в ключ")
    check(
        len({*key, plan["metric"], plan["factor"]}) == len(key) + 2,
        "Поля должны различаться",
    )
    check(
        type(plan["variants"]) is list and len(plan["variants"]) == 2,
        "Нужно два варианта",
    )
    arms = list(map(text, plan["variants"]))
    check(arms[0] != arms[1], "Варианты совпали")
    check(type(plan["cases"]) is list and plan["cases"], "Нет плана случаев")
    units = {}
    for row in plan["cases"]:
        check(
            type(row) is list and len(row) == len(key) + 1,
            "Строка плана должна содержать ключ и группу",
        )
        case = tuple(map(text, row[:-1]))
        check(case not in units, "Повтор ключа в плане " + str(case))
        units[case] = text(row[-1])
    return arms, units


def compare(plan, records):
    arms, units = design(plan)
    key, by, value = plan["key"], plan["factor"], plan["metric"]
    selected = []
    counts = defaultdict(int)
    for r in records:
        check(isinstance(r, dict), "Нужны строки объектов")
        arm = text(r[by])
        counts[arm] += 1
        if arm not in arms:
            continue
        row = {k: text(r[k]) for k in key}
        row[by] = arm
        row[value] = pairs.finite(r[value])
        selected.append(row)
    expected = [(*k, v) for k in units for v in arms]
    grid = pairs.matrix(selected, [*key, by], expected)
    if "split" not in plan:
        stats = summarize(grid, units, arms, value, key, by)
    else:
        pos = key.index(plan["split"])
        labels = sorted({k[pos] for k in units})
        stats = {
            "split": plan["split"],
            "strata": {
                k: summarize(
                    grid,
                    {case: g for case, g in units.items() if case[pos] == k},
                    arms,
                    value,
                    key,
                    by,
                )
                for k in labels
            },
        }
    return dict(
        question=plan["question"],
        metric=value,
        variants=arms,
        unit=plan["unit"],
        rows_total=sum(counts.values()),
        rows_used=len(selected),
        rows_other=sum(counts.values()) - len(selected),
        **stats,
        independence="Требует проверки происхождения данных. Число групп не доказывает независимость.",
    )


def summarize(grid, units, arms, value, key, by):
    eligible = [grid[(*case, v)] for case in units for v in arms]
    raw = pairs.compare(eligible, key, by, *arms, value, {}, len(units))
    groups = defaultdict(list)
    for k, unit in units.items():
        groups[unit].append(tuple(grid[(*k, v)][value] for v in arms))
    means = [tuple(statistics.mean(col) for col in zip(*g)) for g in groups.values()]
    grouped = pairs.differences(means)
    return {
        "by_case": raw,
        "by_group": grouped,
        "group_size": [min(map(len, groups.values())), max(map(len, groups.values()))],
        "sign_change": (raw["delta"] > 0) - (raw["delta"] < 0)
        != (grouped["delta"] > 0) - (grouped["delta"] < 0),
    }


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(plan, data, array=None):
    before = [digest(p) for p in (plan, data)]
    result = compare(pairs.read(plan), pairs.rows(data, array))
    check(
        before == [digest(p) for p in (plan, data)], "Файлы изменились во время чтения"
    )
    return dict(result, plan_sha256=before[0], data_sha256=before[1])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plan", type=Path)
    cli.add_argument("data", type=Path)
    cli.add_argument("--array")
    args = cli.parse_args()
    try:
        print(
            json.dumps(
                run(args.plan, args.data, args.array),
                ensure_ascii=False,
                indent=2,
                allow_nan=False,
            )
        )
    except (OSError, ValueError, TypeError, KeyError, csv.Error, OverflowError) as err:
        sys.exit("Сравнение остановлено. " + str(err))
