"""Local, opt-in field evidence for a skipped or partial Motion01 check."""

import argparse
import hashlib
import json
import re
import sys
from itertools import combinations
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from stage import LAB, inside, label, require

ROOT = Path(__file__).resolve().parents[4]
LOG = LAB / "choices"
REASONS = (
    "body",
    "clip",
    "version",
    "format",
    "visibility",
    "missing",
    "simpler",
    "other",
)
METHODS = ("godot", "blender", "geometry", "video", "workshop", "other", "none")


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def source(root, name):
    require(
        re.fullmatch(r"polyana/(?:ustye|anna/c1)/(?:[\w-]+/)*[\w.-]+\.md", name)
        is not None,
        "Нужен первичный Markdown-отчёт проекта",
    )
    require(
        not set(Path(name).parts) & {"archive", "motion01"}, "Нужен первичный отчёт"
    )
    f = inside(root, name)
    require(f.is_file() and f.stat().st_size <= 2 * 1024 * 1024, "Отчёт недоступен")
    return [
        sha(s.strip())
        if len(s.strip()) >= 15 and not s.lstrip().startswith("#")
        else None
        for s in f.read_text(encoding="utf-8-sig").splitlines()
    ]


def validate(row):
    label(row["case"])
    require(
        row["reason"] in REASONS
        and row["method"] in METHODS
        and row["use"] in ("skip", "partial")
        and row["result"] in ("checked", "limited"),
        "Неверные категории",
    )
    require(row["method"] != "none" or row["result"] == "limited", "Нет проверки")
    require(re.fullmatch("[0-9a-f]{64}", row["quote"]) is not None, "Неверная привязка")


def key(row):
    return sha(json.dumps([row["source"], row["quote"]], ensure_ascii=False))


def add(root, folder, case, ref, use, reason, method, result):
    name, _, line = ref.rpartition(":")
    lines = source(root, name)
    require(
        line.isascii() and line.isdigit() and 1 <= int(line) <= len(lines), "Нет строки"
    )
    quote = lines[int(line) - 1]
    require(quote and lines.count(quote) == 1, "Нужна уникальная строка результата")
    row = {
        "case": case,
        "source": name,
        "quote": quote,
        "use": use,
        "reason": reason,
        "method": method,
        "result": result,
    }
    validate(row)
    dest = inside(folder, key(row) + ".json")
    folder.mkdir(parents=True, exist_ok=True)
    try:
        with dest.open("x", encoding="utf-8") as f:
            json.dump(row, f, ensure_ascii=False, indent=2)
    except FileExistsError:
        require(
            json.loads(dest.read_bytes()) == row,
            "Это основание уже зарегистрировано с другой оценкой",
        )
        return "Повтор пропущен"
    return "Сохранено локально"


def report(root, folder):
    active, warnings = [], []
    for f in sorted(folder.glob("*.json")):
        try:
            row = json.loads(inside(folder, f.name).read_bytes())
            validate(row)
            require(key(row) == f.stem, "Имя записи")
            lines = source(root, row["source"])
            require(lines.count(row["quote"]) == 1, "Нужна пересверка")
            active.append(dict(row, line=lines.index(row["quote"]) + 1))
        except (ValueError, TypeError, KeyError, OSError, AttributeError, RuntimeError):
            warnings.append(f.stem[:12])
    pairs = set()
    for a, b in combinations(active, 2):
        if a["reason"] == b["reason"] and all(
            a[k].casefold() != b[k].casefold() for k in ("case", "source", "quote")
        ):
            pairs.add(a["reason"])
    return {"records": active, "review": sorted(pairs), "stale": warnings}


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    sub = cli.add_subparsers(dest="action", required=True)
    sub.add_parser("summary")
    cmd = sub.add_parser("add")
    cmd.add_argument("case")
    cmd.add_argument("source")
    cmd.add_argument("use", choices=["skip", "partial"])
    cmd.add_argument("reason", choices=REASONS)
    cmd.add_argument("method", choices=METHODS)
    cmd.add_argument("result", choices=["checked", "limited"])
    a = cli.parse_args()
    try:
        if a.action == "add":
            status = add(
                ROOT, LOG, a.case, a.source, a.use, a.reason, a.method, a.result
            )
            print(status)
            if status == "Сохранено локально":
                try:
                    import runpy

                    stats = runpy.run_path(ROOT / "polyana/tools/lab-stats/stats.py")
                    stats["start"]("choice")(a.source, a.use, a.reason, a.method)
                except Exception:  # noqa: BLE001 - optional local observer
                    print("lab-stats: журнал недоступен", file=sys.stderr)
                try:
                    import runpy

                    observer = runpy.run_path(ROOT / "polyana/tools/lab-stats/router.py")
                    observer["finish"]("motion", a.case, a.source, a.use, a.method,
                                       a.result, a.reason, optional=True)
                except Exception:  # noqa: BLE001 - never block an independent choice
                    print("Теневое сопоставление недоступно", file=sys.stderr)
        else:
            print(json.dumps(report(ROOT, LOG), ensure_ascii=False, indent=2))
    except (OSError, ValueError, RuntimeError) as e:
        sys.exit(str(e))
