<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Великий Лес · Проверка посадки</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;background:#f4f1e7;color:#213e36;font:15px/1.48 "Segoe UI",sans-serif;max-width:1280px;padding:24px 36px 56px}
header,nav,.legend,.flex{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
small,.k{font:600 11px/1.6 "Segoe UI";letter-spacing:1.55px;text-transform:uppercase;color:#627567}
h1,h2{font-family:Georgia,serif;font-weight:400;margin:4px 0 10px;line-height:1.12}h1{font-size:clamp(29px,3vw,44px)}h2{font-size:24px}header{border-bottom:1px solid #bbbfae;padding:0 0 10px}nav{justify-content:start;padding:15px 0 18px}
button,select{cursor:pointer;font:inherit;padding:8px 13px;border:1px solid #c1c3b4;border-radius:6px;color:inherit;background:#fcfbf5}
.active{background:#20493e;color:white;border-color:#20493e}button:hover,select:hover{border-color:#417466}select:disabled{opacity:.55}
.layout{display:grid;grid-template-columns:1.26fr 1fr;gap:30px}
canvas{display:block;width:100%;border-radius:8px;background:#ccd4ae}
.legend{justify-content:start;font-size:13px;margin:12px 0 0;gap:15px}
i{border-radius:50%;width:11px;height:11px;display:inline-block;margin-right:5px}
.numbers{display:grid;grid-template-columns:repeat(3,1fr);padding:13px 0 14px;gap:9px}
strong{font:30px Georgia;display:block;margin-bottom:3px}
#caption{font-size:14px;min-height:44px;margin:0 0 10px}
#hit{background:#e2e7d8;border-radius:7px;padding:9px 13px;margin:9px 0;font-size:14px}
p{margin:8px 0 12px}aside{min-width:0}footer{margin-top:24px;border-top:1px solid #bbbfae;padding-top:16px;font-size:14px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:right;border-bottom:1px solid #d5d7ca;padding:8px}th:first-child,td:first-child{text-align:left}th{font-weight:600}
@media(max-width:850px){body{padding:18px}.layout{grid-template-columns:1fr}nav{gap:5px}button,select{font-size:14px;padding:7px}.scroll{overflow-x:auto}}
</style>
<header><div><small>Сенешаль　/　Великий Лес　/　Полигон 02</small><h1>Роща и подход к поляне</h1></div><small>UE 5.9.0　 ·　 80 × 80 м</small></header>
<nav><button data-m="original" class="active">Исходная посадка</button><button data-m="plan">Исходные маски</button><button data-m="clear">Свободный путь</button><button data-m="grove">Группы деревьев</button>
<select id="algo" aria-label="Алгоритм"><option value="ex">PCGEx</option><option value="native">Штатный PCG</option><option value="circle">Python · круг</option><option value="square">Python · квадрат</option></select>
<select id="seed" aria-label="Зерно"><option value="11">Зерно 11</option><option value="12">Зерно 12</option><option value="13">Зерно 13</option></select></nav>
<div class="layout"><section><canvas id="map" width="1300" height="1300"></canvas>
<div class="legend"><span><i style="background:#163e34"></i>Сосны-исполины</span><span><i style="background:#537d4f"></i>Другие деревья</span><span><i style="background:#875636"></i>Сухостой</span></div>
<p id="hover">Наведите курсор на дерево, чтобы увидеть его координаты.</p></section>
<aside><div class="k" id="label"></div><div class="numbers" id="stats"></div>
<p id="caption"></p>
<div class="flex"><h2>Подход крупным планом</h2><label><input id="alt" type="checkbox" checked> Обход</label></div>
<canvas id="zoom" width="1040" height="690"></canvas>
<div class="legend"><span><i style="background:#b6462b"></i>Исходный путь</span><span><i style="background:#135c9a"></i>Обход</span></div>
<div id="hit"></div>
<p>Две точки подхода сдвинуты к северу на 1 м и 0,6 м. В исходной посадке минимальный зазор от оси пути до поверхности ствола вырос с 17 до 80 см. Проверена геометрия стволов, без ветвей, камней и игровой навигации.</p></aside></div>
<footer><h2>Сколько деревьев осталось</h2><div class="scroll"><table><thead><tr><th>Правило посадки</th><th>Python · круг</th><th>Python · квадрат</th><th>PCG</th><th>PCGEx</th></tr></thead><tbody id="counts"></tbody></table></div>
<p>Числа включают 38 крупных сосен и 35 затопленных стволов. Рельеф рассчитан по экспортированной сетке. Размеры крон на общей схеме условны. На врезке показаны диаметры стволов и полоса движения шириной 80 см. Для вариантов посадки диаметры и породы новых деревьев заданы по модели. </p><h2 style="margin-top:24px">Время отбора и ожидания, мс</h2>
<div class="scroll"><table><thead><tr><th>Правило посадки</th><th>Python · круг</th><th>Python · квадрат</th><th>PCG</th><th>PCGEx</th></tr></thead><tbody id="times"></tbody></table></div>
<p>Медиана для выбранного зерна. Python — время самого отбора в памяти, 10 повторов. В UE — от команды запуска до обнаружения готовности на тике редактора, 4 повтора. Подготовка точек и чтение результата исключены. Это разные границы замера. Из этих чисел нельзя вывести ускорение вычислительного ядра.</p></footer>
<script>
const data=/*DATA*/;
const el=id=>document.getElementById(id);
let mode='original',layer,trees;
const color=['#163e34','#548054','#865738'];
const relief=document.createElement('canvas');relief.width=relief.height=501;
const c=relief.getContext('2d'),im=c.createImageData(501,501),z=Uint8Array.from(atob(data.z),v=>v.charCodeAt(0));
for(let i=0;i<z.length;i++){
 const h=z[i],d=(h-142)*.23+((z[i+1]||h)-(z[i-1]||h)+(z[i+501]||h)-(z[i-501]||h))*2.2;
 const q=(Math.floor(h/16)!=Math.floor((z[i+1]||h)/16)||Math.floor(h/16)!=Math.floor((z[i+501]||h)/16))?13:0;
 im.data.set([207+d-q,211+d*.86-q,163+d*.78-q,255],i*4);
}c.putImageData(im,0,0);
function paint(detail){
 const canvas=el(detail?'zoom':'map'),ctx=canvas.getContext('2d'),W=canvas.width,H=canvas.height;
 const x0=detail?-5:40,y0=detail?-23:-40,s=W/(detail?18:80);
 const xy=([x,y])=>[(y-y0)*s,(x0-x)*s];
 const line=(pts,col,width,dash=[])=>{ctx.beginPath();for(const p of pts)ctx.lineTo(...xy(p));ctx.strokeStyle=col;ctx.lineWidth=width;ctx.setLineDash(dash);ctx.stroke();ctx.setLineDash([])};
 const circle=(a,b,r,col)=>{ctx.beginPath();ctx.arc(a,b,r,0,Math.PI*2);ctx.fillStyle=col;ctx.fill()};
 ctx.lineCap=ctx.lineJoin='round';ctx.drawImage(relief,...xy([40,-40]),80*s,80*s);
 ctx.beginPath();for(let p of [...data.edge,[40,40],[-40,40]])ctx.lineTo(...xy(p));ctx.closePath();ctx.fillStyle='#629898c4';ctx.fill();
 line(data.edge,'#557867',2);line(data.tracks.path,'#f8e4ae',s);line(data.tracks.water,'#fcf3d9',s*.55);
 if(!detail){ctx.strokeStyle='#49573623';ctx.lineWidth=1.5;for(let i=0;i<8;i++){ctx.strokeRect(i*s*10,0,s*10,H);ctx.strokeRect(0,i*s*10,W,s*10)}}
 for(const [x,y,h,d,t] of trees){
    const [a,b]=xy([x,y]),kind=t=='pine_giant'?0:t=='snag'?2:1;
    const r=(detail?d*.5:kind==0?1.95:kind==1?1.23:.44)*s;
    if(!detail){circle(a+r*.34,b+r*.38,r*1.08,'#182a253e');circle(a,b,r,color[kind]);circle(a-r*.15,b-r*.17,r*.74,'#ffffff1d');circle(a-r*.22,b-r*.23,r*.36,'#fffae428')}
    else{circle(a,b,r+2,'#efe3c4');circle(a,b,r,color[kind]);circle(a,b,r*.63,'#d7c698')}
 }
 for(const [arr,col] of [[data.proposal.old,'#b6462b'],...(el('alt').checked?[[data.proposal.proposed,'#135c9a']]:[])]){
    if(detail)line(arr,col+'44',s*.8);
    line(arr,'#fff6df',detail?8:9);line(arr,col,detail?5:6);
    for(const p of arr.slice(1,3)){circle(...xy(p),detail?10:7,col);circle(...xy(p),4,'#fff7e2')}
 }
 function label(t,x,y,size=23){ctx.font='600 '+size+'px Segoe UI';ctx.textAlign='center';ctx.textBaseline='middle';let a=ctx.measureText(t).width;ctx.fillStyle='#f9f6e8ed';ctx.fillRect(x-a/2-10,y-size*.75,a+20,size*1.5);ctx.fillStyle='#1b3c33';ctx.fillText(t,x,y)}
 if(!detail){
    label('ПОЛЯНА',...xy([1,-.8]),24);label('БОЛОТО',...xy([0,27]),24);label('С ↑',W-62,55,26);
    ctx.strokeStyle='#fffbea';ctx.lineWidth=4;ctx.setLineDash([11,7]);ctx.strokeRect(...xy([-5,-23]),18*s,18*H/W*s);ctx.setLineDash([])
 }else if(mode=='original'){
    for(const [x,y] of data.changed.entry40){const [a,b]=xy([x,y]);ctx.strokeStyle='#a13b27';ctx.lineWidth=3;ctx.beginPath();ctx.arc(a,b,Math.abs(y+10.8)<.01?52:26,0,Math.PI*2);ctx.stroke();label(y<-14?'Сосна  ·  Ø 59 см':'Исполин  ·  Ø 158 см',a,b+89,23)}
 }
 const l=detail?2:10;ctx.fillStyle='#1c372e';ctx.fillRect(32,H-42,s*l,6);label(l+' м',32+s*l/2,H-70,22)
}
function update(){
 const src=mode=='original',key=mode+el('seed').value,m=el('algo').value;
 for(const b of document.querySelectorAll('button'))b.classList.toggle('active',b.dataset.m==mode);
 el('algo').disabled=src;el('seed').disabled=src;
 layer=src?'original':key+'-'+m;trees=data.layers[layer];
 const hits=data.hits[layer],n=trees.length;
 el('label').textContent=src?'План Великого Леса · 158 из 158 совпали':el('algo').selectedOptions[0].text+' · '+el('seed').selectedOptions[0].text;
 el('stats').innerHTML=[[n,'Всего стволов'],[n-73,'Средний ярус'],[hits?hits.contacts.entry.length:'—','Контакты на пути']].map(([n,l])=>'<div><strong>'+n+'</strong>'+l+'</div>').join('');
 el('caption').textContent=({original:'Восстановлен экспортированный план. Два ствола задевают полосу движения на подходе к поляне.',plan:'Проверяются вершины ломаной подхода. Промежутки между ними остаются без защиты.',clear:'Проверяется вся длина подхода. Защищён спуск к воде и сдвинуты две крайние сосны.',grove:'Добавлена маска из 22 групп радиусом 6,8 м. Между группами остаются просветы.'})[mode];
 el('hit').textContent=src?'UE · исходный путь — 2 контакта. Обход — 0 при радиусах 40, 60 и 75 см.':hits?'UE · контактов на исходном подходе при радиусе 40 см — '+hits.contacts.entry.length+'. На тропе и спуске к воде — 0.':'Для этой комбинации проверены расстояния в плане. В Unreal проход отдельно не проверялся.';
 el('counts').innerHTML=['plan','clear','grove'].map((k,i)=>'<tr><td>'+['Исходные маски','Свободный путь','Группы деревьев'][i]+'</td>'+['circle','square','native','ex'].map(a=>'<td>'+data.layers[k+el('seed').value+'-'+a].length+'</td>').join('')+'</tr>').join('');
 const fmt=v=>v.toFixed(2).replace('.',',');const median=a=>{const b=a.slice().sort((x,y)=>x-y);return (b[b.length/2]+b[b.length/2-1])/2};
 el('times').innerHTML=['plan','clear','grove'].map((k,i)=>'<tr><td>'+['Исходные маски','Свободный путь','Группы деревьев'][i]+'</td>'+['circle','square','native','ex'].map(a=>'<td>'+fmt(median(data.stats[k+el('seed').value][a].exec))+'</td>').join('')+'</tr>').join('');
 paint(false);paint(true);
}
document.querySelectorAll('button').forEach(b=>b.onclick=()=>{mode=b.dataset.m;if(mode=='original')el('seed').value='11';update()});
for(const k of ['alt','seed','algo'])el(k).onchange=update;
el('map').onpointermove=e=>{let b=e.target.getBoundingClientRect(),x=40-80*(e.clientY-b.top)/b.height,y=-40+80*(e.clientX-b.left)/b.width,f=t=>Math.hypot(x-t[0],y-t[1]),a=trees.reduce((v,t)=>f(t)<f(v)?t:v);
el('hover').textContent=f(a)<2?'X '+a[0].toFixed(2)+' м　 Y '+a[1].toFixed(2)+' м　 Z '+a[2].toFixed(2)+' м　 Ø '+Math.round(a[3]*100)+' см':'Наведите курсор на дерево, чтобы увидеть его координаты.'};
update()
</script></html>
