"""Local contact sheets and independent descriptions. No network resources."""
import html,json,sys
from pathlib import Path
from base64 import b64encode

root,images,review=map(Path,sys.argv[1:])
def esc(value):
    return html.escape(value,quote=True)
parts=['''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Устье · Проверка ракурсов</title><style>
body{background:#16191b;color:#e8e3d8;max-width:1280px;margin:auto;padding:2vw;font:16px/1.48 "Segoe UI",sans-serif}h1,h2,h3,a{color:#f3c68d} a{padding:10px} article{border-top:1px solid #625748;margin:28px 0}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px} .pic{aspect-ratio:1;background-size:200%;background-repeat:no-repeat;border-radius:6px}pre{white-space:pre-wrap;font:inherit;background:#262a2e;padding:22px}summary{cursor:pointer} @media(max-width:850px){.grid{grid-template-columns:1fr 1fr}} @media print{article{break-before:page}}
</style><h1>Устье · Проверка ракурсов</h1>
<p>Molmo3 получила каждый квадрат отдельно. DeepSeek видел только текст. Ни один предложенный промпт не применён.</p>''']
names={"A":"Исправленный оборот", "B":"Повороты Klein", "C":"Гуашь и MV", "D":"Кольца на обороте", "E":"Пятна и выступы", "F":"Голова орка", "G":"Pixal3D по четырём видам", "H":"Pixal3D по двум видам"}
parts += [f'<a href="#{key}">{key}</a>' for key in names]+['<a href="#review">Ответ DeepSeek</a>']
for k,title in names.items():
    idx="HBCFAEDG".index(k)+1
    data=b64encode((images/(k+".png")).read_bytes()).decode()
    parts.append(f'<article id="{k}"><h2>{k} · T{idx} · {title}</h2><style>#{k} .pic{{background-image:url(data:image/png;base64,{data})}}</style><div class="grid">')
    for slot,label,pos in zip(["front","left","back","right"],["Анфас","Первый профиль","Оборот","Второй профиль"],["left top","right top","left bottom","right bottom"]):
        answer=json.loads((root/(k+"_"+slot+".json")).read_text(encoding="utf-8"))["answer"]
        parts.append(f'<section><h3>{label}</h3><div class="pic" style="background-position:{pos}"></div><p>{esc(answer)}</p></section>')
    parts.append('</div></article>')
parts.append('<h2 id="review">DeepSeek · полный ответ</h2><pre>'+esc(review.read_text(encoding="utf-8-sig"))+'</pre></html>')
(root/"review.html").write_text("".join(parts),encoding="utf-8")
