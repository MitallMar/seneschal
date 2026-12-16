import json
from pathlib import Path
w=Path(__file__).resolve().parent
data={k:v["stats"] for t in ("main","detail","repeat") for k,v in json.loads((w/t/"summary.json").read_text()).items()}
win=json.loads((w/"windows.json").read_text())
for k in data:
    data[k]["insights"]=win[k]["gpu"]["gpu_time_ms"]["p50"]
    data[k]["busy"]=win[k]["queues"]["queues"][0]["busy_pct"]
html="""<!doctype html><meta charset=utf-8><title>Великий Лес · Bench59</title>
<style>
body{background:#121c19;color:#edf1e8;font:16px/1.5 system-ui;max-width:1070px;margin:3% auto;padding:0 2%}
h1{font:38px Georgia;margin:.3em 0}small,p{color:#bac9bb}button{padding:10px 20px;margin:8px 8px 8px 0;border:1px solid #6c9079;color:inherit;background:none;border-radius:22px;cursor:pointer}button.active{background:#f8d499;color:#1c261f}
img{width:100%;display:block;border-radius:8px}article{display:flex;gap:14px}section{flex:1;min-width:0}b{font-size:23px}i{height:9px;display:block;margin:.5em 0;border-radius:10px}a{color:inherit}@media(max-width:680px){article{display:block}}
</style>
<small>СЕНЕШАЛЬ　 /　 UE 5.9.0　 /　 RTX 5070 Ti　 /　 16.12.2026</small>
<h1>Великий Лес · цена теней</h1>
<p>Выберите участок. Щелчок по кадру откроет оригинал 2046 × 1280.</p>
<label>Детализация <select id=run onchange="draw(current)"><option value=detail>Серия 2</option><option value=repeat>Серия 3</option></select></label><nav></nav><article></article>
<p id=note></p><p>Медианы в миллисекундах за 120 кадров каждого участка. Полосы показывают общее время GPU и отдельно ShadowDepths, который уже входит в это время. Снимки сделаны после замеров. Три столбца относятся к выбранному проходу с включённой детализацией. В первой серии детализация GPU отключена. Insights использует границы по времени меток, от 118 до 121 кадра. Загрузка очереди графики показана по данным Insights. Время GPU и полное время кадра различаются. Это замер в редакторе, не прогноз FPS сборки.</p>
<script>
const data=DATA;
const names=['Стоянка','Низко в траве','Кромка леса'];
const fmt=x=>x.toFixed(2).replace('.',',');
let current=1;function draw(j){current=j;const r=document.getElementById("run").value;
 document.querySelector('nav').innerHTML=names.map((n,k)=>'<button onclick="draw('+k+')" class="'+(k==j?'active':'')+'">'+n+'</button>').join('');
 document.querySelector('article').innerHTML=['Поляна','Пролёт','Возврат на поляну'].map((n,i)=>{
 let key=r+i+j,s=data[key],g=s.GPUTime[0],h=s['GPU/ShadowDepths'][0],path=r+'/'+key+'.png';
 return '<section><h3>'+n+'</h3><a href="'+path+'"><img src="'+path+'"></a><br><b>'+fmt(g)+' мс</b> GPU<i style="background:#94d4a9;width:'+Math.min(100,g/0.7)+'%"></i>Тени '+fmt(h)+' мс<i style="background:#f8d499;width:'+Math.min(100,h/0.7)+'%"></i><small>Insights MCP '+fmt(s.insights)+' мс<br>Очередь графики '+fmt(s.busy)+' %<br>P95 GPU '+fmt(s.GPUTime[1])+' мс<br>Время кадра '+fmt(s.FrameTime[0])+' мс<br>Первая серия GPU '+fmt(data['main'+i+j].GPUTime[0])+' мс<br>Вторая серия GPU '+fmt(data['detail'+i+j].GPUTime[0])+' мс<br>Третья серия GPU '+fmt(data['repeat'+i+j].GPUTime[0])+' мс</small></section>';
 }).join('');
 const delta=k=>data[r+'1'+j][k][0]-(data[r+'0'+j][k][0]+data[r+'2'+j][k][0])/2;
 document.getElementById('note').textContent=(Math.abs(data[r+'0'+j].GPUTime[0]-data[r+'2'+j].GPUTime[0])>2?'Контроль разошёлся более чем на 2 мс. Разницу нельзя приписать только смене профиля. ':'Пролёт относительно двух контролей  ·  GPU +'+fmt(delta('GPUTime'))+' мс  ·  ShadowDepths +'+fmt(delta('GPU/ShadowDepths'))+' мс');
}draw(1)
</script>"""
(w/"review.html").write_text(html.replace("DATA",json.dumps(data)),encoding="utf-8")
