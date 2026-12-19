"""Сверка архивов Устья. Читает данные, не запускает сборки и код из архивов."""

import argparse
import csv
import json
import struct
import sys
import zipfile
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import action
import assets
import build
import labs
import series

LABS = (labs.atlas, labs.combat, labs.world, labs.classes, labs.depth, labs.charts, labs.prologue)
BASE = [f.__name__ for f in LABS] + ["dara", "routes", "roads", "interface", "action", "candidate", "level"]
OPTIONAL = {"economy": "--qa", "movement": "--qa", "art": "--art", "sources": "--game", "release": "--exe"}


def jobs(root, qa=None, game=None, exe=None, art=None):
    project = root / "Action01/release-project"
    checks = {f.__name__: (f, root / f"u19-{f.__name__}/out/stage2") for f in LABS}
    checks.update(dara=(labs.dara, root), routes=(series.routes, root), roads=(series.roads, root),
                  interface=(assets.interface, root / "RPG01"),
                  action=(action.action, root / "Action01/qa/pass-01"),
                  candidate=(action.candidate, root / "Action01"),
                  level=(build.level, project / "level.bin"))
    if qa:
        checks["economy"] = (series.economy, qa / "Economy06/result")
        checks["movement"] = (series.movement, qa)
    if art:
        checks["art"] = (assets.art, art, root)
    if game:
        checks["sources"] = (build.sources, game, project)
    if exe:
        checks["release"] = (build.release, exe)
    return checks


def audit(checks):
    report = {}
    for name, (fun, *args) in checks.items():
        try:
            report[name] = {"ok": True, **fun(*args)}
        except (OSError, ValueError, LookupError, TypeError, ArithmeticError, csv.Error,
                struct.error, AttributeError, RecursionError, zipfile.BadZipFile) as exc:
            reason = f"нет файла {Path(exc.filename).name}" if isinstance(exc, FileNotFoundError) else str(exc)
            report[name] = {"ok": False, "error": reason}
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path, help="общая папка с u19-*, Route05, Layer02, RPG01 и Action01")
    cli.add_argument("--qa", type=Path, help="каталог с Economy06, Stress05-10000, Fix05-10000 и Auto05")
    cli.add_argument("--art", type=Path, help="каталог с Surface01 и Tripo02")
    cli.add_argument("--game", type=Path, help="исходники dolya-action/game")
    cli.add_argument("--exe", type=Path, help="выданный DolyaAction01.exe, только контрольная сумма")
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--only", nargs="+", choices=BASE + list(OPTIONAL), help="отдельные проверки")
    group.add_argument("--full", action="store_true", help="требовать все четыре дополнительных пути")
    cli.add_argument("--json", action="store_true", help="все показатели для обработки")
    args = cli.parse_args()
    checks = jobs(args.root, args.qa, args.game, args.exe, args.art)
    selected = args.only or (BASE + list(OPTIONAL) if args.full else list(checks))
    for label, option in OPTIONAL.items():
        if label in selected and label not in checks:
            cli.error(f"{label} требует {option}")
    report = audit({k: checks[k] for k in selected})
    failed = sum(not r["ok"] for r in report.values())
    skipped = [k for k in BASE + list(OPTIONAL) if k not in report]
    if args.json:
        print(json.dumps({"profile": "ustye-2026-12-19", "failed": failed, "skipped": skipped,
                          "results": report}, ensure_ascii=False, allow_nan=False, indent=2))
    else:
        for name, r in report.items():
            if not r["ok"]:
                print(f"ОШИБКА · {name} · {r['error']}")
            else:
                summary = " · ".join(f"{k}={v}" for k, v in r.items()
                                     if k != "ok" and not isinstance(v, (dict, list)))
                print(f"OK · {name} · {summary}")
        print(f"Пройдено {len(report) - failed} из {len(report)}. Проверялись архивы, без запуска игры.")
        if skipped:
            print("Вне проверки · " + ", ".join(skipped))
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
