"""Shadow review. The only event writer is the existing Anna C1 adapter."""

import argparse
import itertools
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import learn as L
from similarity import Matcher, dice, flags, top

ROOT = L.ROOT
OUT = Path("outputs/experience-shadow")
CONFIG = Path(__file__).with_name("catalog.json")
PILOT = "anna-c1"
VERDICTS = {"reject": "отклонено", "defer": "отложено", "trial": "к испытанию"}
FIELDS = ("version", "object", "goal", "text", "condition", "method", "criterion")
SEMANTIC_MIN = 0.860853  # Lower bound on useful training pairs in the pilot.
LEX_MIN = 0.35  # Conservative fallback for triage only.


def index_document(raw):
    """Return current file hash and unique line positions. Zero marks duplicates."""
    positions = {}
    for number, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        text = line.strip()
        if text:
            fingerprint = L.digest(text.encode("utf-8"))
            positions[fingerprint] = 0 if fingerprint in positions else number
    return L.digest(raw), positions


def catalog(root, scope, config):
    """Filter by object before reading or scoring any evidence."""
    if scope not in config["objects"]:
        raise ValueError("Неизвестный объект в этом проекте")
    spec = config["objects"][scope]
    cards, warnings, documents = {}, [], {}
    for key, card in spec["cards"].items():
        try:
            if card["object"] != spec["label"] or card["evidence"] not in (
                "измерение",
                "протокол",
            ):
                raise ValueError()
            if card["polarity"] not in ("да", "нет") or not all(
                isinstance(card[k], str) and card[k].strip() for k in (*FIELDS, "run")
            ):
                raise ValueError()
            name, _, line = card["source"].rpartition(":")
            if not re.fullmatch(r"(?:[\w.-]+/)*[\w.-]+\.md", name) or not re.fullmatch(
                r"[1-9]\d{0,5}", line
            ):
                raise ValueError()
            if Path(name).parent.as_posix() not in spec["folders"]:
                raise ValueError()
            if not all(
                re.fullmatch("[0-9a-f]{64}", card[k]) for k in ("sha256", "line_sha256")
            ):
                raise ValueError()
            if name not in documents:
                documents[name] = index_document(L.read(L.safe(root, name)))
            current_hash, positions = documents[name]
            number = positions.get(card["line_sha256"])
            if not number:
                issue = (
                    "фрагмент повторяется"
                    if number == 0
                    else "фрагмент изменён или удалён"
                )
                warnings.append(f"Пропущена карточка {scope}/{key}. В {name} {issue}.")
                continue
            if current_hash == card["sha256"] and number != int(line):
                raise ValueError("Номер строки расходится с проверенной версией")
            cards[key] = dict(
                card,
                source=f"{name}:{number}",
                sha256=current_hash,
                key=scope + "/" + key,
                description=" ".join(card[k] for k in FIELDS),
            )
        except (ValueError, KeyError, TypeError, OSError, IndexError, RuntimeError):
            warnings.append(
                f"Пропущена карточка {scope}/{key}. Перепроверьте источник и версию."
            )
    return cards, warnings


def compare(root, keys, config):
    selected = []
    for key in keys:
        scope, _, short = key.partition("/")
        rows, _ = catalog(root, scope, config)
        if short not in rows:
            raise ValueError("Карточка недоступна или требует повторной сверки")
        selected.append(rows[short])
    a, b = selected
    diff = [
        k
        for k in (
            "goal",
            "object",
            "version",
            "condition",
            "method",
            "criterion",
            "polarity",
            "evidence",
        )
        if a[k] != b[k]
    ]
    if "goal" in diff:
        result = "Разные цели."
    elif set(diff) & {"object", "version", "condition"}:
        result = "Общая цель. Способ и критерий требуют отдельной проверки на новом объекте или версии."
    elif "polarity" in diff:
        result = "Противоречие. Сверьте первичные доказательства."
    elif diff:
        result = "Недостаточно оснований считать проверки равными."
    else:
        result = "Совпадает описание проверки. Независимость результатов нужно подтвердить отдельно."
    if a["run"].casefold() == b["run"].casefold() or a["sha256"] == b["sha256"]:
        result += " Совпадает опыт или документ. Независимый повтор не засчитан."
    return {
        "result": result,
        "different": diff,
        "sources": selected,
        "review_only": True,
    }


def body(row):
    return " ".join(row[k] for k in ("problem", "fix", "check"))


def find(root, scope, query, config, matcher):
    if not query.strip() or len(query) > 1000:
        raise ValueError("Нужен короткий запрос")
    cards, warnings = catalog(root, scope, config)
    items = list(cards.values())
    if scope == PILOT:
        rows, problems = L.extract(root)
        warnings.extend(problems)
        sources = {c["source"] for c in items}
        for row in rows:
            if row["source"] not in sources:
                items.append(
                    {
                        "key": scope + "/journal/" + row["run"],
                        "source": row["source"],
                        "version": row["run"],
                        "text": body(row),
                        "description": body(row),
                    }
                )
    hits = top(query, items, matcher)
    if matcher.warning:
        warnings.append(matcher.warning)
    return {
        "project": config["project"],
        "scope": scope,
        "review_only": True,
        "warnings": warnings,
        "hits": hits,
    }


def relations(rows, matcher, project):
    """Free text can only put a pair on a reading list."""
    for a, b in itertools.combinations(
        sorted(rows, key=lambda x: (x["source"], x["run"])), 2
    ):
        if any(
            a[k].casefold() == b[k].casefold()
            for k in ("run", "source_hash", "quote_hash")
        ):
            continue
        if a["rule"] and (a["topic"], a["rule"]) == (b["topic"], b["rule"]):
            continue  # Covered by the exact proposal path, including past trial failures.
        x, y = body(a), body(b)
        sem, lex = matcher.score(x, y), round(dice(x, y), 6)
        if (sem is None or sem < SEMANTIC_MIN) and lex < LEX_MIN:
            continue
        alerts = flags(x, y)
        if a["rule"] and b["rule"]:
            alerts += flags(a["rule"], b["rule"])
        yield {
            "id": L.digest(L.encode([project, PILOT, a, b]))[:16],
            "semantic": sem,
            "lexical": lex,
            "sources": [a["source"], b["source"]],
            "problems": [a["problem"], b["problem"]],
            "flags": sorted(set(alerts)),
        }


def previous(root, pair_id):
    path = L.safe(root, OUT / "decisions" / (pair_id + ".json"))
    if not path.exists():
        return None
    d = json.loads(L.read(path).decode("utf-8"))
    if (
        not isinstance(d, dict)
        or d.get("id") != pair_id
        or d.get("action") not in VERDICTS
        or not isinstance(d.get("reason"), str)
        or not L.clean(d["reason"])
    ):
        raise ValueError("Неверная запись решения")
    return d


def review(root, config, matcher):
    data = L.build(root)
    cards, warnings = catalog(root, PILOT, config)
    data["warnings"].extend(warnings)
    data.update(
        project=config["project"], scope=PILOT, review_only=True, references=len(cards)
    )
    pairs = list(relations(data["records"], matcher, config["project"]))
    for p in pairs:
        p["decision"] = previous(root, p["id"])
    data["pairs"] = sorted(
        pairs, key=lambda p: (bool(p["decision"]), -(p["semantic"] or 0), -p["lexical"])
    )
    if matcher.warning:
        data["warnings"].append(matcher.warning)
    data["search"] = "только текст" if matcher.model is None else "локальная E5 и текст"
    return data


def link(source):
    path, line = source.rsplit(":", 1)
    return f"[{Path(path).name} · {line}](../../{quote(path)}#L{line})"


def render(data):
    pairs, proposals, rows = data["pairs"], data["proposals"], data["records"]
    pending = sum(p["decision"] is None for p in pairs)
    lines = [
        "# Сенешаль · Анна C1",
        "",
        "Теневой режим. Снимок для проверки. Изменения скиллов и перенос в другие проекты отключены.",
        "",
        f"Наблюдений **{len(rows)}** · предложений **{len(proposals)}** · аналогий без разбора **{pending}**",
        "",
        f"Поиск — {data['search']}. Технических карточек для справки — {data['references']}.",
        "",
        "[Как читать отчёт и обновлять данные](../../polyana/codex-skills/experience/SHADOW.md)",
        "",
    ]
    lines += [f"- Внимание. {s}" for s in data["warnings"]]
    lines += ["", "## Предложения по скиллам", ""]
    if not proposals:
        lines += ["Пока нет предложений.", ""]
    for item in proposals:
        lines += [
            f"### {item['status'].capitalize()} · {Path(item['path']).name}",
            "",
            "> " + item["rule"],
            "",
            " · ".join(map(link, item["evidence"])),
            "",
            f"Проверка `{item['id'][:16]}`",
            "",
        ]
    lines += [
        "## Похожие случаи",
        "",
        "Сходство определяет порядок чтения. У каждой пары сверьте цель, версию, действие и критерий успеха.",
        "",
    ]
    if not pairs:
        lines += ["Нет отдельных пар для разбора.", ""]
    for p in pairs:
        d = p["decision"]
        status = VERDICTS[d["action"]] if d else "требует разбора"
        lines += [f"### {status.capitalize()} · `{p['id']}`", ""]
        for src, problem in zip(p["sources"], p["problems"], strict=True):
            lines += [f"- {link(src)} — {problem}"]
        if p["flags"]:
            lines += ["", "Сигналы для проверки", "", *["- " + s for s in p["flags"]]]
        if d:
            lines += ["", "Основание — " + d["reason"]]
        lines += [""]
    lines += ["## Журнал", ""]
    for row in rows:
        lines += [f"### {row['run']} · {link(row['source'])}", "", body(row), ""]
    return "\n".join(lines)


def refresh(root, config, matcher, verdict=None):
    L.safe(root, OUT).mkdir(parents=True, exist_ok=True)
    with L.lock(L.safe(root, OUT / ".lock")):
        if matcher.model is None and L.safe(root, OUT / "review.json").exists():
            old = json.loads(L.safe(root, OUT / "review.json").read_bytes())
            if old.get("search") != "только текст":
                raise ValueError(
                    "Локальная E5 недоступна. Снимок не обновлён. Используйте окружение из SHADOW.md."
                )
        data = review(root, config, matcher)
        if verdict:
            pid, action, reason = verdict
            if action not in VERDICTS or not re.fullmatch("[0-9a-f]{16}", pid):
                raise ValueError("Неверный номер пары или действие")
            pair = next((p for p in data["pairs"] if p["id"] == pid), None)
            if pair is None:
                raise ValueError("Пара отсутствует или устарела")
            decision = {
                "id": pid,
                "action": action,
                "reason": L.clean(reason.strip()),
                "sources": pair["sources"],
            }
            if (
                pair["decision"]
                and pair["decision"] != decision
                and pair["decision"]["action"] != "defer"
            ):
                raise ValueError("Решение уже зафиксировано. Проверьте историю.")
            L.safe(root, OUT / "decisions").mkdir(exist_ok=True)
            L.write_once_changed(
                L.safe(root, OUT / "decisions" / (pid + ".json")), L.encode(decision)
            )
            data = review(root, config, matcher)
        raw = L.encode(data)
        history = OUT / "history" / L.digest(raw)
        L.safe(root, history).mkdir(parents=True, exist_ok=True)
        L.write_once_changed(L.safe(root, history / "review.json"), raw)
        L.write_once_changed(L.safe(root, OUT / "review.json"), raw)
        L.write_once_changed(L.safe(root, OUT / "REVIEW.md"), render(data).encode())
        return data


def main():
    parser = argparse.ArgumentParser(
        description="Сенешаль. Локальная сверка технического опыта."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    for action in ("review", "refresh", "record"):
        sub.add_parser(action)
    lookup = sub.add_parser("find")
    lookup.add_argument("scope")
    lookup.add_argument("query")
    sub.add_parser("compare").add_argument("keys", nargs=2)
    decision = sub.add_parser("verdict")
    decision.add_argument("pair")
    decision.add_argument("action", choices=VERDICTS)
    decision.add_argument("reason")
    args = parser.parse_args()
    if not Path.cwd().resolve().is_relative_to(ROOT):
        raise ValueError("Запускайте из этой рабочей копии проекта")
    config = json.loads(L.read(CONFIG).decode("utf-8-sig"))
    if config["project"] != "seneshal" or config["objects"][PILOT]["folders"] != [
        L.REPORTS.as_posix()
    ]:
        raise ValueError("Проверьте привязку проекта и журнала")
    if args.cmd == "compare":
        print(L.encode(compare(ROOT, args.keys, config)).decode())
        return 0
    if args.cmd == "record":
        raw = sys.stdin.buffer.read(16385)
        if len(raw) > 16384:
            raise ValueError("Слишком длинная запись")
        L.record(ROOT, raw.decode("utf-8-sig"))
        print("Запись передана в журнал Анны C1.", file=sys.stderr)
    matcher = Matcher(ROOT)
    if args.cmd == "find":
        data = find(ROOT, args.scope, args.query, config, matcher)
        print(L.encode(data).decode())
    elif args.cmd == "review":
        data = review(ROOT, config, matcher)
        print(render(data))
    else:
        verdict = (
            (args.pair, args.action, args.reason) if args.cmd == "verdict" else None
        )
        data = refresh(ROOT, config, matcher, verdict)
        print(
            OUT / "REVIEW.md",
            "· наблюдений",
            len(data["records"]),
            "· предложений",
            len(data["proposals"]),
            "· аналогий без разбора",
            sum(not p["decision"] for p in data["pairs"]),
        )
        for msg in data["warnings"]:
            print(msg, file=sys.stderr)
    return int(bool(data["warnings"]))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, RuntimeError, TypeError, KeyError) as exc:
        print("Сверка остановлена.", exc, file=sys.stderr)
        sys.exit(2)
