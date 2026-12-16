"""Локальная таблица и сопоставление пар. PNG остаются рядом с серией."""

from pathlib import Path
import json

root = Path(__file__).resolve().parent
data = json.loads((root / "data.json").read_text())
html = """<!doctype html>
<html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ветер и тени · Великий Лес</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:36px 22px 70px;background:#101918;color:#f5f2e7;max-width:1230px;font:16px/1.48 system-ui}
header,nav,.line,section{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
header{justify-content:space-between}small,footer,p,th{color:#b4c7bf}small{letter-spacing:.11em}
h1{font:clamp(36px,5vw,62px)/1 Georgia;margin:18px 0}a{color:#f3cb88}select{font:inherit;background:#20322e;color:inherit;padding:9px 13px;border:1px solid #536a60;border-radius:6px;max-width:100%}
section{margin:22px 0;align-items:flex-start}article{flex:1;min-width:0;background:#1a2925;padding:12px;border-radius:10px}
img{display:block;width:100%;margin:12px 0;border-radius:5px}
.line{justify-content:space-between}strong{font-size:24px;color:#f6cb80;font-weight:600}
aside{padding:14px 0;border-top:1px solid #405249;font-size:18px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;white-space:nowrap}th,td{text-align:right;font-size:14px;padding:8px 10px;border-bottom:1px solid #334239}th{font-weight:500}th:first-child,td:first-child{text-align:left}
tr.active{background:#263b32}tr:hover{background:#37473d}div.bar{height:8px;background:#83bfa7;border-radius:3px}i{height:100%;display:block;background:#f0bb70;border-radius:3px}
footer{font-size:14px;margin-top:22px}p{max-width:90ch}.scroll{overflow:auto}
@media(max-width:750px){section{display:block}article{margin-bottom:14px}body{padding:22px 12px}}
</style>
<header><small>СЕНЕШАЛЬ　/　BENCH59　 /　03</small><a href="comparison.csv">Все замеры CSV</a></header>
<h1>Ветер и тени</h1>
<p>Великий Лес · UE 5.9 · Play · 2046 × 1280 · RTX 5070 Ti</p>
<nav><select id="view" aria-label="Камера" onchange="reset()"><option value="0">Стоянка</option><option value="1">Камера в траве</option></select>
<select id="order" aria-label="Серия" onchange="reset()"><option value="direct">Прямой порядок</option><option value="reverse">Обратный порядок</option><option value="grass">Проверка выбросов</option></select></nav>
<section><article><select id="left" aria-label="Слева" onchange="show()"></select><div id="a"></div></article>
<article><select id="right" aria-label="Справа" onchange="show()"></select><div id="b"></div></article></section>
<aside id="delta"></aside>
<p>Медианы за 90 кадров, мс. Зелёная полоса вместе с золотой показывает GPU. Золотой участок — ShadowDepths. Число деревьев относится к ветру в центре. Щелчок по снимку открывает полный размер.</p>
<div class="scroll"><table><thead><tr><th>Тени · ветер</th><th style="min-width:145px">GPU и тени</th><th>GPU</th><th>P95</th><th>Тени</th><th>Ветер</th><th>Кадр</th><th>Insights</th><th>Сброс VSM</th></tr></thead><tbody id="grid"></tbody></table></div>
<footer>* Расхождение медиан CSV и Insights больше 0,15 мс. Это порог для просмотра, все строки сохранены.<br><br>Ближние тени охватывают 1 226 деревьев первого кольца. Полные включают три кольца. Числа −1 и −1,5 задают смещение разрешения VSM солнца. В «Пролёте» дополнительно включён ветер первого кольца. Для повторов «Поляны» указан номер контроля. Ветер травы и подлеска сохранён.<br><br>Столбец «Ветер» показывает проход DynamicWind. Учитывайте разброс повторов при сравнении общего GPU. Сброс VSM — медиана DYNAMIC_INVALIDATED_PAGES за 20 отдельных кадров после остановки камеры. Время Insights рассчитано по границам меток. Кадры сняты после замера в разные моменты анимации.</footer>
<script>
const data=DATA, el=id=>document.getElementById(id), fmt=(x,n=2)=>x.toFixed(n).replace(".",","), signed=x=>(x>0?"+":"")+fmt(x);
const labels={G:"Ближние −1",H:"Ближние −1,5",L:"Полные −1",D:"Полные −1,5",F:"Пролёт −1,5"};
let rows;
function reset(){
 rows=data.filter(x=>x.key.startsWith(el("order").value)&&x.view===+el("view").value);
 let counter=0; const extra=el("order").value==="grass";
 const options=rows.map((x,j)=>{
 x.label=(Math.abs(x.insights-x.gpu)>0.15?"* ":"")+(extra?(j+1)+". ":"")+labels[x.mode]+" · "+x.trees+(x.mode==="G"&&x.trees===200?"　№"+(++counter):"");
 return '<option value="'+j+'">'+x.label+'</option>'
 }).join("");
 for(let id of ["left","right"]) el(id).innerHTML=options;
 el("left").value=extra?"0":"1"; el("right").value=String(Math.max(1,rows.findIndex(x=>x.mode==="F"))); show();
}
function card(x){
 const file=x.key.slice(0,-2)+"/"+x.key+".png";
 return '<a href="'+file+'"><img alt="'+x.label+'" src="'+file+'"></a><div class="line"><strong>'+fmt(x.gpu)+' мс GPU</strong><span>Тени '+fmt(x.shadow)+' мс</span></div>';
}
function show(){
 const a=rows[+el("left").value],b=rows[+el("right").value];
 el("a").innerHTML=card(a); el("b").innerHTML=card(b);
 const ctl=rows.filter(x=>x.mode==="G"&&x.trees===200).map(x=>x.gpu);
 el("delta").textContent="Справа относительно левого кадра　 GPU "+signed(b.gpu-a.gpu)+" мс　 Тени "+signed(b.shadow-a.shadow)+" мс　 Контроль «Поляны» "+ctl.map(v=>fmt(v)).join(" / ")+" мс";
 el("grid").innerHTML=rows.map(x=>'<tr class="'+([a,b].includes(x)?"active":"")+'"><td>'+x.label+'</td><td><div class="bar" style="width:'+100*x.gpu/Math.max(...data.map(r=>r.gpu))+'%"><i style="width:'+100*x.shadow/x.gpu+'%"></i></div></td>'+["gpu","p95","shadow","wind","frame","insights","invalid"].map(k=>'<td>'+fmt(x[k],k==="wind"?3:k==="invalid"?1:2)+'</td>').join("")+'</tr>').join("");
}
reset();
</script></html>"""
(root / "review.html").write_text(
    html.replace("const data=DATA", "const data=" + json.dumps(data)), encoding="utf-8"
)
