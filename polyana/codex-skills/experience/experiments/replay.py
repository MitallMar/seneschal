"""Re-evaluate saved Gear02 grades and Cavern05 measurements without re-running either job."""

import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import attempts as A
from compare import check, digest, pairs

HERE = Path(__file__).resolve().parent
GEAR = HERE.parents[2] / "comfy/klein_mv/gear02"


def grade(s):
    check(len(s) == 4 and set(s) <= set("PXU"), "Метки FLBR")
    return s.count("P")


def replay():
    scores = pairs.read(GEAR / "scores.json")
    control = pairs.read(GEAR / "control.json")
    records = []
    check(scores["items"].keys() == control.keys(), "Не совпадают комплекты")
    for item, t in scores["items"].items():
        c = control[item]
        check(
            t["codex"] == c["best"] and not c["accepted"] and not t["accepted"],
            "Источник изменился",
        )
        check(
            [r["grade"] for r in t["versions"]] == c["grade"] and len(c["grade"]) == 3,
            "Изменены оценки",
        )
        plan = {
            "id": item,
            "metric": "Число подтверждённых признаков из четырёх",
            "direction": "max",
            "target": 4,
            "min_gain": 1,
            "max_attempts": 3,
            "limits": {},
        }
        original = {"score": grade(t["baseline"]), "proof": item + "-0"}
        attempts = []
        for r in t["versions"]:
            n = r["n"]
            check(0 <= r["source"] < n, "Неверный родитель")
            attempts.append(
                {
                    "n": n,
                    "base": r["source"],
                    "strategy": r["front"] + " + " + r["method"],
                    "proof": item + "-" + str(n),
                    "score": grade(r["grade"]),
                    "gate": "open",
                    "verified": False,
                    "blocker": "Комплект не принят",
                    "cost": {"seconds": r["seconds"]},
                }
            )
        result = A.evaluate({"plan": plan, "baseline": original, "attempts": attempts})
        result.update(
            grades=[t["baseline"], *c["grade"]],
            chosen=c["best"],
            selected_score=grade(([t["baseline"]] + c["grade"])[c["best"]]),
        )
        records.append(result)
    time_by_step = [
        round(sum(t["versions"][n]["seconds"] for t in scores["items"].values()), 3)
        for n in range(3)
    ]
    trajectory = [sum(grade(r["grades"][i]) for r in records) for i in range(4)]
    check(
        len(records) == 7
        and trajectory[0] == 8
        and sum(r["selected_score"] for r in records) == 16,
        "Проверить арифметику",
    )
    usage = scores["usage"]
    check(
        usage["tokens"] == usage["fresh"] + usage["cache"] + usage["output"],
        "Учёт токенов",
    )
    alerted = [r for r in records if r["history"][1]["signal"] == "change_method"]
    return {
        "records": records,
        "trajectory": trajectory,
        "seconds": time_by_step,
        "tokens": usage["tokens"],
        "jobs": scores["jobs"],
        "after_two": {
            "cases": [r["id"] for r in alerted],
            "third_selected": [r["id"] for r in alerted if r["chosen"] == 3],
            "third_generation_seconds": round(
                sum(
                    scores["items"][r["id"]]["versions"][2]["seconds"] for r in alerted
                ),
                3,
            ),
        },
        "files": {f: digest(GEAR / f) for f in ("scores.json", "control.json")},
        "cavern": A.evaluate(pairs.read(HERE / "cavern05.json")),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--json", action="store_true")
    cli.add_argument("--html", type=Path)
    a = cli.parse_args()
    res = replay()
    if a.html:
        A.page(a.html, res)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2, allow_nan=False))
    else:
        print(
            "Gear02 · число P по шагам",
            res["trajectory"],
            "· секунды генерации",
            res["seconds"],
        )
        for r in res["records"]:
            print(
                r["id"],
                *r["grades"],
                "· сигналы",
                *[v["signal"] for v in r["history"]],
                "· выбор",
                r["chosen"],
            )
        print("Cavern05", res["cavern"]["signal"], res["cavern"]["best_vs_baseline"])
        print("После двух попыток", res["after_two"])
