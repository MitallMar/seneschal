const tabs={chart:['atlas','Схема'],crew:['nav','Отряд'],review:['book','Сверка'],archive:['restore','Архив'],scout:['eye','Разведка'],market:['trade','Торги'],passage:['camp','Переход'],dara:['hour','Дара'],years:['list','Летопись']}
const drawTabs={chart:mapDesk,crew:crewDesk,review:reviewDesk,archive:archiveDesk,scout:scoutDesk,market:marketDesk,passage:passageDesk,dara:daraDesk,years:historyDesk}
function menuButton(a,id,title,visible=false){
  return btn(a,icon(id)+'<span class="'+(visible?'actionLabel':'wide')+'">'+title+'</span>','tool',false,title)
}
function display(){
  const b=current()
  if(!b.rows[ui.k]&&!b.sight.mouths.includes(ui.k))ui.k=b.sight.mouths[0]||Object.keys(b.rows)[0]||'inner'
  if(ui.tab==='review'&&!b.rows[ui.k])ui.k=Object.keys(b.rows)[0]||ui.k
  if(ui.tab==='scout'&&!b.away&&!b.sight.mouths.includes(ui.k)&&b.sight.mouths.length)ui.k=b.sight.mouths[0]
  if(ui.tab==='market'&&!b.sight.mouths.includes(ui.k)&&b.sight.mouths.length)ui.k=b.sight.mouths[0]
  const mast='<div class="mast"><header><div class="title"><span>'+icon('crest')+'</span><div><div class="eyebrow">Доля искателя</div><h1>Карта капитана</h1></div></div>'+
    '<div class="here"><span><b>'+MAPS[b.map]+'</b><small>'+TIERS[b.tier].title+' · '+money(b.coins)+'</small></span></div>'+
    '<div class="tools">'+menuButton('cases','list','Опыты',true)+menuButton('save','save','Сохранить')+menuButton('load','restore','Открыть')+btn('help','?','tool',false,'Как играть')+'</div></header></div>'
  const nav='<div class="mast"><nav class="headings" aria-label="Разделы">'+Object.entries(tabs).map(([k,[id,title]])=>toggle('tab:'+k,icon(id)+title,ui.tab===k,'')).join('')+'</nav></div>'
  let banner=''
  if(!['years','dara'].includes(ui.tab)){
    if(b.away&&!['chart','scout'].includes(ui.tab))banner='<div class="ribbon callout">Разведчики в пути. '+smallBtn('tab:scout','К поручению')+'</div>'
    if(b.run&&!['passage','chart'].includes(ui.tab))banner='<div class="ribbon callout">Переход остановлен. '+smallBtn('tab:passage','К решению')+'</div>'
    if(b.lost&&!['chart','scout'].includes(ui.tab))banner='<div class="ribbon callout">Положение под вопросом. '+smallBtn('tab:chart','Сверить позицию')+'</div>'
  }
  canvasPack=[]
  const body=drawTabs[ui.tab](ui.tab==='dara'&&ui.lens==='eyes'?model({lens:'eyes'}):b)
  page.innerHTML=mast+nav+'<main>'+banner+body+'</main>'+
    '<footer><div class="row"><span>Устье · 06 / II · '+MAPS[b.map]+' · зерно '+b.seed+'</span><span>Правила, сроки и цены экспериментальные · '+linkBtn('help','Об опыте')+'</span></div></footer>'
  paint()
  const navEl=$('.headings'),active=$('.headings button[aria-pressed=true]')
  navEl.scrollLeft=active.offsetLeft-navEl.clientWidth/2+active.offsetWidth/2
}
function menuCases(){
  const n=nextScenario
  popup('Начать новый опыт','<p>Заменит текущий поход. Ручное сохранение останется доступно. История Дары и летопись работают со своими часами.</p>'+
    '<div class="half">'+field('Участок',select('case.map',MAPS,n.map))+field('Пояс',select('case.tier',Object.fromEntries(Object.entries(TIERS).map(([k,q])=>[k,q.title])),n.tier))+
    field('Зерно наблюдений',select('case.seed',{3417:3417,1847:1847,7049:7049},n.seed))+
    field('Расстановка преград',select('case.world',{blind:'Вслепую',A:'Мир А',B:'Мир Б',C:'Мир В'},n.world))+'</div>'+
    field('Ситуация',select('case.scenario',SAMPLES,n.scenario))+
    (n.scenario==='exercise'?field('Ошибка на обратном шаге',select('case.fault',Object.fromEntries(Object.entries(MISTAKES).slice(1)),n.fault)):'')+
    '<p class="minor">Верхние планы сохраняют топологию. Скрытые обвалы удобнее проверять на глубине. Зерно меняет записи, буква мира меняет скрытые условия.</p>'+
    primary('new','Начать'))
}
function exerciseMenu(){
  popup('Ошибка на обратном пути','<p>Отряд уже побывал у озера. Выберите, в чём ошибётся проводник при возвращении к зарубке. Остальные снимают путь самостоятельно. Начнётся отдельный опыт на той же карте.</p>'+
    '<div class="half">'+Object.entries(MISTAKES).slice(1).map(([k,t])=>btn('error:'+k,t,'line')).join('')+'</div>')
}
function guideMenu(){
  popup('Тихона сменит Яра','<p>Всё уже переданное останется на общей карте. Личные замеры сменщик начинает заново. Для проверки утраты верните разведчика без передачи листа.</p>'+
    stack(primary('guide:share','Сверить перед уходом')+line('guide:leave','Уйти с личным листом')+line('guide:death','Проверить утрату при гибели')))
}
function papers(b){
  let q=ui.tab==='archive'&&ui.version>=0?model({version:ui.version}):ui.lens==='personal'?model({lens:'personal',writer:ui.writer}):b
  if(ui.lens==='eyes'){
    popup('Текущий осмотр','<p>Этот взгляд сам по себе не передаёт лист. Откройте личные записи или вернитесь к карте капитана.</p>');return
  }
  popup('Листы и метки','<p>'+q.records.length+' записей. Даты указаны по игровому календарю.</p>'+q.records.slice().reverse().map(n=>paper(n,{summary:true})).join(''))
}
function help(){
  popup('Как вести карту','<h3>Первая развилка</h3><p>На столе лежат сведения двух выходов. Нажмите на западный ход или его кнопку. В «Сверке» проверьте шаги проводника и перекупщика. Привычные метки помогают опознать место, но проход мог закрыться.</p>'+
    '<h3>Как растёт знание</h3><p>«Схема» позволяет идти по видимому устью. На восток указывает верхний луч компаса. На увеличенном листе можно тянуть карту. В «Слоях» совместите чужие замеры, угрозы и дороги к выбранной цели. Золотом показаны допустимые по вашим листам пути. Знак ! ставят у участка по докладу, его точное место нужно уточнять. «Отряд» показывает шесть личных листов. Смена условий меняет следующие записи. В «Архиве» можно вернуться к старому решению.</p>'+
    '<h3>Что видит капитан</h3><p>Отправьте разведку, посмотрите глазами передового и отключите связь. Его личный лист может опережать общий. Подтверждение поворота не открывает дорогу до конца. Для поиска обхода выберите два видимых устья. Сравните метку за вторым с искомым знаком. Оставить личный лист у разведчика можно при возвращении.</p>'+
    '<h3>Торги и переход</h3><p>Покупайте один документ или отдавайте только выбранную запись. Условия ускоренного перехода задаются отдельно. При расхождении отряд останавливается. Вес, травма, расписание и цены служат для опыта.</p>'+
    '<h3>Что принято и что проверяется</h3><p>Обзор людей и передача сведений разделены. Устойчивые места могут пережить перестройку подходов. Автор предложил попробовать слои. Способы сверки, сроки годности, состав листов и точные цены выбраны для испытания.</p>'+
    '<h3>Самостоятельные опыты</h3><p>«Дара» использует свои сроки и заменяемые сообщения. «Летопись» сравнивает распространение карт между отрядами. В «Опытах» можно начать с пустого листа. При открытии расстановка выбирается вслепую.</p>'+
    '<p>Ручное сохранение занимает один отдельный слот для этого файла в браузере. Открытие файла само по себе не меняет сохранение.</p>')
}
function archiveLogs(b){
  popup('Походный журнал','<h3>События</h3>'+b.events.slice().reverse().map(n=>'<p><small>'+stamp(n.t)+'</small><br>'+esc(n.text)+'</p>').join('')+
    '<h3>Принятые решения</h3>'+(b.decisions.slice().reverse().map(n=>'<p><small>'+stamp(n.t)+'</small><br>'+esc(ROUTES[n.k]||'Выход '+(n.version+1))+' · '+decisionNames[n.mode]+(n.id?' · '+esc(n.id):'')+'</p>').join('')||empty('Ручных решений ещё нет.')))
}
const storageKey='ustye/charts/atlas2/version1'
function saveLab(){
  const raw=JSON.stringify({s:serialize(game),ui})
  ram=raw
  try{localStorage.setItem(storageKey,raw);toast('Сохранено в этом браузере')}
  catch{toast('Браузер запретил запись. Копия доступна до закрытия вкладки.')}
}
function loadLab(){
  let raw=ram
  if(!raw)try{raw=localStorage.getItem(storageKey)}catch{}
  need(raw,'Сохранённого похода пока нет')
  const parsed=JSON.parse(raw)
  const next=reopen(parsed.s)
  need(Object.hasOwn(tabs,parsed.ui.tab))
  const prior=[game,ui]
  try{
    game=next;ui={...newInterface(),...parsed.ui}
    display()
  }catch{[game,ui]=prior;throw Error('Лист повреждён')}
  toast('Поход открыт')
}
function resetZoom(){ui.zoom=1;ui.pan=[0,0]}
function tab(name){
  ui.tab=name;ui.lens='captain';resetZoom()
  window.scrollTo(0,0)
}
function setScenario(options){
  game=newLab(options);ui=newInterface()
  const type=options.scenario
  if(['exercise','mistake'].includes(type)){ui.k=type==='exercise'?'west':'neck';tab('review')}
  else if(type==='old'){ui.version=0;tab('archive')}
  else if(type==='dara')tab('dara')
  else if(type==='trade'){ui.bench='journal';tab('market')}
  else if(type==='pass'||type==='returning')tab('passage')
  else tab('chart')
}
function mutate(action,...args){game=command(game,action,...args)}
function onClick(code){
  const [type,x,y]=code.split(':')
  const b=current()
  hideDialog();$('#notice').hidden=true
  switch(type){
    case 'close':return
    case 'save':saveLab();return
    case 'load':loadLab();return
    case 'help':help();return
    case 'cases':
      nextScenario={...nextScenario,world:'blind',map:b.map,tier:b.tier,seed:b.seed}
      menuCases();return
    case 'new':
      setScenario({...nextScenario,world:nextScenario.world==='blind'?blindWorld():nextScenario.world});break
    case 'preset':setScenario({map:b.map,tier:b.tier,seed:b.seed,scenario:x,world:blindWorld()});break
    case 'old':setScenario({map:b.map,tier:b.tier,seed:b.seed,scenario:'old',world:blindWorld()});break
    case 'tab':tab(x);break
    case 'logs':archiveLogs(b);return
    case 'papers':papers(b);return
    case 'k':ui.k=x;break
    case 'writer':ui.writer=+x;break
    case 'lens':ui.lens=x;resetZoom();break
    case 'layer':
      need(['layers','alerts','alternates'].includes(x));ui[x]=!ui[x];break
    case 'zoom':
      ui.zoom=+x?clamp(ui.zoom+.25*Number(x),1,2.5):1;clampPan();break
    case 'audit':auditCrew(b);return
    case 'personal':tab('chart');ui.lens='personal';break
    case 'pressure':mutate(type,x);break
    case 'guideMenu':guideMenu();return
    case 'guide':mutate('guide',x);toast('Яра приняла дежурство');break
    case 'walk':case 'retreat':case 'locate':
      mutate(type,x);ui.lens='captain';resetZoom()
      if(type==='walk')ui.k=x
      toast(current().events.at(-1).text);break
    case 'exercises':exerciseMenu();return
    case 'error':setScenario({map:b.map,tier:b.tier,seed:b.seed,scenario:'exercise',fault:x});break
    case 'decide':mutate(type,ui.k,x,y);toast(current().events.at(-1).text);break
    case 'current':ui.version=-1;break
    case 'restore':mutate(type,+x);ui.version=-1;toast('Выбор восстановлен. Новые листы сохранены.');break
    case 'age':ageTable();return
    case 'depart':mutate('depart',ui.days||30,ui.ink||'ink');ui.version=-1;ui.k='inner';tab('chart');break
    case 'job':ui.job=x;break
    case 'send':mutate('send',ui.job,ui.k,ui.pair,ui.radio,ui.problem,document.querySelector('[data-pick="alternate"]')?.value);ui.lens='captain';resetZoom();break
    case 'patrolSheet':ui.lens='personal';ui.writer=0;break
    case 'team':
      mutate(type,x)
      if(!['radio','wait'].includes(x))ui.lens='captain'
      if(['return','silent'].includes(x))tab('chart')
      break
    case 'bench':ui.bench=x;break
    case 'buy':mutate(type,x,ui.k);toast(current().events.at(-1).text);break
    case 'sell':case 'exchange':mutate('sell',x,ui.buyer,type==='exchange');toast(current().events.at(-1).text);break
    case 'verify':mutate(type,x);toast(current().events.at(-1).text);break
    case 'value':priceReview();return
    case 'start':mutate(type,x);toast(current().events.at(-1).text);break
    case 'resume':mutate(type,x);if(x==='manual')tab('chart');break
    case 'contract':
      popup('Обмен с другими опытами','<p>Событие, решение и исход. Часы в игровых секундах.</p><pre>'+esc(JSON.stringify({event:b.dara.event,decision:b.dara.choice,resolution:b.dara.resolution},null,2))+'</pre>');return
    case 'dara':mutate('dara',x,y);ui.lens='captain';break
    case 'resetDara':mutate('request',REQUEST,b.dara.deadline-b.dara.event.delivered_at_s);ui.lens='captain';break
    case 'daraEyes':ui.lens='eyes';break
    case 'daraBook':ui.lens='captain';break
    case 'historyHelp':historyHelp();return
    case 'history':ui.history.policy=x;break
    default:throw Error('Нет такого действия')
  }
  display()
}
function onPick(k,v){
  if(k.startsWith('case.')){
    const name=k.slice(5);nextScenario[name]=name==='seed'?Number(v):v
    if(name==='scenario')menuCases()
    return
  }
  if(k.startsWith('hist.')){
    const name=k.slice(5)
    ui.history[name]=name==='map'?v:Number(v)
    ui.history.year=Math.min(ui.history.year,ui.history.span)
  }else if(k==='cart')mutate('cart',+v)
  else if(k==='policy')mutate('policy',v)
  else if(k==='cargo')mutate('load',+v,current().wounded)
  else if(k==='wounded')mutate('load',current().cargo,!!Number(v))
  else if(k==='limit')mutate('dara','limit',+v)
  else if(['pair','radio'].includes(k))ui[k]=!!Number(v)
  else if(['writer','days','version'].includes(k))ui[k]=Number(v)
  else ui[k]=v
  display()
}
function act(f){
  try{f()}catch(e){if(!modal.open)display();toast(e.message||'Не удалось выполнить действие')}
}
document.addEventListener('click',e=>{
  const hit=e.target.closest('button[data-go]')
  if(hit){
    const code=hit.dataset.go
    act(()=>onClick(code))
    if(!modal.open&&e.detail===0)document.querySelector('[data-go="'+CSS.escape(code)+'"]')?.focus({preventScroll:true})
    return
  }
  if(e.target.hit&&ui.zoom===1&&['chart','review'].includes(ui.tab)){
    const k=hitRoute(e)
    if(k)act(()=>onClick('k:'+k))
  }
})
document.addEventListener('change',e=>{
  const key=e.target.dataset.pick
  if(key)act(()=>onPick(key,e.target.value))
  if(e.target.id==='year')act(()=>{ui.history.year=Number(e.target.value);display()})
})
document.addEventListener('input',e=>{
  if(e.target.id==='year')e.target.parentElement.firstChild.textContent='Год '+e.target.value+' из '+ui.history.span
})
let drag=null
function hitRoute(e){
  const rect=e.target.getBoundingClientRect()
  return e.target.hit((e.clientX-rect.x)*960/rect.width,(e.clientY-rect.y)*558/rect.height)
}
function clampPan(){
  ui.pan=ui.pan.map((n,i)=>Math.sign(n)*Math.min(Math.abs(n),(ui.zoom-1)*(i?279:480)))
}
document.addEventListener('pointerdown',e=>{
  if(!e.target.hit||ui.zoom===1||e.target.closest('button'))return
  e.target.setPointerCapture(e.pointerId)
  drag=[e.clientX,e.clientY,...ui.pan]
})
document.addEventListener('pointermove',e=>{
  if(!e.target.hit||e.target.closest('button'))return
  if(!drag){e.target.style.cursor=ui.zoom>1?'grab':hitRoute(e)?'pointer':'auto';return}
  const scale=960/e.target.getBoundingClientRect().width
  ui.pan=[drag[2]+(e.clientX-drag[0])*scale,drag[3]+(e.clientY-drag[1])*scale]
  clampPan()
  if(!frame)frame=requestAnimationFrame(()=>{paint();frame=null})
})
for(const name of ['pointerup','pointercancel','lostpointercapture'])document.addEventListener(name,()=>drag=null)
display()
document.currentScript.remove()
