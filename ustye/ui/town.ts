import { stampLink } from './keepsake'
import { play } from '../sim/game'
import { residents } from '../sim/settlers'
import { homeButton, houseNotice, rooftops } from './homes'
import { walkers } from './life'
import { artisan } from './lineage'
import { shortStatus } from './shorts'
import { freeDay } from '../sim/master'
import { knowHow, technique } from '../sim/finds'
import { messenger } from './finds'
import { openWord } from '../sim/vows'
import { promiseNotice } from './vows'
import { bidNotice } from './rival'
import { builtPlot, landMessage, sitePin } from './plot'
import { invested } from './locals'
import { eligible } from '../sim/crews'
import type { Site, Work } from '../sim/types'
import { levels, parts, stages } from '../sim/data'
import { crews, d10, numberWord, deposit, did, mark, meetLeft, meetings, month, onBooks, has, opened, shortDate, xpNeed } from '../sim/core'
import { craftSign, places, sell, sites, wares, xpWork } from '../sim/shops'
import { batch, boostPrice, buildPrice, cap, headcount, isMaker, refinery, roomCount, shortage, smithGrade, staff,
  soon, supply, townSize, upkeep, vacancy } from '../sim/town'
import { pending } from '../sim/stories'
import { completedDeal, currentRequest, deliver } from '../sim/contracts'
import { options } from '../sim/people'
import { tideText } from '../sim/maze'
import { ui, run, routes, s, figures, type Screen } from './state'
import { B, C, I, IB, art, aside, bar, chip, cost, count, esc, face, h, item, metric, modal, more, note, rnk,
  schoolCount, shortTeam, siteIcon, siteImage, skillsAvailable, small, split, sub, words, applicants } from './common'
import { audioKey } from './front'
import { logo } from './icons'
const tabs:[Screen,string,string][]=[['town','town','Стан'],['teams','group','Отряды'],['maze','cave','Лабиринт'],['store','box','Снабжение'],['money','cash','Счета'],['book','book','Книга']]
export function header(){
  const q=mark(s),a=s.master,t=s.t
  const mails=pending(s),blocked=figures.free<0,over=!!s.end
  return `<header class="mast dark"><div class="shell">
    ${B('go:town',logo+'<b>Устье</b>','brand','Право на город')}
    <nav aria-label="Основные разделы">${tabs.map(([k,ic,name],i)=>
      B('go:'+k,`${I(ic,20)}<span>${name}</span>${k==='book'?count(mails.length,mails.some(m=>m.due===t)):k==='store'?count(schoolCount()):''}`,'tab'+(ui.screen===k?' chosen':''),name+' · '+(i+1),ui.screen===k?'aria-current="page"':'')).join('')}</nav>
    <div class="tools">
      ${B('open:master',face(s.start.portrait,37)+'<span><b>'+esc(s.start.name)+'</b><small>'+a.level+' ур. '+bar(a.xp,xpNeed(a.level))+'</small></span>'+count(skillsAvailable()),'player','Старшина · умения и опыт')}
      ${audioKey()}${IB('open:guide','help','Как играть','help') }${IB('open:menu','menu','Меню и сохранения','burger',22)}
    </div></div></header>
    <section class="summary"><div class="shell">
    ${B('open:calendar',`<strong>${over?'Итоги осени':d10(t)}</strong><span class="ticks">${Array.from({length:9},(_,i)=>`<i class="${i<t?'past':i===t?'now':''}"></i>`).join('')}</span>`,'almanac',over?'Прожито декад · '+t:'Декада '+(t+1)+' из 9. '+stages[Math.floor(t/3)])}
    ${B('go:money',I('coin',24)+`<span><small>Касса</small><strong>${s.cash}</strong>${s.debt?' <em>−'+s.debt+'</em>':''}</span>`,'balance'+(blocked?' bad':''),'Доходы и расходы · содержание '+upkeep(s)+(deposit(s)?' · занято '+deposit(s):''))}
    ${B('open:charter',`<span class="grow"><small>План · ${month(t)}</small><strong>${s.collected} <em>/ ${q}</em></strong>${bar(s.collected,q,'','',Math.round(figures.likely/25))}</span>`,'quota','План с начала осени · к зиме '+s.quota+'. Светлая полоса — ожидаемый взнос.')}
    ${B('open:meetings',I('quill',22)+`<span><small>Встречи</small><strong>${over?'—':meetLeft(s)} <em>/ ${meetings(s)}</em></strong></span>`,'visits','Личные встречи обновляются через 10 дней')}
    ${B('go:repute',I('rep',23)+`<span><small>Искатели</small><strong>${s.trust.free}</strong></span>`,'honor','Репутация у искателей, жителей, гильдии и владетеля')}
    <div class="time-controls">
      ${!over&&ui.redo.length?IB('redo','undo','Вернуть распоряжение · Y','redo'):''}
      ${!over?IB('undo','undo','Отменить последнее распоряжение · Z',run.draft.length?'':'dim'):''}
      ${B(over?'open:ending':'review',over?'Итоги '+I('scroll',19):'Прожить 10 дней '+I('next',18),'btn primary'+(blocked?' flagged':''),over?'Судьба двора':'Сначала сверить распоряжения · Пробел')}
    </div></div></section>`
}
const zones:Record<Site,string>={
  office:'ellipse(8% 8% at 70% 22%)',inn:'ellipse(11% 12% at 55% 81%)',
  homes:'polygon(21% 5%,53% 2%,61% 8%,55% 19%,48% 26%,34% 26%,26% 20%)',
  forge:'ellipse(8% 10.5% at 81.5% 43.8%)',loom:'ellipse(5.5% 8% at 28% 46.6%)',
  lab:'ellipse(7.5% 10% at 75% 74%)',clinic:'ellipse(7.5% 9% at 90.5% 64%)',
  yard:'ellipse(7.7% 6.5% at 35% 66%)',bath:'ellipse(6.5% 8% at 21.5% 76%)',market:'ellipse(6.5% 7% at 42% 46%)'
}
// Blend the edges where the second painting meets the ground of the first.
const lot=(id:Site)=>{
  const z=zones[id]
  if(z.startsWith('ellipse('))return 'mask-image:radial-gradient(ellipse '+z.slice(8,-1)+', #000 81%, transparent 100%)'
  return 'clip-path:'+z
}
const tagName:Record<Site,string>={office:'Гильдия',inn:'Постой',homes:'Жильё',forge:'Кузня',loom:'Портная',lab:'Алхимик',clinic:'Лечебница',market:'Торг',yard:'Учебный двор',bath:'Бани'}
const activeLayer=(id:Site,q=s)=>q.street[id].level>(['inn','office','homes'].includes(id)?1:0)
function pin(id:Site){
  const p=places[id],w=s.street[id]
  const [x,y]=p.at
  const title=w.level?p.n+' · '+levels[w.level]:p.n+' · открыть за '+buildPrice(s,id)+' мон. и встречу'
  return B('open:site.'+id,`<i>${I(w.level?siteIcon[id]:'plus',18)}</i><b>${tagName[id]}</b>
    ${w.level?'<span>'+levels[w.level]+'</span>':''}${soon(w)?'<em>◆</em>':''}`,
    'pin'+(w.level?'':' bare')+(soon(w)?' new':'')+(w.began===s.t?' fresh':''),
    title+' · '+(soon(w)?'Выберите дело мастера':p.detail),`style="left:${x}%;top:${y}%" aria-label="${title}"`)
}
export function painting(pins:boolean,q=s){
  const frost=q.t>=6&&(!q.end||q.t>6)
  return `<div class="painting${ui.tags?'':' unmarked'}">
    ${art(frost?'frost':'04-stan','scene','Вид на стан и вход в лабиринт у брода')}
    ${sites.filter(id=>activeLayer(id,q)).map(id=>`<div class="art scene" style="background-image:var(--a-${frost?'frost-built':'stan-built'});${lot(id)}"></div>`).join('')}
    ${builtPlot(q)}
    ${ui.motion?walkers(q,frost):''}
    ${pins?`<div class="map-tools">${IB('tags',ui.tags?'eye':'hidden',ui.tags?'Скрыть названия':'Показать названия')}
    ${IB('open:land','window','Рассмотреть панораму')}</div>
    ${sites.map(pin).join('')}${sitePin()}
    ${B('go:maze',I('cave',19)+' <b>Вход</b>','pin mouth','Открыть карту лабиринта','style="left:91%;top:10%"')}
    <div class="ribbon">${I('wave',16)} ${tideText[s.weather]}</div>`:''}</div>`
}
const recordedDay=(n:number)=>n?shortDate(n-1):'1 сен'
export function panorama(n=NaN){
  const draft=run.draft.length>0
  const days=s.t+1+Number(draft)
  const today=days-1
  const step=Number.isInteger(n)&&n>=0&&n<today?n:today
  const now=step===today
  const q=now?s:play({...run,turns:run.turns.slice(0,step)},false)
  const stamps=Array.from({length:days},(_,k)=>k)
  const title=(k:number)=>k===today?(s.end?'Итог':'Сейчас'):recordedDay(k)
  const heading=now?(q.end?(q.t===9?'Ледостав':'Закрытие двора'):d10(q.t)):!step?'Первый день':'После '+recordedDay(step)+'.'
  const noteText=words(['Открыто '+opened(q).length+' из 10',headcount(q)+' / '+roomCount(q)+' мест',numberWord(crews(q).length,'отряд','отряда','отрядов'),numberWord(residents(q).length,'вкладчик','вкладчика','вкладчиков'),q.collected+' в план',rooftops(q)])
  const row=stamps.map(k=>B('replace:land.'+k,title(k),step===k?'on':'',
    k===today?'Ваш стан сегодня':k?'К вечеру '+recordedDay(k)+'.':'До первой подписи',`aria-pressed="${step===k}"`)).join('')
  return modal('Застройка · '+heading,'Устье',
    `<div class="panoramic">
      <div class="pan-view" tabindex="0" aria-label="Панорама стана. Увеличенную карту можно двигать мышью или стрелками.">
        ${painting(false,q)}
      </div>
      <div class="map-tools">
        <button type="button" class="ico panorama-zoom" data-tip="Увеличить. Перемещайте вид мышью или пальцем" aria-label="Увеличить панораму">${I('zoom')}</button>
        ${IB('motion',ui.motion?'pause':'play',ui.motion?'Остановить движение':'Оживить стан')}
      </div>
    </div>
    <div class="date-row">${row}</div>
    <div class="pan-state">${noteText}</div>`,
    (now?B('open:dvor','Войти в семейный двор','btn soft'):B('replace:land','К сегодняшнему дню','btn soft'))+
    B('close','Закрыть','btn primary'),'large-map panorama')
}
export function dvor(){
  const roof=s.effects.some(x=>x.id==='blocked'&&x.until>=s.t)
  return modal('Залог · Дом у брода','Семейный двор',
    art(s.street.inn.level>1?'02-dvor':'01-dvor','full-art')+
    `<p>${roof?'Верхнюю комнату залило. Мать сушит одеяла у печки. Два места придётся пока держать пустыми.':
       s.street.inn.level>1?'У печки спорят, где был поворот к Колоколу. Вашу старую комнату просят сдать сразу до весны.':
        'Рядом с семейным столом лежит связка ключей. На большом ещё видна старая метка отцовского ножа.'}</p>`+
      note('Здесь ночуют искатели. С частью платы за постой мать приходит к вам. Двор растёт, пока у печи есть гости.'),
    B('open:neighbors','Кто пускает корни','link')+(!s.end?B('open:erla','Совет матери','btn soft'):'')+B('open:site.inn','Постой и развитие','btn primary'),'medium')
}
export function streetStatus(){
  return `<div class="street-status">
    ${B('go:sites',I('town',22)+`<span><b>${opened(s).length} из ${sites.length}</b><small>Заведений</small></span>`,'','Общая сумма ступеней '+townSize(s))}
    ${B('open:site.homes',I('bed',22)+`<span><b>${headcount(s)} / ${roomCount(s)}</b><small>Мест занято</small></span>`,shortage(s)?'negative':'','Постоянные места для всех, кто приписан к стану')}
    ${B('open:gate',I('group',22)+`<span><b>${applicants().length}</b><small>У ворот</small></span>`,'','Нанять искателей, собрать новый отряд')}
    ${B('go:money',I('coin',22)+`<span><b>−${upkeep(s)}</b><small>Содержание</small></span>`,'','За декаду, без авансов и разовых заказов')}
    </div>`
}
function call(a:string,ic:string,title:string,text:string,urgent=false){
  return B(a,`${I(ic,19)}<span class="grow"><b>${title}</b><small>${text}</small></span>${I('chevron',15)}`,'rowbtn bulletin'+(urgent?' urgent':''))
}
function newsBoard(){
  const mails=pending(s),req=currentRequest(s)
  const alerts=[] as string[]
  for(const g of crews(s)){
    if(g.missing)alerts.push(call('team:'+g.id,'aid','Не вернулись · '+g.name,'Решите вопрос с поиском сегодня',true))
    if(g.active?.find&&!g.active.aid)alerts.push(messenger(g,true))
    else if(g.active&&g.active.savedWeather!==s.routes[g.route].weather)
      alerts.push(call('plan:'+g.id,'caution','Сдвиг · '+g.name,g.active.aid?'Гонец отправлен':'Можно послать помощь к выходу',!g.active.aid))
  }
  const word=promiseNotice()
  if(word&&openWord(s))alerts.push(word)
  if(bidNotice())alerts.push(bidNotice())
  for(const p of onBooks(s).sort((a,b)=>b.wait-a.wait)){
    const o=options(s,p)
    if(o.asks.length&&p.wait>0&&o.left<3&&!o.grace&&!p.injured&&!p.debt)alerts.push(call('open:hero.'+p.id,'bed',s.names[p.id]+' может уйти',o.asks[0]+' · осталось '+o.left+' дек.',true))
  }
  if(figures.free<0)alerts.push(call('go:money','coin','Припасы не оплачены','Не хватает '+-figures.free+' мон.',true))
  if(word&&!openWord(s))alerts.push(word)
  if(landMessage())alerts.push(landMessage())
  if(houseNotice())alerts.push(houseNotice())
  const schools=schoolCount()
  if(skillsAvailable())alerts.push(call('open:master','xp','Старшина · уровень '+s.master.level,'Открыть новые умения'))
  if(freeDay(s))alerts.push(call('open:personal','quill','Личное участие',s.t%3===2?'Последние десять дней месяца':'Можно выделить один день в этом месяце'))
  for(const g of crews(s).filter(a=>eligible(a)&&!a.active&&!a.missing))alerts.push(call('open:method.'+g.id,'group',g.name+' · новый приём','Выберите, чему учить отряд'))
  if(schools)alerts.push(call('go:sites','tools','Мастера ждут решения','Выбрать специализации · '+schools))
  if(shortage(s))alerts.push(call('open:site.homes','bed','Люди спят в палатках','Мест не хватает · '+shortage(s),true))
  if(s.t===0&&!s.kit.some(x=>x.owner!=null))alerts.push(call('go:stock','bag','Раздать снаряжение','В кладовой уже есть вещи · '+s.kit.length))
  const contract=req?call('go:contracts','quill',req.title,completedDeal(s,req)?'Подряд закрыт':req.check+' · '+deliver(s,req)+' / '+req.goal):
    s.t%3<2?call('go:contracts','quill','Заказы на месяц','Подписать один подряд до 20-го'):''
  if(contract)alerts.push(contract)
  if(s.t===0)alerts.push(call('plan:0','cave','Осмотреть ярусы','Сравните промысел и разведку'))
  return `<aside class="paper board">
    ${h('У крыльца',(!s.end?small('open:erla','Совет матери','erla-small','Поговорить с Эрлой о текущих делах')+' · ':'')+small('go:letters','Письма '+count(mails.length)))}
    ${mails.length?mails.slice(0,2).map(m=>B('open:letter.'+m.id,`${face(m.face,44)}
      <span class="grow"><small>${m.from}</small><b>${m.name}</b></span>${m.due===s.t?chip('Сегодня','risk'):I('mail')}`,'rowbtn letter-btn')).join(''):
      s.t?small('open:report.'+(s.t-1),'Читать сводку за '+shortDate(s.t-1)):'<small>Пока тихо</small>'}
    ${s.end?B('open:ending','Узнать судьбу двора','btn primary full'):alerts.slice(0,4).join('')}
    ${mails.length>2||alerts.length>4?small('open:inbox','Все известия '+I('arrow',14)):''}
    ${sub('Отряды',small('open:neighbors','Цели людей')+' · '+small('open:gate','Найм '+count(applicants().length)))}
    ${crews(s).map(g=>shortTeam(g)).join('')||note('Крыльцо пусто. Пора собрать отряд.')}
    </aside>`
}
export function inbox(){
  const m=pending(s)
  return modal('Двор · Известия','У крыльца',
    m.map(x=>call('open:letter.'+x.id,'mail',x.name,x.from,x.due===s.t)).join('')+
    crews(s).map(g=>messenger(g,true)).join('')+bidNotice()+promiseNotice()+landMessage()+houseNotice()+crews(s).filter(eligible).map(g=>call('open:method.'+g.id,'group',g.name,'Общий приём')).join('')+
    crews(s).map(g=>shortTeam(g)).join('')+
    onBooks(s).filter(p=>options(s,p).asks.length).map(p=>call('open:hero.'+p.id,'group',s.names[p.id],options(s,p).asks.join(' · '),p.wait>1)).join('')+
    sites.filter(id=>soon(s.street[id])).map(id=>call('open:site.'+id,'tools',places[id].n,'Пора выбрать специализацию')).join('')+
    (freeDay(s)?call('open:personal','quill','Личное участие','Свободен день в этом месяце'):'')+
    (skillsAvailable()?call('open:master','xp','Старшина','Распределить опыт'):'')+
    call('go:contracts','quill','Подряды на месяц','Открыть книгу'),B('dismiss','Вернуться','btn primary'))
}
export function town(){
  return `<div class="town-grid">
    <section class="town-left">
    <div class="paper town-map">${painting(true)}${streetStatus()}</div>
    <div class="town-caption">${small('open:dvor',I('home',17)+' Дом у брода')} ${small('open:plot',I('scroll',16)+' Отвод земли')} <span>${s.end?s.reason:shortStatus()||'Добыча приносит вам 6 из 100. Ещё 4 идут в план гильдии.'}</span>
    ${s.t>=3?small('open:houses','Частные дома'):''}
    ${small('open:charter','Грамота '+I('arrow',14))}</div>
    </section>
    ${newsBoard()}</div>`
}
export function xpWorkLine(w:Work){
  const n=xpWork[w.level]
  return !w.level?note('Участок свободен'):w.level>=5?chip('Высшая ступень','ok'):
    `<div class="xp-line">${I('xp',15)} Опыт ${bar(w.xp,n,'gold')}<b>${w.xp} / ${n}</b></div>`
}
const masterOptions=(w:Work,second:boolean)=>{
  const choices=second?places[w.id].mastery:places[w.id].branches
  const path=second?w.path2:w.path
  const enabled=soon(w)===(second?2:1)&&!s.end
  const level=second?'IV':'II'
  return `<div class="special">
    ${sub(level+' · '+(second?'Высшее мастерство':'Специализация'),enabled?chip('Выберите одно','amber'):path==='none'?I('lock',15):chip('Принято','ok'))}
    <div class="branching">${choices.map(([name,effect],i)=>{
      const key=i?'two':'one'
      const text=`<b>${key===path?I('check',16)+' ':''}${name}</b><small>${effect}</small>`
      return enabled?C('path.'+w.id+'.'+key,text,'select-card','Выбор закрепится в конце декады'):
        `<div class="select-card ${path===key?'on':path!=='none'?'dim':''}">${text}</div>`
    }).join('')}</div></div>`
}
function shopAction(id:Site){
  const x=batch(s,id)
  const goods=sell.filter(k=>parts[k]===id)
  return `${sub('Мастерская',chip(vacancy(s,id)+' / '+cap(s,id)+' заказов свободно'))}
    ${goods.map(k=>{
      const a=supply(s,k)
      return `<div class="row shop-product">${item(k,42)}<span class="grow"><b>${wares[k].n}</b> ${rnk(a.quality)}<small>${a.max} вых. · ${wares[k].detail}</small></span>
        ${C('buy.'+k+'.store','На склад '+cost(a.price),'btn soft sm','Заказать в кладовую',a.reason)}</div>`
    }).join('')}
    ${stampLink(id)}
    ${more('Свойства вещей III и V ступеней',goods.map(k=>note('<b>'+craftSign[k].label+' · '+wares[k].n+'.</b> '+craftSign[k].why+' На III ступени +1, на V +2 к профильному качеству.')).join(''))}
    ${id==='forge'?note('Личные комплекты до '+levels[smithGrade(s)]+' ступени. Заказы на ремонт и подгонку принимают в карточке человека.'):''}
    ${x?`<div class="process">
    ${split('<b>Доводка · '+x.label+'</b>',C('refine.'+id,x.active?'Включена '+I('check',16):'Включить','btn sm '+(x.active?'teal':'soft')))}
    ${note('За '+x.cost+' мон. к подходящему товару добавится '+x.value+' стоимости. Это +'+x.value/25+' в план и '+(x.value*0.06-x.cost)+' в кассу с учётом оплаты. Нужен свободный заказ.')}
    ${note('Одна партия на весь стан за декаду. Берут самый дорогой из подходящих способов для первого отряда по списку. Если добычи нет, оплаты тоже нет.')}
    ${x.active?aside(routes.some(a=>a.offer?.site===id)?'Мастер ждёт отряд «'+routes.find(a=>a.offer?.site===id)!.g.name+'».':'Сейчас нет подходящего груза или свободных мест.','teal'):''}</div>`:
    note('Со II ступени доступна доводка товара. '+refinery[id]?.label+'.')}`
}
function related(id:Site){
  if(isMaker(id))return B('go:stock','К снабжению '+I('arrow',15),'link')
  if(id==='inn')return B('open:dvor','Войти в дом '+I('arrow',15),'link')
  if(id==='market')return B('go:money','К весам '+I('arrow',15),'link')
  if(id==='office')return B('go:maze','К картам '+I('arrow',15),'link')
  if(id==='homes')return B('open:gate','Открыть ворота '+I('arrow',15),'link')
  return B('go:teams','К людям '+I('arrow',15),'link')
}
export function site(id:Site){
  const w=s.street[id],p=places[id]
  const pay=staff(s,id)
  const needs=onBooks(s).filter(a=>{const o=options(s,a);return o.id===id&&o.need})
  const action=!w.level?
    C('build.'+id,'Открыть '+cost(buildPrice(s,id),true),'btn primary','Одна встреча. Доступно сразу. Содержание +1 за декаду.'):
    w.level<5&&!did(s,'boost'+id)?
      C('fund.'+id,'Наставник · +4 опыта '+cost(boostPrice(s,id),true),'btn soft','Одна встреча. Один наставник в декаду.'):
      chip(w.level===5?'Достигнута V ступень':'Наставник приглашён','ok')
  return modal(words([p.owner,w.level?'Ступень '+levels[w.level]:'Участок свободен']),p.n,
    `<div class="business-head">${siteImage(id)}<div><div class="row">${I(siteIcon[id],22)}<b>${p.owner}</b></div>
      <p>${p.detail}</p>${w.level?xpWorkLine(w)+note('Помощники · '+pay.cost+' мон. за декаду.'+(pay.relief?' Ещё '+pay.relief+' платят вкладчики.':w.level<3?' На III ступени потребуется 2 мон.':'')):note('Нужно '+buildPrice(s,id)+' монет и одна встреча. Содержание +1 мон. за декаду.')}</div></div>
    ${w.level?`<div class="metrics tight">${metric('Работ',w.jobs)}${metric('Обслужили',w.served)}${metric('Касса хозяев',w.earned,'Сумма учтённых поступлений за услуги. Выручка принадлежит хозяевам.')}</div>`:''}
    ${id==='homes'?homeButton():''}
    ${artisan(id)}
    ${aside('<b>Что даёт опыт</b><br>'+p.practice,'teal','xp')}
    ${technique(s,id)?aside('<b>'+technique(s,id)+'</b><br>'+(w.level?knowHow:'Образец ждёт открытия заведения. '+knowHow),'teal','spark'):''}
    ${has(s,'bert')==='teach'&&id==='yard'?aside(small('open:hero.18','Бертил')+' ведёт занятия. Ещё 2 опыта за обучение. Первый личный урок в декаде без платы и встречи.','teal','xp'):''}
    ${has(s,'bert')==='watch'&&id==='office'?aside(small('open:hero.18','Бертил')+' дежурит у подъёма. Поиск +3 и защита +1 с запасным путём.','teal','shield'):''}
    ${invested(id)}
    ${needs.length?note('Ждут улучшения · '+needs.map(p=>small('open:hero.'+p.id,s.names[p.id])).join(', ')):''}
    ${w.level&&isMaker(id)?shopAction(id):''}
    ${masterOptions(w,false)}${masterOptions(w,true)}
    ${w.level?note('Работа приносит опыт автоматически. На II и IV ступенях можно выбрать по одному направлению.'):''}
    ${more('Кто живёт в стане',streetStatus())}`,
    related(id)+(s.end?B('dismiss','К итогу','btn soft'):action),'wide')
}
export function siteList(){
  const order=[...sites].sort((a,b)=>Number(!!soon(s.street[b]))-Number(!!soon(s.street[a])))
  return `<section class="shop-list">${order.map(id=>{
    const w=s.street[id],p=places[id]
    return B('open:site.'+id,`${siteImage(id)}<span class="listing"><span><strong>${p.n}</strong> ${rnk(w.level)}</span>
      ${w.level?xpWorkLine(w):`<span class="row">Открыть за ${cost(buildPrice(s,id),true)}</span>`}
      <small>${soon(w)?'Выберите специализацию':isMaker(id)&&w.level?'Свободных заказов '+vacancy(s,id)+' / '+cap(s,id):
        w.level?'Работ · '+w.jobs:p.owner}</small></span>`,'paper site-card'+(soon(w)?' upgrade':''),p.detail)
  }).join('')}</section>`
}
