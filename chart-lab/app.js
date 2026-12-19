const $=q=>document.querySelector(q)
const page=$('#page'), modal=$('#dialog')
const icon=id=>'<svg aria-hidden="true"><use href="#'+id+'"/></svg>'
const btn=(a,s,cls='',attrs='')=>`<button data-a="${a}" class="${cls}" ${attrs}>${s}</button>`
const toggle=(a,s,on,cls='')=>btn(a,s,cls,'aria-pressed="'+on+'"')
const tool=(a,id,s,hide=true)=>btn(a,icon(id)+'<span class="'+(hide?'wide':'')+'">'+s+'</span>','tool','title="'+s+'" aria-label="'+s+'"')
const stateText={crossed:'Пройдено',sketch:'Схема',bend:'За поворотом',dead:'Тупик?',doubt:'Догадка',warning:'Слышал обвал',blocked:'Завал',place:'Ориентир',tracks:'Следы',safe:'Осмотр',ore:'Блеск'}
const names={east:'Восточный',west:'Западный',camp:'Стоянка',guard:'Безопасность стоянки',home:'До слияния',neck:'Общий ход',lake:'Берег озера',vein:'Жила'}
const roman=['','I','II','III']
const stamp=a=>'д. '+a.day+' · '+[Math.floor(a.t/3600)%24,Math.floor(a.t/60)%60,a.t%60].map(i=>String(i).padStart(2,'0')).join('∶')
const fmt=s=>(s<0?'−':'')+Math.floor(Math.abs(s)/60)+' мин '+Math.abs(s)%60+' с'
const scenarios=[
  ['Спор о тупике','Куплен чертёж. Проверьте его у развилки.', ['buy'],'east'],
  ['Старая дорога','На руках только свои записи. Проверьте западный ход.',[],'west'],
  ['Торговля сведениями','Сравните решения до покупки и после встречи.',[],'east'],
  ['Вне связи','Передовой уже за плитой. Посмотрите его глазами, затем верните к своим.', ['buy','send/east','link'],'east'],
  ['Смена проводника','Яра сменила Тихона. Сопоставьте её лист с картой капитана.', ['buy','replace'],'east'],
  ['Ограниченный запас','До срока осталось меньше времени. Сравните цену проверки и возвращения.', ['wait','wait','buy'],'west']
]
let game=campaign(fixture,0,['buy']),v=3,lens='book',mode='map',side='east',zoom=1,pan=[0,0]
let testWorld=-1,noticeTimer
const key='charts/atlas/1'
let volatile=null
function toast(s){
  const n=$('#notice')
  n.textContent=s;n.hidden=false
  clearTimeout(noticeTimer)
  noticeTimer=setTimeout(()=>{n.hidden=true},3800)
}
function note(n,b,edit=false,detail=true){
  const picked=b.picks[n.k]===n.id
  const cls=(picked?' picked':'')+(n.foreign?' foreign':'')
  return `<div class="source${cls}"><div class="row"><b class="${n.foreign?'violet':picked?'gold':''}">${n.author}</b><small>${stamp(n)}</small></div>
    <p>${n.reason}</p>
    ${detail?`<small class="detail">${names[n.k]} · ${stateText[n.state]}${n.metres?' · ≈ '+n.metres+' м':''}</small>
    <small>${n.received?n.how+' · получено '+stamp(n.received):'Личный лист'}</small>`:''}
    ${edit?'<div style="margin-top:5px">'+btn('do:choose/'+n.k+'/'+n.id,picked?'✓ Выбрано капитаном':'Принять за основу','text',picked?'disabled':'')+'</div>':''}</div>`
}
function ledger(b,k,edit){
  const rows=b.records.filter(n=>n.k===k)
  return rows.map(n=>note(n,b,edit)).join('')+(rows.length&&edit?btn('do:choose/'+k+'/none','Оставить под вопросом','line'):'')
}
function sheet(b,a){
  if(b.lens!=='book')return '<div class="sheet">'+perspective(b)+'<div>'+b.records.map(n=>note(n,b)).join('')+'</div></div>'
  const plan=a[side],last=b.decisions.filter(c=>c.k===side).at(-1)
  return `<div class="sheet"><div class="eyebrow">Выход ${roman[v]} · сравнение источников</div>
    <h2>${names[side]} ход</h2><p>Кто видел проход и на чём основана запись</p>
    <div class="cols">${[false,true].map(f=>`<div><h3 class="${f?'violet':'green'}">${f?'Со стороны':'В отряде'}</h3>
      ${plan.rows.filter(n=>n.foreign===f).map(n=>note(n,b,v===3)).join('')||'<p class="block">Нет записей</p>'}</div>`).join('')}</div>
    <div class="card"><div class="row"><b>Решение капитана</b><small>${last?stamp(last):''}</small></div>
    <p>${plan.pick?plan.pick.author+' · '+stateText[plan.pick.state]:'Нет выбранного свидетельства'}</p>
    ${v===3&&plan.pick?btn('do:choose/'+side+'/none','Оставить под вопросом','line'):''}</div>
    ${btn('log','Показать все записи и решения '+icon('arrow'),'text')}</div>`
}
function perspective(b) {
  const title={guide:b.who+' · личный лист',mage:'Лада · обереги',outside:'Полученные сведения',eyes:'Прямой обзор',rear:'У капитана',book:'Карта капитана'}[b.lens]
  const desc={guide:b.who==='Яра'?'Яра получила поручение. У неё нет личных замеров Тихона.':'Проводник записывает пройденные отрезки. Личный лист может опережать доклад.',
    mage:'Держит оберег. Успела отметить стоянку, пока давление ослабло. Линии пути нет.',
    outside:'Чужие сообщения хранятся отдельно. Принятая правка остаётся чужой.',
    rear:'Капитан и Лада остались у зарубки. Дальний поворот вне их обзора.',
    eyes:(b.contact?b.who+' впереди. Взгляд не передаёт доклад.':'Группа у зарубки. Память скрыта.')+' До 60 м, до первой преграды.'}[b.lens]
  return '<h3>'+title+'</h3><p>'+desc+'</p>'
}
function perspectiveEye(name){return name==='eyes'||name==='rear'}
function mapPanel(b,a) {
  const labels=[['book','Капитан'],['guide','Проводник'],['mage','Маг'],['outside','Чужие'],['eyes',icon('eye')+'Сейчас']]
  return `<div class="panel"><div class="versions">${['Первый путь','Возвращение','У развилки'].map((s,i)=>toggle('v:'+(i+1),'<i>'+roman[i+1]+'</i><span>'+s+'<small>День '+[1,12,19][i]+' · '+['к озеру','осмотр плиты','сейчас'][i]+'</small></span>',v===i+1)).join('')}</div>
    <div class="person">${labels.filter(([k])=>k!=='eyes'||v===3).map(([k,s])=>toggle('lens:'+k,s,lens===k||(k==='eyes'&&lens==='rear'))).join('')}<span class="date">${stamp(b.time)}</span></div>
    ${mode==='ledger'&&!perspectiveEye(lens)?sheet(b,a):`<div class="surface">
    <canvas aria-label="Полевая схема. Восток сверху. Все свидетельства доступны в записях."></canvas>
    <div class="zoom">${btn('minus','−','','aria-label="Отдалить"')}${btn('reset',Math.round(zoom*100)+'%','','title="Вернуть масштаб"')}${btn('plus','+','','aria-label="Приблизить"')}</div></div>
    <div class="legend">${perspectiveEye(lens)?'<span class="green">В поле зрения</span><span>Только текущий взгляд</span>':`
    <span><i class="swatch"></i>Этот выход</span><span><i class="swatch old"></i>Раньше</span><span><i class="swatch claim"></i>Предположение</span><span><b class="violet">?</b> Тупик под вопросом</span><span><strong>×</strong>Завал</span>`}
    <span class="fill"></span>${btn('log',icon('book')+'Записи','text')}</div>`}
    </div>`
}
function routes(b,a){
  return '<div class="options">'+['west','east'].filter(k=>a[k].rows.length).map(k=>{
    const p=a[k],color=p.blocked?'rose':p.ready?'green':p.conflict?'violet':''
    return toggle('side:'+k,`<b>${names[k]}</b><small class="${color}">${p.conflict?'Спор · ':''}${p.status}</small>`,side===k)
  }).join('')+'</div>'
}
function aside(b,pers,a){
  const p=a[side],c=b.contact
  if(v<3)return `<div class="eyebrow">Архив · выход ${roman[v]}</div><h2>${v===1?'Первый проход':'Плита у развилки'}</h2>
    <p>${v===1?'К озеру прошли с запада. Другой вход на лист не попал.':'Тихон отметил тупик. Капитан сохранил своё сомнение на полях.'}</p>
    ${lens==='book'?routes(b,a)+ledger(b,side,false):'<div class="block">'+perspective(pers)+'</div>'}
    <div class="block stack">${btn('v:3','Вернуться к выходу III','strong')}${btn('log','Открыть архивные записи','line')}</div>`
  if(b.intent)return `<div class="eyebrow">План принят</div><h2>${b.intent.k==='home'?'Назад к стоянке':names[b.intent.k]+' ход'}</h2>
    <p>План на ${fmt(b.intent.seconds)}. Запас после возвращения ${fmt(b.intent.margin)}.</p>
    <p class="block">Приказ записан. Исполнение остаётся за пределами пробы.</p><p class="block">Последняя запись о жиле относится к первому выходу.</p>${note(b.records.filter(n=>n.k==='guard').at(-1),b)}<p>Прежний осмотр не гарантирует безопасность стоянки.</p>
    <div class="stack block">${btn('undo','Вернуться к выбору','strong')}${btn('cases','Другой опыт','line')}</div>`
  const info=lens==='book'?'':`<div class="card">${perspective(pers)}
    ${c&&perspectiveEye(lens)?'<div class="chips">'+toggle('lens:eyes','Впереди',lens==='eyes')+toggle('lens:rear','У зарубки',lens==='rear')+'</div>':''}
    ${perspectiveEye(lens)?`<p class="green">${!c||lens==='rear'?'Камень закрывает дальние ходы.':Object.values(pers.vision.cells).includes(5)?'Впереди завал.':c.full?'Вижу отметку у воды.':'За плитой есть продолжение.'}</p>`:
    pers.records.length?note(pers.records.at(-1),pers,false,false):'<p>Лист пуст.</p>'}
    ${c?btn('lens:book','К карте капитана '+icon('arrow'),'text'):''}</div>`
  if(c)return `${info}<div class="${info?'block':''}"><div class="eyebrow">Отряд разделён</div>
    <h2>${b.who} впереди</h2><p>${names[c.k]} ход · ${c.full?'дальняя проверка':'поворот'}</p>
    <div class="block row"><b class="${c.radio?'green':'rose'}">${c.radio?'Связь есть':'Связи нет'}</b>
    ${btn('do:link',c.radio?'Прервать связь':'Восстановить','line')}</div>
    <p class="block">${c.sent?'Доклад получен. '+a[c.k].hint:'Доклада у капитана нет. Смена взгляда не переносит запись.'}</p>
    <div class="block stack">${!perspectiveEye(lens)?btn('lens:eyes',icon('eye')+'Глазами проводника','line'):''}
    ${c.sent?'':btn('do:signal','Передать доклад','line',c.radio?'':'disabled')}
    ${btn('do:back','Вернуть к отряду · '+c.span+' с','strong')}</div>
    <p class="small block">Резерв с учётом сбора · ${fmt(a.reserve)}. При встрече лист сверят один раз.</p></div>`
  if(info)return info+`<div class="block stack">${btn('log','Все записи этого листа','line')}${btn('lens:book','Продолжить за капитана','strong')}</div>`
  const focus=p.seen||p.pick||p.rows[0]
  const sample=p.rows.length<=2?p.rows:[focus,[...p.rows].reverse().find(x=>x!==focus)]
  const proof=!!p.seen
  const heading=`<div class="eyebrow">Решение капитана</div><h2>До жилы и обратно</h2><p>Выберите ход${mode==='map'?' на схеме или ниже':''}. Осмотр жилы займёт 2 минуты.</p>`
  const metrics=`<div class="metrics"><div><small>До срока</small><b>${a.reserve} с</b></div><div><small>Весь план</small><b>${p.seconds?'≈ '+p.seconds+' с':'—'}</b></div>
    <div><small>Остаток</small><b class="${p.margin===null?'':p.margin<0?'rose':'green'}">${p.margin===null?'—':p.margin+' с'}</b></div></div>`
  const task=p.ready?btn('do:order/'+side,'Принять путь к жиле '+icon('arrow'),'strong'):
    p.bend?btn('do:deep/'+side,icon('nav')+'До берега и назад · '+a.far+' с','strong',p.enough?'':'disabled'):
    proof?'':btn('do:send/'+side,icon('nav')+'Проверить поворот · '+a.near+' с','strong',p.enough?'':'disabled')
  return heading+routes(b,a)+metrics+
    `<div class="row"><b class="${p.conflict?'violet':p.blocked?'rose':'green'}">${p.conflict?'Расхождение':p.status}</b>
    ${btn('evidence','Сверить · '+p.rows.length+' '+icon('arrow'),'text')}</div>
    ${sample.filter(Boolean).map(n=>note(n,b,false,false)).join('')}
    <div class="block"><p class="hint">${p.hint}${p.ready?' Запас жилы не проверен.':''}</p><div class="stack">${task}
    ${btn('do:order/home',icon('camp')+'К стоянке · '+a.home+' с','line')}</div></div>
    <div class="row block"><span class="pill">${icon('nav')}${b.who} · проводник</span>${btn('math','Расчёт времени','text')}</div>`
}
function display(){
  const b=game.view(v),pers=game.view(v,lens),a=advice(b)
  if(!a[side].rows.length) side='west'
  const controls=v===3&&!b.intent
  page.innerHTML=`<div class="mast"><header><div class="title"><span>${icon('crest')}</span><div><div class="eyebrow">Доля искателя</div><h1>Карта капитана</h1></div></div>
    <div class="tabs">${toggle('mode:map',icon('atlas')+'Схема',mode==='map')}${toggle('mode:ledger',icon('book')+'Сверка',mode==='ledger')}</div>
    <div class="tools">${tool('cases','list','Опыты',false)}${tool('save','save','Сохранить')}${tool('load','restore','Открыть')}${btn('help','?','tool','aria-label="Помощь" title="О пробе"')}</div>
    </header></div>
    <main><div class="left">${mapPanel(pers,a)}
    <div class="bottom">${controls?btn('market',icon('trade')+'Обмен и покупка','line')+btn('team',icon('nav')+'Отряд','line')+btn('do:wait',icon('hour')+'Ждать 120 с','line',b.contact||a.reserve<a.home+120?'disabled':''):''}
    <span class="fill"></span>${btn('help','Как читать карту','text')}</div></div>
    <aside class="panel">${aside(b,pers,a)}</aside></main>
    <footer><div class="row"><span>Устье · Cavern14 · участок D–G</span><span>Проба 06 · правила карты и цены условны</span></div></footer>`
  paint()
}
function paint(){
  const canvas=$('canvas')
  if(!canvas)return
  drawChart(canvas,game.view(v,lens),side,zoom,pan)
  canvas.style.cursor=zoom>1?'grab':'auto'
  canvas.style.touchAction=zoom>1?'none':'pan-y'
}
function popup(title,body){
  modal.innerHTML='<div class="row"><h2 id="modalTitle">'+title+'</h2>'+btn('close','×','','aria-label="Закрыть"')+'</div><section>'+body+'</section>'
  if(!modal.open)modal.showModal()
  modal.scrollTop=0
}
function expMenu(){
  popup('Начать опыт',`<p>Новый опыт заменит текущий. Сохранённый лист останется. У всех миров одинаковая исходная карта.</p>
    <div class="chips">${['Вслепую','Мир А','Мир Б','Мир В'].map((s,i)=>toggle('world:'+(i-1),s,testWorld===i-1,'line')).join('')}</div>
    ${scenarios.map(([title,text],i)=>`<div class="card"><div class="row"><b>${title}</b>${btn('run:'+i,'Начать '+icon('arrow'),'text')}</div><p>${text}</p></div>`).join('')}`)
}
function panels(id){
  const b=game.view(v),pers=game.view(v,lens),a=advice(b),p=a[side]
  const bought=b.records.some(n=>n.foreign&&n.k==='east'),met=b.records.some(n=>n.foreign&&n.k==='west')
  switch(id) {
    case 'cases':testWorld=-1;expMenu();break
    case 'help':popup('Как читать карту',`<h3>1. Сравните выходы</h3><p>На первом листе Тихон пропустил развилку. Во втором выходе он счёл плиту тупиком. Вернитесь в III и откройте «Сверку». Выбранное свидетельство меняет оценку пути.</p>
      <h3>2. Проверьте сомнение</h3><p>Укажите ход и отправьте проводника. Взгляните его глазами, отключите связь. Капитан получит лист после доклада или при встрече. Первый осмотр касается только поворота.</p>
      <h3>3. Примите решение</h3><p>После подтверждения поворота можно послать того же человека до берега. Проверьте остаток времени. Без свежего сквозного прохода доступен только план возврата.</p>
      <h3>Как устроена проба</h3><p>Восток наверху. Кнопки масштаба приближают записи, карту можно тянуть при увеличении. Зелёный след относится к показанному выходу. Цвет лаванды и точки обозначают предположения, знак вопроса отмечает сомнительный тупик, крест — замеченный завал.</p>
      <p>Меню «Опыты» даёт три скрытых расстановки. Переключение вида между схемой и сверкой не расходует время. Сохранение ручное, один лист в этом браузере для этого файла.</p>`);break
    case 'evidence':popup(names[side]+' ход',ledger(b,side,true));break
    case 'market':popup('У зарубки',`<p>Здесь остановились артель и дозорный. Их сведения попадут в отдельный лист. В кошеле ${bought?8:12} медяков.</p>
      <div class="card"><h3>Чертёж артели «Соль»</h3><p>Поправка к восточному ходу. Записана два дня назад.</p>
      ${btn('do:buy',bought?'Уже куплено':'Купить за 4 медяка','line',bought?'disabled':'')}</div>
      <div class="card"><h3>Встреча с Мироном</h3><p>Отдать замер общего хода, 73 м, за сведения о западном ходе и стоянке. Отметку жилы оставим при себе.</p>
      ${btn('do:meet',met?'Уже обменялись':'Обменяться','line',met?'disabled':'')}</div>`);break
    case 'team':popup('Листы отряда',`<p>У зарубки капитан и Лада. ${b.contact?b.who+' проверяет ход.':'Проводник рядом.'}</p>
      <div class="card"><h3>${b.who} · проводник</h3><p>Разведка и замеры пути. После смены переданные листы остаются у капитана. Яра впервые здесь и тратит на сверку меток ещё 40 с за вылазку.</p>
      <div class="chips">${btn('lens:guide','Личный лист','line')}${btn('do:replace',b.who==='Яра'?'Яра в отряде':'Сменить на Яру','line',b.who==='Яра'||b.contact?'disabled':'')}</div></div>
      <div class="card"><h3>Лада · маг</h3><p>Поддерживает оберег. В дороге руки заняты.</p>${btn('lens:mage','Личный лист','line')}</div>`);break
    case 'math':popup('Запас времени',`<p>До условного срока оставалось 1 180 с. На проверки и ожидание уходит ${b.elapsed+b.back} с. Группа в этой пробе планирует по шагам проводника при 1 м/с.</p>
      <div class="card"><h3>${names[side]} ход</h3><p>${p.seconds?'Оценка на листе — '+p.pick.metres+' м в одну сторону. Туда и обратно '+(2*p.pick.metres)+' с.':'Нет принятой оценки сквозного пути.'}</p>
      <p>Осмотр жилы 120 с. От зарубки до стоянки 73 + 116 = ${a.home} с.</p>
      <p>${p.seconds?'Весь план ≈ '+p.seconds+' с. Остаток '+p.margin+' с.':'Можно вернуться к стоянке.'}</p></div>
      <p>Время разведки фиксировано с учётом сбора. За поворот ${a.near/2} + ${a.near/2} с, к воде ${a.far/2} + ${a.far/2} с. Проводник идёт налегке. Яра тратит по 20 с в каждую сторону на сверку меток. Выбрать путь к цели можно после свежего доклада о проходе с неотрицательным остатком.</p>
      <p>Это оценка по листам. Она ничего не обещает о запасе жилы, безопасности, грузе или физической проходимости.</p>`);break
    case 'log':popup('Записи · '+roman[v],`<p>${({book:'Копии у капитана',guide:b.who,eyes:'Текущий обзор не создаёт постоянных записей.',rear:'Наблюдения у зарубки остаются при капитане.',mage:'Лада',outside:'Со стороны'})[lens]}</p>
      ${pers.records.slice().reverse().map(n=>note(n,pers)).join('')}
      ${pers.shared.map(s=>'<h3>Отдали при обмене</h3><p>'+stamp(s)+' · '+s.to+' получил замер общего хода, '+s.metres+' м. Жилу не передавали.</p>').join('')}
      ${pers.decisions.length?'<h3>Решения по ходам</h3>'+pers.decisions.filter(n=>['west','east'].includes(n.k)).reverse().map(n=>{
        const src=pers.records.find(r=>r.id===n.id)
        return '<p>'+stamp(n)+' · '+names[n.k]+' · '+(src?src.author+', '+stateText[src.state]:'Под вопросом')+'</p>'
      }).join(''):''}`);break
  }
}
function storeGame(){
  const raw=JSON.stringify({data:game.save(),v,lens,mode,side,zoom,pan})
  volatile=raw
  try {localStorage.setItem(key,raw);toast('Сохранено в этом браузере')}
  catch{toast('Браузер запретил запись. Копия доступна до закрытия страницы.')}
}
function restoreGame(){
  let raw=volatile
  if(!raw)try{raw=localStorage.getItem(key)}catch{}
  if(!raw){toast('Нет сохранённого листа');return}
  try{
    const j=JSON.parse(raw)
    if(!['map','ledger'].includes(j.mode)||!['book','guide','mage','outside','eyes','rear'].includes(j.lens)||
       !['east','west'].includes(j.side)||![1,2,3].includes(j.v)||![1,1.25,1.5,1.75,2].includes(j.zoom)||
       !Array.isArray(j.pan)||j.pan.length!==2||!j.pan.every(Number.isFinite))throw Error()
    game=reopen(fixture,j.data)
    ;({v,lens,mode,side,zoom,pan}=j)
    display()
    toast('Лист открыт')
  }catch{toast('Не удалось прочитать лист')}
}
function handle(a){
  const [type,x]=a.split(':')
  if(type==='world'){testWorld=+x;expMenu();return}
  if(modal.open){modal.close();modal.replaceChildren()}
  if(type==='close')return
  $('#notice').hidden=true
  if(['cases','market','help','team','evidence','log','math'].includes(type)){panels(type);return}
  if(type==='save'){storeGame();return}
  if(type==='load'){restoreGame();return}
  if(type==='run'){
    const [,,tape,k]=scenarios[+x]
    game=campaign(fixture,testWorld<0?Math.floor(Math.random()*3):testWorld,tape)
    v=3;lens='book';side=k;zoom=1;pan=[0,0]
  }
  if(type==='undo'){
    const j=JSON.parse(game.save())
    game=campaign(fixture,j.seed,j.tape.slice(0,-1))
  }
  if(type==='v'){v=+x;lens='book';zoom=1;pan=[0,0]}
  if(type==='lens'){lens=x;zoom=1;pan=[0,0];if(perspectiveEye(x))mode='map'}
  if(type==='mode'){mode=x;if(perspectiveEye(lens))lens='book'}
  if(type==='side')side=x
  if(['plus','minus','reset'].includes(type)){
    zoom=type==='reset'?1:Math.max(1,Math.min(2,zoom+(type==='plus'?.25:-.25)))
    if(zoom===1)pan=[0,0]
    clampPan()
  }
  if(type==='do'){
    game.act(x)
    if(x!=='link')lens='book'
    if(x==='buy'||x==='replace')side='east'
    if(x==='meet')side='west'
    if(x==='meet')toast('Получены слух об обвале и запись о следах у стоянки')
    if(x==='signal')toast('Копия доклада у капитана')
    if(x==='back')toast('Отряд снова вместе. Записи сверены.')
    if(x.startsWith('send')||x.startsWith('deep')){zoom=1;pan=[0,0]}
  }
  display()
}
document.addEventListener('click',event=>{
  const hit=event.target.closest('button[data-a]')
  if(!hit)return
  const a=hit.dataset.a
  handle(a)
  if(!modal.open&&event.detail===0)document.querySelector('[data-a="'+a+'"]')?.focus({preventScroll:true})
})
function clampPan(){
  pan=pan.map((u,i)=>Math.sign(u)*Math.min(Math.abs(u),(zoom-1)*(i?285:480)))
}
function routeHit(e){
  if(e.target.tagName!=='CANVAS'||zoom!==1||lens!=='book'||v!==3)return
  const b=game.view()
  if(b.contact||b.intent)return
  const rect=e.target.getBoundingClientRect()
  const x=(e.clientX-rect.x)*960/rect.width,y=(e.clientY-rect.y)*570/rect.height
  if(x>294&&x<480&&Math.abs(y-116)<26)return 'east'
  if(x>294&&x<480&&Math.abs(y-445)<26)return 'west'
  const context=e.target.getContext('2d')
  context.lineWidth=28
  const hit=b.records.find(n=>{
    if(!['west','east'].includes(n.k)||!n.line)return false
    const path=new Path2D()
    for(const [a,d] of n.line)path.lineTo((d-55)*7.25+20,(197-a)*7.25+11)
    return context.isPointInStroke(path,x*2,y*2)
  })
  return hit?.k
}
document.addEventListener('click',e=>{
  const k=routeHit(e)
  if(k)handle('side:'+k)
})
let drag=null,scheduled=false
document.addEventListener('pointerdown',e=>{
  if(e.target.tagName!=='CANVAS'||zoom===1)return
  e.target.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,...pan]
})
document.addEventListener('pointermove',e=>{
  if(!drag&&zoom===1&&e.target.tagName==='CANVAS')e.target.style.cursor=routeHit(e)?'pointer':'auto'
  if(!drag||!$('canvas'))return
  const scale=960/$('canvas').getBoundingClientRect().width
  pan=[drag[2]+(e.clientX-drag[0])*scale,drag[3]+(e.clientY-drag[1])*scale]
  clampPan()
  if(!scheduled){scheduled=true;requestAnimationFrame(()=>{paint();scheduled=false})}
})
for(const event of ['pointerup','pointercancel','lostpointercapture'])document.addEventListener(event,()=>drag=null)
display()
document.currentScript.remove()
