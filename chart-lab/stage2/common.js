const $=q=>document.querySelector(q),page=$('#page'),modal=$('#dialog')
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const icon=k=>'<svg aria-hidden="true"><use href="#'+k+'"/></svg>'
const btn=(a,t,css='line',disabled=false,title='')=>'<button class="'+css+'" data-go="'+esc(a)+'"'+(disabled?' disabled':'')+(title?' title="'+esc(title)+'" aria-label="'+esc(title)+'"':'')+'>'+t+'</button>'
const toggle=(a,t,on,css='line')=>'<button data-go="'+esc(a)+'" aria-pressed="'+!!on+'" class="'+css+'">'+t+'</button>'
const chip=(txt,css='')=>'<span class="kicker '+css+'">'+txt+'</span>'
const line=(a,t,lock=false)=>btn(a,t,'line',lock)
const primary=(a,t,lock=false)=>btn(a,t,'strong',lock)
const smallBtn=(a,t,lock=false)=>btn(a,t,'line tiny',lock)
const linkBtn=(a,t,lock=false)=>btn(a,t,'text',lock)
const empty=t=>'<div class="empty">'+t+'</div>'
const block=t=>'<div class="block">'+t+'</div>'
const stack=t=>'<div class="stack">'+t+'</div>'
const flow=t=>'<div class="flow">'+t+'</div>'
const columns=(main,side)=>'<div class="columns"><div class="layout">'+main+'</div><aside class="panel">'+side+'</aside></div>'
const section=(s,cls='')=>'<section class="panel pad '+cls+'">'+s+'</section>'
const card=(s,cls='')=>'<div class="card '+cls+'">'+s+'</div>'
const hint=(s,cls='')=>'<div class="callout '+cls+'">'+s+'</div>'
const bar=(over,title,actions='')=>'<div class="pagebar"><div><div class="eyebrow">'+over+'</div><h2>'+title+'</h2></div>'+flow(actions)+'</div>'
const field=(label,content)=>'<label class="field"><span>'+label+'</span>'+content+'</label>'
const select=(key,values,picked,title)=>'<select aria-label="'+esc(title||key)+'" data-pick="'+key+'">'+Object.entries(values).map(([v,s])=>'<option value="'+esc(v)+'"'+(String(picked)===v?' selected':'')+'>'+esc(s)+'</option>').join('')+'</select>'
const numberRow=data=>'<div class="numbers">'+data.map(([label,value,css])=>'<div><small>'+label+'</small><b class="'+(css||'')+'">'+value+'</b></div>').join('')+'</div>'
function grid(headers,rows,cls=''){
  return '<div class="tablewrap '+cls+'"><table><thead><tr>'+headers.map(t=>'<th>'+t+'</th>').join('')+'</tr></thead><tbody>'+
    rows.map(r=>'<tr>'+r.map(t=>'<td>'+t+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
}
const pad=x=>String(x).padStart(2,'0')
const hms=t=>[Math.floor(t/3600)%24,Math.floor(t/60)%60,t%60].map(pad).join('∶')
const stamp=t=>t===undefined?'—':(3252+Math.floor(t/YEAR))+' · д. '+(Math.floor(t/DAY)%365+1)+' · '+hms(t)
const duration=t=>t===null?'—':(t<0?'−':'')+Math.abs(t).toLocaleString('ru-RU')+' с'
const money=t=>t+' мед.'
const ago=n=>n===0?'сегодня':n===1?'вчера':n>364?(n/365).toFixed(1).replace('.0','')+' г. назад':n+' дн. назад'
const labels={open:'Пройдено',blocked:'Завал',bend:'За поворотом',place:'Ориентир',threat:'Обстановка',trace:'Следы',pattern:'Примета',ore:'Жила',warning:'Предупреждение',entry:'Устье'}
const decisionNames={stop:'Остановлено по докладу',auto:'Автосводка',doubt:'Под вопросом',correct:'Исправлено по метке',expert:'Сверено специалистом',trust:'Выбор капитана',restore:'Восстановлена версия'}
const facts=n=>n.kind==='road'?(n.claim==='deadend'?'Тупик по записи':labels[n.state])+' · '+n.metres+' м · '+n.angle+'°':labels[n.kind]||n.kind
const subject=n=>ROUTES[n.k]||n.to||labels[n.kind]||n.k
function statusOf(row){
  if(!row)return chip('Без замера')
  if(row.stop)return chip('Завал по докладу','rose')
  if(row.disputed)return chip('Спор','gold')
  if(row.chosen.claim==='deadend')return chip('Тупик?','violet')
  if(!row.age.fresh)return chip('Устарело','rose')
  return chip(labels[row.chosen.state],row.chosen.state==='blocked'?'rose':row.chosen.foreign?'violet':'green')
}
function paper(n,{picked=false,compact=false,buttons='',summary=false}={}){
  const tone=n.foreign?'violet':picked?'gold':''
  const title=summary?subject(n)+' · '+n.source:n.source
  return '<div class="entry '+(picked?'picked ':'')+(n.foreign?'foreign':'')+'"><div class="row"><b class="'+tone+'">'+esc(title)+'</b><small>'+esc(facts(n))+'</small></div>'+
    (n.kind==='road'&&!compact?'<p>'+esc(n.from)+' → '+esc(n.to||'дальше не видели')+(n.mark?' · '+esc(n.mark):'')+'</p>':'')+
    '<p>'+esc(n.reason)+'</p><small class="detail">Осмотр '+stamp(n.at)+'</small>'+
    (!compact?'<small class="detail">'+(n.received!==undefined?esc(n.via)+' · '+stamp(n.received):'Личная запись')+'</small>':'')+buttons+'</div>'
}
function logBook(b,limit){
  return b.events.slice(-limit).reverse().map(e=>'<div class="logrow"><small>'+hms(e.t)+'</small><span>'+esc(e.text)+'</span></div>').join('')
}
function summary(b){
  return section('<div class="row"><h3>Походный журнал</h3>'+linkBtn('logs','Все записи '+icon('arrow'))+'</div>'+logBook(b,3))
}
function newInterface(){
  return {tab:'chart',k:'west',lens:'captain',writer:0,version:-1,zoom:1,pan:[0,0],layers:false,alternates:true,alerts:false,goal:'',job:'turn',pair:false,radio:true,problem:'normal',
    bench:'offers',buyer:'Обоз',saleId:'',policySide:'crew',window:25200,history:{seed:3417,map:'amethyst',span:35,count:36,policy:'heirs',year:5,drift:1}}
}
const blindWorld=()=>['A','B','C'][Math.floor(Math.random()*3)]
let game=newLab({scenario:'default',world:blindWorld()}),ui=newInterface(),timer,ram,frame,canvasPack=[]
let nextScenario={scenario:'default',seed:3417,map:'amethyst',tier:'deep',world:'blind',fault:'loop'}
let spareMap=null
const model=options=>publicView(game,options)
const current=()=>model({buyer:ui.buyer})
function popup(title,body,wide=false){
  modal.className=wide?'wide':''
  modal.innerHTML='<div class="row"><h2 id="modalTitle">'+esc(title)+'</h2>'+btn('close','×','',false,'Закрыть')+'</div><section>'+body+'</section>'
  if(!modal.open)modal.showModal()
  modal.scrollTop=0
}
function hideDialog(){
  if(modal.open)modal.close()
  modal.replaceChildren()
}
function toast(message){
  const n=$('#notice')
  n.textContent=message;n.hidden=false
  clearTimeout(timer)
  timer=setTimeout(()=>{n.hidden=true},3500)
}
function canvasTag(b,kind,key,small=false){
  const idx=canvasPack.length
  const sheet=pageOf(b,kind,key)
  if(ui.tab==='chart'&&kind==='captain'){
    const overlay=mapLayers(b)
    if(!ui.alternates)sheet.compare=[]
    sheet.guide=overlay.guide
    sheet.alerts=overlay.alerts
  }
  canvasPack.push({sheet,key,small})
  return '<canvas data-sheet="'+idx+'" aria-label="Схема по записям. Восток сверху."></canvas>'
}
function chart(b,kind='captain',key=ui.k,header='',footer=''){
  const canvas=canvasTag(b,kind,key)
  return '<section class="panel">'+header+'<div class="surface">'+canvas+
    '<div class="zoom">'+btn('zoom:-1','−','',false,'Отдалить')+btn('zoom:0',Math.round(ui.zoom*100)+'%','',false,'Весь лист')+btn('zoom:1','+','',false,'Приблизить')+'</div></div>'+
    '<div class="legend">'+(kind==='eyes'?'<span class="green">Только текущий взгляд</span>':'<span><i class="swatch"></i>Этот выход</span><span><i class="swatch old"></i>Прошлый след</span><span><i class="swatch claim"></i>Чужой лист</span><span><strong>×</strong>Завал по записи</span>')+
    '<span class="fill"></span>'+linkBtn('papers',icon('book')+' Лист')+'</div>'+footer+'</section>'
}
function paint(){
  for(const canvas of document.querySelectorAll('canvas[data-sheet]')){
    const pack=canvasPack[+canvas.dataset.sheet]
    const {sheet,key,small}=pack
    const zoom=small?1:ui.zoom
    canvas.hit=drawSheet(canvas,sheet,key,{small,zoom,pan:small?[0,0]:ui.pan})
    canvas.style.cursor=small?'pointer':zoom>1?'grab':'auto'
    canvas.style.touchAction=zoom>1?'none':'pan-y'
  }
}
function stampSheet(b,key=ui.k){
  const row=b.rows[key]
  if(!row)return empty('Вход виден отсюда. На этом листе его продолжение ещё не нанесено.')
  const n=row.chosen
  const caption=decisionNames[row.decision.mode]
  return '<div class="row mb"><b>'+ROUTES[key]+'</b>'+statusOf(row)+'</div>'+paper(n,{picked:true,compact:true})+
    '<p class="minor mt">'+caption+' · '+ago(row.age.age)+' · '+row.independent+' осн.</p>'+
    (row.disputed?'<p class="gold mt">'+esc(row.reasons[0]||'Капитан отложил решение')+'</p>':'')
}
function optionsAt(b,field='k'){
  return select(field,Object.fromEntries(b.sight.mouths.map(k=>[k,ROUTES[k]])),ui.k,'Устье')
}
function mouthsHere(b){
  return '<div class="list">'+b.sight.mouths.map(k=>{
    const row=b.rows[k]
    const destination=row?.chosen.state==='open'?(row.chosen.to===b.sight.place.name?row.chosen.from:row.chosen.to):'нет конца'
    return toggle('k:'+k,'<span><b>'+ROUTES[k]+'</b><small>'+(row?esc(destination)+' · '+row.chosen.metres+' м':'Начало видно, дальше неизвестно')+'</small></span>'+statusOf(row),ui.k===k,'path')
  }).join('')+'</div>'
}
