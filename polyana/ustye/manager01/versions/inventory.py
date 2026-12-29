"""Собрать местный перечень инструментов с историей проверок. Без сети и установок."""
import argparse
from datetime import date
from html import escape
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check
from tool_paths import BOOK, read, require, validate

FIELDS = {"date", "name", "version", "purpose", "test", "result", "decision", "why", "return", "source"}
DECISIONS = {"Нашли", "Испытали", "Применили", "Отложили", "Отказ"}


def history(entries):
    require(isinstance(entries, list), "ожидался журнал")
    seen = set()
    for entry in entries:
        require(isinstance(entry, dict) and set(entry) == FIELDS and
                all(isinstance(s, str) and s.strip() for s in entry.values()), "неполная запись")
        date.fromisoformat(entry["date"])
        require(entry["decision"] in DECISIONS, "неизвестное решение")
        key = tuple(entry[field] for field in ("date", "name", "version", "test"))
        require(key not in seen, "повтор испытания")
        seen.add(key)
        source = (HERE.parents[1] / entry["source"]).resolve()
        require(source.is_relative_to(HERE.parents[2]) and source.is_file(), "проверьте основание")
    return sorted(reversed(entries), key=lambda e: e["date"], reverse=True)


def inventory():
    profiles = validate(read(BOOK))
    rows = {}
    for name, project, channel, base, note in check.project_rows(profiles):
        mode = "Сверять"
        if project in check.SEPARATE:
            mode = "Отдельный обзор"
        elif profiles.get(name, {}).get("updates") == "standalone":
            mode = "После испытаний"
        row = dict(name=name, project=project, channel=channel, baseline=base, source=note,
                   mode=mode, history=[])
        if name in profiles:
            p = profiles[name]
            row.update(current=p["current"], previous=p["previous"], pins=p["pins"])
        rows[name] = row
    for event in history(read(HERE / "journal.json")):
        name = event["name"]
        if name not in rows:
            rows[name] = dict(name=name, baseline=event["version"], source=event["source"],
                              mode="Сверять вручную", history=[])
        rows[name]["history"].append(event)
    return sorted(rows.values(), key=lambda r: ("current" not in r, not r["history"], r["name"].casefold()))


def render(rows):
    template = (HERE / "inventory.html").read_text("utf-8")
    items = []
    for row in rows:
        mode = row["mode"]
        events = row["history"]
        recent = events[0]["decision"] if events else "Нет записи"
        value = row.get("current", row["baseline"])
        version = value[:12] if len(value) in (40, 64) else value
        kind = "Файл весов" if row.get("channel", "").startswith("weight:") else "Компонент"
        source = row.get("project", "По отчёту")
        about = row.get("source") or "Первая сверка в versions/README.md"
        text = [f'<details data-mode="{escape(mode)}" data-kind="{kind}" data-history="{int(bool(events))}">',
                '<summary><span><b>' + escape(row["name"]) + '</b><small>' + escape(source) + '</small></span>',
                f'<code title="{escape(value)}">{escape(version)}</code><span>{escape(mode)}</span>',
                f'<span class="decision">{escape(recent)}</span></summary><section>',
                f'<p>Основание · {escape(about)}</p>']
        if "current" in row:
            labels = {"legacy": "старые сценарии", "di": "DI", "dt": "DT"}
            pins = " · ".join(f"{labels.get(k, k)} {v}" for k, v in row["pins"].items())
            text.append(f'<p>Рабочая {escape(value)} · откат {escape(row["previous"] or "—")} · {escape(pins)}</p>')
        if len(value) in (40, 64):
            text.append(f'<p><code>{escape(value)}</code></p>')
        for raw in events:
            e = {k: escape(v) for k, v in raw.items()}
            text.append(f"""<article><small>{e['date']} · {e['version']} · {e['decision']}</small>
<h2>{e['purpose']}</h2><p>{e['test']} {e['result']}</p>
<p><strong>Решение</strong> {e['why']}</p><p><strong>Когда вернуться</strong> {e['return']}</p>
<small>{e['source']}</small></article>""")
        text.append("</section></details>")
        items.append("".join(text))
    return template.replace("@COUNT@", str(len(rows))).replace(
        "@EVENTS@", str(sum(len(r["history"]) for r in rows))).replace("@ROWS@", "\n".join(items))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--html", type=Path, help="новый локальный файл")
    cli.add_argument("--json", action="store_true")
    args = cli.parse_args()
    rows = inventory()
    if args.html:
        with args.html.open("x", encoding="utf-8") as output:
            output.write(render(rows))
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        print(f"Позиций {len(rows)}, записей журнала {sum(len(r['history']) for r in rows)}.")
