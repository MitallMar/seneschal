"""Парные сравнения CSV/JSONL/JSON. Одна строка на сочетание условий и вариант."""

import argparse
import csv
import json
import math
import statistics
import sys
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, f"повтор поля {key!r}")
        result[key] = value
    return result


def finite(value):
    require(type(value) in (str, float, int), f"нужно число, получено {value!r}")
    value = float(value)
    require(math.isfinite(value), "число вне допустимого диапазона")
    return value


def loads(text):
    return json.loads(text, object_pairs_hook=unique, parse_constant=finite, parse_float=finite)


def read(path):
    return loads(path.read_text(encoding="utf-8-sig"))


def rows(path, array=None):
    if path.suffix.lower() == ".json":
        obj = read(path)
        if array:
            obj = obj[array]
        require(isinstance(obj, list), "нужен массив записей, укажите --array при необходимости")
        yield from obj
        return
    require(not array, "--array только для JSON")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix.lower() == ".jsonl":
            for n, line in enumerate(stream, 1):
                try:
                    yield loads(line)
                except ValueError as exc:
                    raise ValueError(f"{path.name}:{n} {exc}") from exc
        else:
            require(path.suffix.lower() == ".csv", "нужен CSV, JSON или JSONL")
            reader = csv.DictReader(stream, strict=True)
            fields = reader.fieldnames or []
            require(fields and all(fields) and len(set(fields)) == len(fields),
                    "пустая таблица или повтор заголовка CSV")
            for row in reader:
                require(None not in row and None not in row.values(),
                        f"{path.name}:{reader.line_num} число полей отличается от заголовка")
                yield row


def matrix(records, fields, expected):
    """Validate identities against a design defined independently of the result."""
    found = {}
    expected = set(expected)
    require(expected, "пустой план опыта")
    for row in records:
        key = tuple(row[name] for name in fields)
        require(not any(isinstance(v, bool) for v in key), f"логическое значение в ключе {key}")
        require(key in expected, f"лишний случай {key}")
        require(key not in found, f"повтор случая {key}")
        found[key] = row
    if missing := expected - found.keys():
        raise ValueError(f"пропущено {len(missing)}, например {min(missing, key=str)}")
    return found


def differences(pairs):
    """Descriptive only. No independence assumption or significance test."""
    a, b = zip(*pairs)
    d = [finite(y - x) for x, y in zip(a, b)]
    n = len(d)
    total = math.fsum(d)
    return dict(n=n, a=statistics.mean(a), b=statistics.mean(b),
                delta=total / n, median=statistics.median(d),
                plus=sum(v > 0 for v in d), equal=d.count(0), minus=sum(v < 0 for v in d),
                omit_one=[(total - max(d)) / (n - 1), (total - min(d)) / (n - 1)]
                if n > 1 else None)


def compare(records, key, by, a, b, value, where, expect):
    require(a != b, "нужны два разных варианта")
    fields = [*key, by, value, *where]
    require(key and len(fields) == len(set(fields)), "проверьте ключ, фильтр, вариант и показатель")
    groups = {a: {}, b: {}}

    def label(row, field):
        v = row[field]
        require(type(v) in (str, int, float) and str(v).strip(), f"некорректное поле {field}")
        return str(v)

    for row in records:
        variant = label(row, by)
        if variant not in groups or any(label(row, k) != v for k, v in where.items()):
            continue
        case = tuple(label(row, f) for f in key)
        require(case not in groups[variant], f"повтор {variant} {case}, уточните --key или --where")
        groups[variant][case] = finite(row[value])
    left, right = groups[a], groups[b]
    if unpaired := left.keys() ^ right.keys():
        raise ValueError(f"без пары {len(unpaired)}, например {min(unpaired)}")
    require(expect > 0 and len(left) == expect, f"пар {len(left)}, ожидалось {expect}")
    ordered = sorted(left)
    stats = differences([(left[k], right[k]) for k in ordered])
    # Give the caller a reproducible case to inspect, even when the average is small.
    for label, select in (("min_case", min), ("max_case", max)):
        k = select(ordered, key=lambda group: right[group] - left[group])
        stats[label] = {"key": dict(zip(key, k)), "a": left[k], "b": right[k]}
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--array", help="поле с массивом в JSON")
    parser.add_argument("--key", nargs="+", required=True, help="общие условия, например seed goal")
    parser.add_argument("--by", nargs=3, required=True, metavar=("FIELD", "A", "B"))
    parser.add_argument("--value", required=True, help="числовое поле, разность B − A")
    parser.add_argument("--where", action="append", default=[], metavar="FIELD=VALUE")
    parser.add_argument("--expect", type=int, required=True, help="сколько пар в плане")
    args = parser.parse_args()
    try:
        filters = unique(f.split("=", 1) for f in args.where)
        result = compare(rows(args.file, args.array), args.key, *args.by, args.value,
                         filters, args.expect)
        print(json.dumps(dict(by=args.by, key=args.key, value=args.value, where=filters,
                              **result), allow_nan=False, ensure_ascii=False))
    except (OSError, KeyError, TypeError, ValueError, csv.Error, OverflowError) as exc:
        sys.exit(f"Проверка остановлена · {exc}")


if __name__ == "__main__":
    main()
