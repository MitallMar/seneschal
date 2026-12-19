"""Автономное чтение пяти документов и проверка состава на готовых расчётах."""
import json
import re
import sys
from html import escape
from pathlib import Path
from urllib.parse import urljoin

from audit import EXAMPLES, LIMITS
from model import Conditions, gaps, manual, measure, options

HERE = Path(__file__).parent
REMOTE = "https://github.com/MitallMar/seneschal/blob/"
DOCS = {"README.md":"Система", "KIT.md":"Для №02 и №07", "RESULTS.md":"Числа",
        "REPORT.md":"Проверка", "SOURCES.md":"Источники"}


def anchor(name):
    return name.split(".")[0].lower()


def href(target):
    if target in DOCS:
        return "#" + anchor(target)
    if target.startswith("https://"):
        return target
    if target.startswith("../"):
        return urljoin(REMOTE+"de498f11bc1dee8664082a8bf95eddd477d27219/dolya/classes-lab/",target)
    return REMOTE+"codex/u19-classes/dolya/classes-lab/"+target


def inline(row):
    text = escape(row)
    text = re.sub(r"\[(.*?)\]\(([^)]+)\)",lambda m: f'<a href="{href(m[2])}">{m[1]}</a>',text)
    text = re.sub(r"\*\*(.+?)\*\*",r"<strong>\1</strong>",text)
    return re.sub(r"\x60([^\x60]+)\x60",r"<code>\1</code>",text)


def document(name):
    # Минимальное подмножество разметки, используемое в этой папке.
    lines = (HERE / name).read_text(encoding="utf-8").splitlines()
    out = [f'<article id="{anchor(name)}">']
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line:
            continue
        if line.startswith("#"):
            n = line.index(" ") + 1
            out.append(f'<h{n}>{inline(line[n:])}</h{n}>')
        elif line.startswith("|"):
            rows = [line]
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            out.append('<div class="scroll"><table>')
            assert len(rows)>2 and "---" in rows[1]
            for j,row in enumerate(rows):
                if j==1:
                    continue
                tag = "th" if not j else "td"
                assert row.count("|")==rows[0].count("|")
                out.append("<tr>"+"".join(f"<{tag}>{inline(x.strip())}</{tag}>"
                           for x in row.strip("|").split("|"))+"</tr>")
            out.append("</table></div>")
        elif line.startswith(chr(96)*3):
            block = []
            while lines[i]!=chr(96)*3:
                block.append(escape(lines[i]))
                i += 1
            i += 1
            out.append("<pre>"+"\n".join(block)+"</pre>")
        elif re.match(r"^(?:-|\d+\.) ",line):
            tag = "ul" if line.startswith("-") else "ol"
            out.append(f"<{tag}>")
            while re.match(r"^(?:-|\d+\.) ",line):
                out.append("<li>"+inline(line.split(" ",1)[1])+"</li>")
                if i>=len(lines) or not re.match(r"^(?:-|\d+\.) ",lines[i]):
                    break
                line = lines[i]
                i += 1
            out.append(f"</{tag}>")
        else:
            out.append("<p>"+inline(line)+"</p>")
    out.append('<a class="top" href="#start">↑ К выбору отряда</a></article>')
    return "\n".join(out)


def samples():
    data = {}
    for idx,(title,team) in enumerate(EXAMPLES.items()):
        entries = []
        for spells in (True,False):
            c = Conditions(spend=4 if spells else 0,drill=idx>=2)
            line = measure(team,c)
            for missing in range(-1,3):
                active = team if missing<0 else team[:missing]+team[missing+1:]
                plans = [options(active,i,c)[0] for i in range(4+int(missing>=0))]
                times = [p.seconds for p in plans]
                if missing<0:
                    assert tuple(times) == line[:4]
                    times.extend(line[4:])
                else:
                    times.append(sum(times[:4]))
                methods = [p.method for p in plans]
                if missing<0:
                    methods.append("худшая пара")
                methods.append("худшая сумма" if missing<0 else "сумма работ")
                entries.append(dict(times=times, methods=methods, manual=manual(team,spells)
                                    if missing<0 else len(gaps(*active,spells))))
        data[title] = dict(team=team,entries=entries)
    return data


PAGE = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Кого взять в отряд · Доля искателя</title>
<style>
*{box-sizing:border-box}html{scroll-padding-top:72px}body{margin:0;background:#f6f3eb;color:#182e30;font:17px/1.6 "Segoe UI",sans-serif}
header{background:#123c3c;color:#fff;padding:44px max(5%,calc((100% - 1120px)/2)) 36px}
header b,small{font-size:13px;font-weight:650;letter-spacing:.13em;text-transform:uppercase;color:#b6dfcf}
h1,h2,h3{font-family:Georgia,serif;line-height:1.16;font-weight:500;letter-spacing:-.02em}
h1{font-size:clamp(34px,5vw,62px);margin:14px 0}header p{max-width:760px;margin-bottom:0;color:#e3efea}
nav{display:flex;position:sticky;top:0;gap:26px;white-space:nowrap;overflow-x:auto;background:#fffdf9;border-bottom:1px solid #d6dacf;padding:12px max(5%,calc((100% - 1120px)/2));z-index:2}
nav a,.top{font-size:15px;font-weight:650;text-decoration:none}a{color:#11685f;text-decoration-color:#8bb5aa;text-underline-offset:3px}a:hover{text-decoration:underline}
main{width:min(90%,1120px);margin:auto}article{padding:30px 0;border-top:2px solid #2e635d}
article p,li{max-width:930px}li{margin-bottom:10px}h2{font-size:clamp(30px,4vw,48px);margin:10px 0 24px}h3{font-size:29px;margin:42px 0 14px}h4{font-size:21px}
.scroll,pre{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:15px;background:#fffefa;text-align:left;line-height:1.46}
th,td{border-bottom:1px solid #d8ded8;padding:12px;vertical-align:top;min-width:100px}th{background:#e2ebe4;color:#244a43}td:first-child{font-weight:600}
tr:hover td{background:#f2f7f0}code,pre{font:90% Consolas,monospace;background:#e9ebe3;padding:2px 4px;overflow-wrap:anywhere}pre{padding:18px;line-height:1.7}
#compare{padding:28px 0}label{font-weight:650;color:#234843;font-size:15px}select{font:16px "Segoe UI";width:100%;background:#fffefa;border:1px solid #98aca0;border-radius:6px;padding:12px 8px;color:#123c3c}
.controls,.times{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.times{margin:20px 0}.time{background:#fffefa;padding:16px;border-top:3px solid #377964}.time.late{border-color:#b16237}
.time strong{display:block;font:normal 32px Georgia;margin:6px 0}.time span{color:#526866;font-size:15px}.late strong{color:#934322}
#notes{font-weight:600}summary{cursor:pointer;color:#16665c;font-weight:650}
@media(max-width:720px){body{font-size:16px}.controls{grid-template-columns:1fr}.times{grid-template-columns:1fr 1fr}.time{padding:10px}.time strong{font-size:27px}th,td{min-width:135px}nav{gap:16px}}
@media print{nav,.top,#compare{display:none}header{background:white;color:black}header p,header b{color:black}table{font-size:9pt}th,td{min-width:0;padding:4px}main{width:100%}tr{break-inside:avoid}article{break-before:page}.scroll{overflow:visible}}
</style></head>
<body id="start"><header><b>Устье · Доля искателя &nbsp; / &nbsp; Проба 04</b><h1>Кого взять в отряд</h1>
<p>Класс задаёт начало службы. Дальше важнее, кто сможет подменить товарища. Сравните три состава одного отряда по мере роста или исключите любого участника.</p></header>
<nav><a href="#start">Отряды</a>__NAV__</nav>
<main><section id="compare"><div class="controls">
<label>Состав<select id="team"></select></label>
<label>Кто выбыл<select id="missing"></select></label>
<label>Магический запас<select id="reserve"><option>Расход разрешён</option><option>Беречь весь запас</option></select></label>
</div><div aria-live="polite"><div class="times" id="times"></div><p id="notes"></p></div>
<p>Каждая работа проверена отдельно. Время дано в игровых секундах. Рыжая черта отмечает опоздание при пробном сроке. Вынос показывает, что случится при ранении. Потеря показывает сумму первых четырёх проверок уже на следующей вылазке.</p>
<details><summary>Как читать буквы и сроки</summary><p>G — стража, R — дозор, P — путь и снасти, H — помощь, D — добыча, V — Велис, T — Тектум. Повтор буквы обозначает перк. У первых двух составов нет совместной тренировки. Число поручений под карточками показывает лишь наличие нужной выучки для будущих подмен. В реальной сцене нужен и отработанный сигнал. Если никто не выбран выбывшим, вынос и потеря показаны для худших случаев, иногда для разных людей. При запрете чар маг остаётся в отряде. Числа не задают баланс.</p></details></section>
__BODY__</main>
<script>
const data=__DATA__, limits=__LIMITS__;
const by=id=>document.getElementById(id);
const select=by('team'), missing=by('missing'), reserve=by('reserve');
for(const [title,entry] of Object.entries(data))select.add(new Option(title+' · '+entry.team.join(' / '),title));
select.value='Ветераны';
function draw(){
 const i=missing.selectedIndex, entry=data[select.value].entries[i+4*reserve.selectedIndex];
 const labels=['Разведка','Плита','Засада','Добыча','Вынос','Потеря'];
 by('times').innerHTML=entry.times.map((s,k)=>'<div class="time '+(s>limits[k]?'late':'')+'">'+labels[k]+'<strong>'+s+' с <span>/ '+limits[k]+' с</span></strong><span>'+entry.methods[k]+'</span></div>').join('');
 by('notes').textContent='Нужна ручная расстановка для '+entry.manual+' из '+(i===0?15:5)+' поручений '+(i===0?'при поочерёдной потере каждого.':'у этой пары.');
}
function change(){
 missing.replaceChildren(new Option('Все на месте'));
 data[select.value].team.forEach((s,i)=>missing.add(new Option((i+1)+' · '+s)));
 missing.selectedIndex=0;
 draw();
}
select.onchange=change;missing.onchange=draw;reserve.onchange=draw;change();
</script></body></html>"""


def reading_copy(name):
    """Соседние Markdown доступны локально, исходники и базовая версия по ссылке."""
    text = (HERE / name).read_text(encoding="utf-8")
    return re.sub(r"\]\(([^)]+)\)",lambda m: "](" + (m[1] if m[1] in DOCS or m[1]=="kit.json"
                  else href(m[1])) + ")",text)


def render():
    nav = "".join(f'<a href="#{anchor(k)}">{v}</a>' for k,v in DOCS.items())
    body = "\n".join(map(document,DOCS))
    return (PAGE.replace("__BODY__",body).replace("__NAV__",nav)
            .replace("__DATA__",json.dumps(samples(),ensure_ascii=False))
            .replace("__LIMITS__",json.dumps(LIMITS)))


if __name__ == "__main__":
    target = Path(sys.argv[1])
    if target.suffix.lower()!=".html":
        raise SystemExit("Укажите путь .html")
    target.write_bytes(render().encode("utf-8"))
    if "--docs" in sys.argv[2:]:
        if target.resolve().parent == HERE.resolve():
            raise SystemExit("Для копий укажите отдельный каталог")
        for name in DOCS:
            (target.parent/name).write_bytes(reading_copy(name).encode("utf-8"))
        (target.parent/"kit.json").write_bytes((HERE/"kit.json").read_bytes())
    print(target.resolve())
