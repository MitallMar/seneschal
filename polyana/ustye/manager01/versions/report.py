"""Автономная таблица по результатам check.py. Данные и выгрузка остаются локально."""
import argparse
from collections import Counter
import html
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check

PAGE = """<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Устье · Версии инструментов</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#101419;color:#eff4fa;font:16px/1.5 "Segoe UI",sans-serif}
main{max-width:1220px;margin:auto;padding:30px 24px}h1{font-size:clamp(24px,4vw,36px);margin:8px 0}
p,small,th{color:#b4c3ce}p{margin:6px 0 16px;max-width:950px}small{display:block;font-size:13px}
nav{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0 14px}
input,button{background:#1b222a;color:inherit;font:inherit;border:1px solid #41505c;border-radius:7px;padding:8px 11px}
input{width:min(100%,410px);margin-right:12px}button{cursor:pointer}button[aria-pressed=true]{color:#102324;background:#85e0bc}
table{width:100%;margin-top:16px;border-collapse:collapse;text-align:left;table-layout:fixed}td,th{border-bottom:1px solid #35424c;padding:12px 8px;overflow-wrap:anywhere}
th{font-size:14px;font-weight:500}th:first-child{width:34%}td:last-child{color:#ffd69b}tr[data-type=same] td:last-child{color:#85e0bc}
a{color:inherit;text-decoration-color:#547e82;text-underline-offset:4px}a:hover{color:#85e0bc}
code{font:14px Consolas,monospace}output{color:#b4c3ce}
@media(max-width:710px){main{padding:18px 14px}thead{display:none}table,tbody,td{display:block}
tr{display:grid;grid-template-columns:1fr 1fr;border-top:1px solid #3b4954;padding:10px 0}
td{padding:5px;border:none;min-width:0}td:first-child,td:last-child{grid-column:span 2}
td[data-label]:before{display:block;content:attr(data-label);font-size:12px;color:#b4c3ce}button{font-size:14px}input{margin-bottom:8px}}
[hidden]{display:none!important}
</style><main><small>УСТЬЕ &nbsp; / &nbsp; УПРАВЛЯЮЩИЙ &nbsp; / &nbsp; @DATE@</small>
<h1>Версии инструментов</h1>
<p>Сравнение с проверенными версиями и местными описями. Одна строка — один компонент или файл весов.
Версия в проекте может быть закреплена для совместимости. Изменения в ветках требуют отдельной оценки.</p>
<nav>@FILTERS@</nav><input type="search" placeholder="Поиск по названию или источнику" aria-label="Поиск"><output></output>
<table><thead><tr><th>Название и источник</th><th>Наша версия</th><th>У источника</th><th>Результат</th></tr></thead>
<tbody>@ROWS@</tbody></table>
<p>Срез на указанную дату. Повторный запуск, скачивание и обновление из отчёта не выполняются.
Для весов показано начало SHA-256, для кода — начало номера ревизии. Полные значения доступны при наведении.</p>
</main><script>
const query=document.querySelector('input'), buttons=[...document.querySelectorAll('button')],
rows=[...document.querySelectorAll('tbody tr')];let active='all';
function show(){let n=0;
 for(const b of buttons)b.setAttribute('aria-pressed',String(b.value===active));
 for(const r of rows){r.hidden=!(active==='all'||r.dataset.type===active)||
  !r.textContent.toLowerCase().includes(query.value.trim().toLowerCase());if(!r.hidden)n++}
 document.querySelector('output').textContent='Показано '+n+' из '+rows.length}
for(const b of buttons)b.onclick=()=>{active=b.value;show()};query.oninput=show;show()
</script></html>"""


def render(entries, date):
    esc = html.escape
    labels = dict(all="Все", newer="Новые выпуски", code="Исходники", same="Совпадает", check="Сверить")
    groups = {"есть новее": "newer", "другая ревизия": "code", "новее в исходниках": "code",
              "совпадает": "same"}
    counts, result = Counter(), []
    for row in entries:
        name, project, channel, base, state = (row[k] for k in ("name","project","channel","base","status"))
        check.validate([[name, project, channel, base, ""]])
        kind = groups.get(state, "check")
        counts[kind] += 1
        url = "https://github.com/" + project
        mark = project
        if channel == "release":
            url += "/releases"
        elif channel.startswith("node:"):
            url = check.address(project, channel)
            mark += " · Comfy Registry"
        elif channel.startswith("weight:"):
            url = "https://huggingface.co/" + project + "/blob/main/" + channel[7:]
            mark += " · веса"
        elif channel == "blender-addon":
            url += "/blob/main/addon.py"
        elif check.COMMIT.fullmatch(row.get("current", "")):
            if state == "другая ревизия":
                url += "/compare/" + base + "..." + row["current"]
            else:
                url += "/commit/" + base
        if "ahead" in row:
            state += " (+" + str(row["ahead"]) + ")"
        def cell(label, value):
            short = value[:10] if re.fullmatch(r"[a-f0-9]{40,64}", value) else value
            return f'<td data-label="{label}"><code title="{esc(value)}">{esc(short)}</code></td>'
        line = (f'<tr data-type="{kind}"><td><a href="{esc(url)}" target="_blank" rel="noreferrer">'
                f'{esc(name)}</a><small>{esc(mark)}</small></td>' + cell("Наша версия", base)
                + cell("У источника", row.get("current","—")) + f'<td>{esc(state)}</td></tr>')
        result.append((["check", "newer", "code", "same"].index(kind), name.casefold(), line))
    counts["all"] = len(entries)
    filters = "".join(f'<button value="{k}">{v} · {counts[k]}</button>' for k,v in labels.items() if counts[k])
    return PAGE.replace("@DATE@", esc(date)).replace("@FILTERS@", filters).replace(
        "@ROWS@", "\n".join(line for _, _, line in sorted(result)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--date", help="Дата для объединённой описи без поля at")
    args = cli.parse_args()
    data = json.loads(args.file.read_text(encoding="utf-8-sig"))
    if isinstance(data, dict):
        stamp, rows = data["at"][:10], data["entries"]
    else:
        stamp, rows = args.date, data
    check.require(stamp and rows, "Нужны дата и непустая опись")
    with args.out.open("x", encoding="utf-8") as file:
        file.write(render(rows, stamp))
