"""Review one experiment locally. No tools, jobs or retries are launched."""

import argparse
import json
import math
import sys
from decimal import Decimal
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import check, digest, pairs, text

UNITS = ("seconds", "tokens", "usd")
MESSAGES = {
    "verify_status": "Сначала проверьте фактический статус операции. Не отправляйте её повторно.",
    "repair_measurement": "Сверьте условия, метрику и доказательства до продолжения.",
    "protect": "Нарушено обязательное условие. Отложите вариант и сохраните предыдущую опору.",
    "verified": "Цель и независимый контроль пройдены. Завершите серию и предъявите результат.",
    "confirm": "Порог достигнут. Нужен независимый контроль этой версии, без новой правки.",
    "regression": "Результат ухудшился. Сохраните лучший вариант и локализуйте причину.",
    "technical": "Проверьте технический сбой и наличие результата. Не считать отказ нулевой оценкой.",
    "change_method": "Не повторяйте прежний ход. Нужна другая гипотеза или проверка.",
    "review": "Три разных проверенных подхода без заметного выигрыша. Укажите исключённые причины и новый различающий тест.",
    "check_inputs": "Проверьте исходные условия и фактическое изменение фактора.",
    "progress": "Есть измеримый выигрыш. Следующая проба имеет смысл только для оставшегося ограничения.",
    "baseline": "Зафиксирована первая оценка. Сравните с контролем.",
    "blocked": "Основной показатель достиг порога, но обязательное условие остаётся открытым.",
}


def numeric(x):
    check(type(x) in (int, float) and math.isfinite(x), "Нужно конечное число")
    return x


def token(s):
    check(type(s) is str and len(s) <= 200 and s.isprintable(), "Нужна короткая метка")
    return text(s)


def costs(values):
    check(type(values) is dict and values.keys() <= set(UNITS), "Единицы затрат")
    for k, v in values.items():
        check(numeric(v) >= 0 and (k != "tokens" or type(v) is int), "Неверные затраты")
    return values


def evaluate(doc):
    check(
        type(doc) is dict
        and {"plan", "attempts"}
        <= doc.keys()
        <= {"plan", "attempts", "baseline", "next"},
        "Нужны plan и attempts",
    )
    plan = doc["plan"]
    check(
        type(plan) is dict
        and set(plan)
        == {
            "id",
            "metric",
            "direction",
            "target",
            "min_gain",
            "max_attempts",
            "limits",
        },
        "Схема plan",
    )
    name, metric = token(plan["id"]), token(plan["metric"])
    sign = {"max": 1, "min": -1}.get(plan["direction"])
    check(sign, "Направление max или min")
    gain = numeric(plan["min_gain"])
    target = numeric(plan["target"])
    limit = plan["max_attempts"]
    check(
        type(limit) is int and limit > 0 and gain > 0,
        "Нужен положительный предел и шаг",
    )
    limits = costs(plan["limits"])
    estimate = costs(doc.get("next", {}))
    rows = doc["attempts"]
    check(isinstance(rows, list) and rows, "Нет попыток")
    scores = {}
    best = anchor = confirmed = None
    flat = 0
    strategies = set()
    proof_ids = set()
    history = []
    blockers = []
    spent = {k: [] for k in UNITS}

    def delta(a, b):
        if a is None or b is None:
            return None
        return numeric(
            float(sign * (Decimal(str(scores[a])) - Decimal(str(scores[b]))))
        )

    if "baseline" in doc:
        control = doc["baseline"]
        check(
            isinstance(control, dict) and set(control) == {"score", "proof"},
            "Схема контроля",
        )
        scores[0] = numeric(control["score"])
        proof_ids.add(token(control["proof"]))
        best = anchor = 0
    for i, r in enumerate(rows, 1):
        check(
            isinstance(r, dict)
            and set(r)
            == {
                "n",
                "base",
                "strategy",
                "proof",
                "score",
                "gate",
                "verified",
                "blocker",
                "cost",
            },
            "Схема попытки",
        )
        check(
            type(r["n"]) is int and r["n"] == i,
            "Пропуск, повтор или неверный порядок попыток",
        )
        base = r["base"]
        check(
            (base is None and not scores) or (type(base) is int and base in scores),
            "Нет измеренной основы",
        )
        strategy = token(r["strategy"]).casefold()
        proof = token(r["proof"])
        check(proof not in proof_ids, "Повтор уже оценённого результата")
        proof_ids.add(proof)
        gate = r["gate"]
        check(
            gate in ("pass", "open", "unsafe", "invalid", "pending", "error")
            and type(r["verified"]) is bool,
            "Статус проверки",
        )
        check(
            gate != "pending" or i == len(rows),
            "Незавершённая операция перед новой попыткой",
        )
        expenses = costs(r["cost"])
        for k, v in expenses.items():
            spent[k].append(v)
        measured = gate in ("pass", "open", "unsafe")
        check(
            measured == (r["score"] is not None),
            "Для непроверенного исхода оценка должна быть null",
        )
        blocker = r["blocker"]
        if blocker is not None:
            token(blocker)
        check(gate == "pass" or blocker is not None, "Укажите ограничение")
        check(gate != "pass" or blocker is None, "Открытое ограничение при pass")
        check(
            not r["verified"] or gate == "pass", "Нельзя подтвердить непрошедшую версию"
        )
        previous = best
        if measured:
            scores[i] = numeric(r["score"])
        local = delta(i, base) if measured else None
        if not measured:
            reason = {
                "pending": "verify_status",
                "invalid": "repair_measurement",
                "error": "technical",
            }[gate]
        elif gate == "unsafe":
            reason = "protect"
        else:
            improved = anchor is None or delta(i, anchor) >= gain
            if improved:
                anchor = i
                flat = 0
                strategies.clear()
            else:
                flat += 1
                strategies.add(strategy)
            if best is None or delta(i, best) > 0:
                best = i
            met = sign * (scores[i] - target) >= 0
            if previous is not None and delta(i, previous) <= -gain:
                reason = "regression"
            elif met and gate == "pass":
                reason = "verified" if r["verified"] else "confirm"
                if r["verified"] and (confirmed is None or delta(i, confirmed) > 0):
                    confirmed = i
            elif met:
                reason = "blocked"
            elif previous is None:
                reason = "baseline"
            elif improved:
                reason = "progress"
            else:
                reason = "check_inputs"
        blockers.append(blocker)
        repeated = bool(blocker and len(blockers) > 1 and blocker == blockers[-2])
        if reason in ("check_inputs", "progress", "blocked", "baseline", "technical"):
            if len(strategies) >= 3:
                reason = "review"
            elif flat >= 2 or (repeated and reason == "technical"):
                reason = "change_method"
        history.append(
            {
                "n": i,
                "base": base,
                "score": r["score"],
                "gate": gate,
                "strategy": r["strategy"],
                "cost": expenses,
                "proof": proof,
                "verified": r["verified"],
                "local_gain": local,
                "best": best,
                "issue": blocker,
                "signal": reason,
                "flat": flat,
                "distinct_stalled": len(strategies),
            }
        )
    count = len(rows)
    if confirmed is not None and confirmed < count:
        stops_after_success = [
            "Есть подтверждённая версия. Сверьте основание продолжения."
        ]
    else:
        stops_after_success = []

    def total(v):
        return sum((Decimal(str(x)) for x in v), Decimal(0))

    totals = {
        k: numeric(float(total(v))) if k != "tokens" else sum(v)
        for k, v in spent.items()
        if len(v) == count
    }
    beyond = (
        {
            k: float(total(spent[k][best:])) if k != "tokens" else sum(spent[k][best:])
            for k in totals
        }
        if best is not None
        else None
    )
    missing = [k for k in UNITS if k not in totals]
    stops = stops_after_success
    if count >= limit:
        stops.append(
            "Достигнут предел попыток" if count == limit else "Превышен предел попыток"
        )
    for k, cap in limits.items():
        if k not in totals:
            stops.append("Нет полного учёта " + k)
        elif total(spent[k]) >= Decimal(str(cap)):
            stops.append("Предел исчерпан · " + k)
        elif k not in estimate:
            stops.append("Нет оценки следующего шага · " + k)
        elif total(spent[k]) + Decimal(str(estimate[k])) > Decimal(str(cap)):
            stops.append("Следующий шаг выходит за остаток · " + k)
    first = 1 if 1 in scores and rows[0]["gate"] != "unsafe" else None
    last = count if count in scores else None
    code = history[-1]["signal"]
    origin = 0 if 0 in scores else first
    efficiency = {}
    if origin is not None and best is not None and best > origin:
        for k in totals:
            expense = total(spent[k][origin:best])
            if expense > 0:
                efficiency[k] = numeric(
                    float(Decimal(str(delta(best, origin))) / expense)
                )
    next_action = (
        "stop"
        if stops or code == "verified"
        else "consider"
        if code in ("progress", "baseline")
        else "hold"
    )
    return {
        "id": name,
        "metric": metric,
        "target": target,
        "direction": plan["direction"],
        "baseline_score": scores.get(0),
        "attempts": count,
        "first_score": rows[0]["score"],
        "last_score": rows[-1]["score"],
        "best_candidate": best,
        "best_score": scores.get(best),
        "confirmed": confirmed,
        "best_vs_baseline": delta(best, 0 if 0 in scores else None),
        "best_vs_first": delta(best, first),
        "last_vs_best": delta(last, best) if rows[-1]["gate"] != "unsafe" else None,
        "measured_cost": totals,
        "cost_after_best": beyond,
        "missing_cost": missing,
        "limits": stops,
        "signal": code,
        "next_action": next_action,
        "gain_per_unit_to_best": efficiency,
        "recommendation": MESSAGES[code],
        "history": history,
        "review_only": True,
    }


def page(path, state):
    check(path.suffix.lower() == ".html", "Для отчёта нужен новый файл HTML")
    raw = json.dumps(
        dict(state, messages=MESSAGES), ensure_ascii=False, allow_nan=False
    ).replace("<", "\\u003c")
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    with path.open("x", encoding="utf-8") as output:
        output.write(template.replace("/*DATA*/", raw))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--html", type=Path)
    a = parser.parse_args()
    version = digest(a.file)
    r = evaluate(pairs.read(a.file))
    check(version == digest(a.file), "Изменился исходник")
    if a.html:
        page(a.html, {"records": [r]})
    if a.json:
        print(
            json.dumps(
                dict(r, sha256=version), ensure_ascii=False, indent=2, allow_nan=False
            )
        )
    else:
        print(r["id"], "·", r["metric"], "· попыток", r["attempts"])
        print(
            "Первая, лучшая по метрике, последняя —",
            r["first_score"],
            r["best_score"],
            r["last_score"],
        )
        print(
            "Лучший кандидат —",
            r["best_candidate"],
            "· подтверждённая версия —",
            r["confirmed"],
        )
        print("Затраты с полным учётом —", r["measured_cost"] or "неизвестны")
        print(r["recommendation"])
        for msg in r["limits"]:
            print("Не начинать новую попытку ·", msg)
    return 0 if r["signal"] == "verified" else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as err:
        print("Не удалось оценить серию.", err, file=sys.stderr)
        sys.exit(2)
