import { routeCost } from './insight'
import { air } from './cavern'
import { climateBars, shiftNote } from './atlasbook'
import { emblemsOnRoad } from './keepsake'
import { cargo, other, keyChange } from './cargo'
import { searchLight } from '../sim/homes'
import { reminderOnMap } from './vows'
import { spent, strainNote } from './lineage'
import { names } from '../sim/heritage'
import type { Order, Team, Preview, Line, Three, Kind } from '../sim/types'
import { axes, levels, modes, risks, tenure } from '../sim/data'
import { activeFolk, add3, crews, d10, did, gear, peak, plus, shortDate, team } from '../sim/core'
import { atlas, fresh, junction, longRoute, news, siteName, surveyFee, tideText, validity, weather } from '../sim/maze'
import { demandAt, leakRisk, outsideDemand, preview, seasonSigns } from '../sim/forecast'
import { briefWarnings, mapTrace, pocketNotes, priorAt, roadWarnings, traceHelp, trailGuide, vignette } from './below'
import { bellFree, landRank } from '../sim/plots'
import { artHint } from './training'
import { totalWith } from '../sim/reasons'
import { contractFee, offerCost, terms } from '../sim/people'
import { rescuePower } from '../sim/travel'
import { artifact, messenger } from './finds'
import { planLink } from './routes'
import { s, ui, selected } from './state'
import { B, C, I, IB, aside, bar, bonus, chip, cost, empty, expected, face, h, item, metric,
  modal, more, note, optionsOf, pct, small, split, sub, tally, three, tip, words } from './common'

export function chooseTeam(){
  return `<div class="picker">${crews(s).map(g=>
    B('pick:'+g.id,face(g.lead,34)+'<span><b>'+g.name+'</b><small>'+tenure[g.type]+' · '+expected(g)+'</small></span>',
      'pick-team '+g.type+(g.id===ui.selected?' chosen':''),tenure[g.type])).join('')}
    ${IB('open:gate','plus','Найм и сбор связки','soft')}</div>`
}
const ground=(order:Order)=>order==='train'||order==='rest'
export function proposed(g:Team){
  if(g.active||g.missing)return g
  return {...g,route:ui.route,order:ui.mode,via:ui.via,backup:longRoute(ui.route)&&ui.spare&&g.type!=='free'}
}
export function draftPending(){
  const g=selected()
  if(!g||g.active||g.agency||g.missing||s.end)return false
  return ui.route!==g.route||ui.mode!==g.order||ui.via!==g.via||
    longRoute(ui.route)&&g.type!=='free'&&ui.spare!==g.backup
}
export function makeOrders(g:Team){
  const n=proposed(g)
  if(g.type==='free')return g.route===n.route&&g.order===n.order?[]:[`offer.${g.id}.${n.route}.${n.order}`]
  const commands=[]
  if(g.order!==n.order||n.route!==g.route)commands.push(`order.${g.id}.${n.route}.${n.order}`)
  if((n.route!==g.route?-1:g.via)!==n.via)commands.push(`via.${g.id}.${n.via}`)
  if(longRoute(n.route)&&n.backup!==g.backup)commands.push('backup.'+g.id)
  return commands
}
export function chancePanel(v:Preview,why:string,compact=false){
  if(v.hold)return aside(v.hold+' · в этой декаде без добычи.','teal','clock')
  const j=v.job
  const signs=seasonSigns(s,j)
  const limits=signs.map(k=>demandAt(j,k))
  return `<div class="forecast${compact?' compact':''}">
    <div class="axes">${axes.map((name,i)=>{
      const lo=Math.min(...limits.map(x=>x[i])),hi=Math.max(...limits.map(x=>x[i]))
      const n=j.forecast[i]
      const need=lo===hi?''+lo:lo+'–'+hi
      return `<div class="${hi>n?lo>n?'poor':'uncertain':''}"${tip('Готовность '+n+' · нужно '+need+' до случайной встречи')}>
        <small>${I(['map','shield','box'][i],15)} ${name}</small>
        <b>${n} <em>/ ${need}</em></b>${bar(n,hi,hi>n?'danger-bar':'')}</div>`
    }).join('')}</div>
    ${v.stop?aside(v.stop,'warn','caution'):`<div class="rates">
      ${metric('Успех',pct(v.clear),'Шанс выполнить задачу полностью или с частью груза. Отступив, иногда спасают часть товара.',v.clear>=80?'positive':v.clear<60?'negative':'')}
      ${metric('Срыв¹',pct(v.injured),'Травма или потеря связи',v.injured?'negative':'')}
      ${metric('Пропажа',pct(v.risk),'Доля выходов, после которых нужен поиск. Входит в риск травмы.',v.risk?'negative':'')}
      ${metric('Добыча',v.worst===v.best?v.best:v.worst+'–'+v.best,'Стоимость до утайки и доводки. 4% в план, 6% в кассу.')}
    </div>`}
    ${strainNote(v)}${shiftNote(v,why)}
    ${split('<small>'+(v.stop?'До случайных помех':'¹ Травма или пропажа')+'</small>',small('open:'+why,'Расчёт исходов '+I('arrow',14)),'forecast-link')}
    </div>`
}
function mapLabel(id:number){
  const a=atlas[id],p=s.routes[id]
  const here=ui.route===id,active=crews(s).filter(g=>g.route===id&&!g.missing&&!ground(g.order))
  const shifted=p.since===s.t&&s.t>0
  const text=p.reveal?siteName(id)+' · '+p.sign+' · '+news(s,p):'Ярус '+levels[a.tier]+' · нужно составить карту'
  return B(p.reveal?'route:'+id:'open:path.'+id,`<i>${p.reveal?levels[a.tier]:I('lock',14)}</i>
    ${p.reveal?mapTrace(id):''}<b>${p.reveal?a.name:'Ярус '+levels[a.tier]}</b>
    ${p.reveal&&active.length?'<em>'+active.length+'</em>':''}
    ${p.reveal?'<small>'+(shifted?'↺ ':'')+p.sign+'</small>':''}`,
    'way'+(p.reveal?'':' sealed')+(here?' chosen':'')+(shifted?' shifted':'')+(p.permanent?' stable':''),
    text+traceHelp(id)+(active.length?' · '+active.map(a=>a.name).join(', '):''),`style="left:${a.at[0]}%;top:${a.at[1]}%" aria-label="${text}"`)
}
function mapImage(g?:Team){
  const size=g?activeFolk(s,g).length:0
  const lines=atlas.flatMap(d=>d.parent.map(p=>{
    const a=atlas[p].at,b=d.at
    const blocked=junction(s,d.id,size).find(x=>x.id===p)?.closed
    const near=ui.route===d.id||ui.route===p
    const known=s.routes[p].reveal&&s.routes[d.id].reveal
    const [x,y]=a,[xx,yy]=b
    let path=`M${x} ${y} Q${x+(xx-x)*0.45} ${y+(yy-y)*0.45+5} ${xx} ${yy}`
    if(d.id===6)path='M46 59C97 61 95 39 89 11'
    if(d.id===7&&p===6)path='M89 11C99 40 95 62 82 80'
    if(d.id===7&&p===5)path='M15 80C34 93 71 91 82 80'
    return `<path class="${!known?'unseen':blocked?'shut':near?'near':'known'}" d="${path}"/>`
  })).join('')
  return `<div class="dungeon">${air()}<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${lines}</svg>
    ${atlas.map(a=>mapLabel(a.id)).join('')}
    <div class="ribbon">${I('wave',16)} ${tideText[s.weather]}</div>
    ${B('open:layers.'+ui.route,I('book',16)+' Сверка листов','layer-btn','Сопоставить прежние сведения с последней картой')}
    ${IB('open:atlas','info','Как читать карту','map-info')}</div>`
}
function mapStrip(){
  const p=s.routes[ui.route],a=atlas[p.id]
  return `<div class="map-strip">
    <div class="grow">
    ${split('<h3>'+a.name+'</h3>',small('open:path.'+a.id,'Подробнее '+I('arrow',14)))}
    ${note(a.text)}
    <div class="row wraps">${chip(p.sign,p.since===s.t&&s.t?'amber':'')}
      ${chip(news(s,p),fresh(s,p)?'ok':'amber')}
      ${p.permanent?chip('Ориентир','ok','Навсегда в чернилах'):''}
      ${chip('Запас '+[40,60,80,100][p.richness]+'%','',a.stock+' · спрос убывает после частых выходов')}
    </div></div></div>`
}
export function contract(g:Team){
  if(g.type!=='free')return ''
  const reason=terms(s,g).join(' · ')
  return `<div class="free-conditions">
    ${sub('Сезонный договор',C('sign.'+g.id,'Подписать '+cost(contractFee(s,g),true),'btn sm soft','Выбор цели и снабжения. Состав сохраняется.',reason))}
    ${note(reason||'Можно назначать цель и выдавать снаряжение. Состав и предел риска оставляют за собой.')}
    ${!reason&&g.agency?note('При подписании вернут разовую премию · '+g.agency+' мон.') : ''}</div>`
}
function viaSelect(g:Team){
  const roads=junction(s,ui.route,activeFolk(s,g).length)
  if(!roads.length||g.type==='free')return ''
  return `<div class="approaches">${split('<b>Подход</b>',small('open:path.'+ui.route,'Сравнить переходы'))}
    ${optionsOf([['via:-1','Проводник','Проводник сам выберет доступный путь'],...roads.map(x=>
      [(x.closed?'why:'+x.description:'via:'+x.id),(x.closed?I('lock',12):x.turns?I('caution',12):'')+' '+x.label,x.description])],'via:'+ui.via,'small')}</div>`
}
export function aidChoices(g:Team){
  const j=g.active
  if(!j)return ''
  const shift=s.routes[j.route].weather!==j.savedWeather
  return `${messenger(g)}${shift?aside('<b>Пока они были внизу</b><br>'+weather[j.savedWeather].name+' → '+s.routes[j.route].sign+'. '+weather[s.routes[j.route].weather].detail,'warn','wave'):''}
  ${!j.aid&&bellFree(s)?aside('С вышки видно подход. Первый гонец бесплатен, без личной встречи.','teal','flag'):''}
  ${!j.aid?B('open:fit.'+g.id,I('target',16)+' Сравнить помощь','btn soft full'):''}
  ${j.aid?aside('Помощь уже в пути. Результат включён в расчёт.','teal','check'):
    `${sub('Гонец к обратному ходу',chip('Один выбор'))}<div class="aid-grid">
      ${['Лист · путь +2','Печать · защита +2','Трос · вынос +'+(s.master.ink>=3?4:2),'Чистильщики'].map((name,i)=>
        C('signal.'+g.id+'.'+i,name+' '+(bellFree(s)?'· 0':cost(i===3?10:6,true)),'btn soft sm',i===3?'Помогут подняться в срок даже при срыве. Возможна травма.':bellFree(s)?'Дежурный дозорный':'Одна встреча')).join('')}</div>`}`
}
export function rescuePanel(g:Team){
  if(!g.missing)return ''
  const m=g.missing,x=rescuePower(s,g)
  const late=x.deficit>0
  return `<div class="rescue">
    ${h('Вышел срок',chip(siteName(m.route),'risk'))}
    <p>${m.trouble}. На заставе всё ещё ждут. В тяжёлом положении ${small('open:hero.'+m.patient,s.names[m.patient])}.</p>
    ${split('<b>Силы поиска</b>','<b>'+x.value+' / '+x.need+'</b>') }${bar(x.value,x.need,late?'danger-bar':'')}
    ${searchLight(s)?note(small('open:house.lantern','Высокий фонарь')+' · учтено +2 к поиску'):''}
    ${aside(!late?'Хватает. Ожидается короткое лечение.':x.deficit>=3&&!peak(s,'clinic')?'При нынешнем составе поиска один человек погибнет.':'Опоздаем. Потребуется долгое лечение.',late?'warn':'teal','aid')}
    ${!m.extra?`<div class="stack">${C('rescue.'+g.id+'.1','Местные · +4 '+cost(8),'btn soft')}
    ${C('rescue.'+g.id+'.2','Старшие с лекарем · +10 '+cost(18,true),'btn primary')}</div>
    ${note('Выбор на эту декаду. Если никого не отправить, останется обычный поиск.')}`:chip('Помощь отправлена','ok')}</div>`
}
function surveyButton(id:number){
  const fee=surveyFee(s)
  return did(s,'map'+id)?chip('Сверено','ok'):
    C('survey.'+id,'Сверить лист '+(fee?cost(fee,true):'бесплатно'),'btn soft sm','Зафиксировать сведения и получить прибавку к пути.')
}
function routePanel(g:Team){
  if(g.missing)return rescuePanel(g)
  const copy=proposed(g),v=preview(s,copy),j=v.job
  const p=s.routes[j.route],active=g.active,free=g.type==='free',far=longRoute(j.route)
  const compatible:Order[]=free?['work','light','seek']:g.type==='guest'?['work','light','seek','train','rest']:['work','light','seek','press','train','rest']
  const change=!!makeOrders(g).length
  const locked=!!(free&&g.agency)
  const assignment=active?chip('В пути','ok'):locked?chip('Разовый уговор','ok'):
    free?chip('Предложение','amber'):change?chip('Черновик','amber'):chip('Назначено','ok')
  const chosen=active||locked
  const heading=`${split('<b>'+g.name+' · '+tenure[g.type]+'</b>',assignment)}
    ${h(siteName(j.route),IB('open:path.'+j.route,'info','Об этом месте'))}`
  if(chosen){
    const fixed=preview(s,g)
    return `${split('<b>'+g.name+' · '+tenure[g.type]+'</b>',assignment)}
      ${h(siteName(g.route),IB('open:path.'+g.route,'info','Об этом месте'))}
      ${note(modes[g.order].name+' · возвращение '+shortDate(fixed.job.due))}
      ${reminderOnMap(g,fixed)}${chancePanel(fixed,'odds.'+g.id)}
      ${active?aidChoices(g):note('За один выход платят одну премию. Отменить уговор можно до печати.')}
      ${roadWarnings(fixed.job)}
      ${B('team:'+g.id,'Смотреть отряд '+I('arrow',15),'btn soft full')}`
  }
  const assign=free?`Предложить выход ${cost(offerCost(s,g,j.route))}`:v.hold?'Оставить в стане':'Назначить выход '+I('check',16)
  return `${heading}
    ${!ground(ui.mode)?`<div class="row wraps status-line">${chip(p.sign,'',weather[p.weather].detail)}
      ${fresh(s,p)?chip('Свежий лист','ok'):surveyButton(j.route)}
      ${far?chip('20 дней','amber'):chip('10 дней')}</div>`:''}
    ${optionsOf(compatible.map(k=>['order:'+k,modes[k].name,modes[k].text]),'order:'+ui.mode,'modes')}
    ${note(modes[ui.mode].text)}
    ${free&&change?note('Уговор на один рейс. Премию списывают сразу. Встреча не нужна.'):''}
    ${!ground(ui.mode)?viaSelect(g):''}
    ${far&&!free&&!ground(ui.mode)?B('spare',`<span class="box-tick">${ui.spare?I('check',15):''}</span> Запасной ход · вынос +1 ${landRank(s,'tower')>=2?'· без платы':cost(3)}`,'toggle'+(ui.spare?' chosen':''),'Снимает штраф, если перемычка закроется к возвращению.','aria-pressed="'+ui.spare+'"'):''}
    ${reminderOnMap(g,v)}${chancePanel(v,'odds.try')}
    ${routeCost(copy,v)}
    ${planLink(copy)}
    ${!v.hold?`<div class="route-info">
      ${j.approach?note(j.approach):''}
      ${briefWarnings(j)}
      ${v.rivals.length?note('Спор за жилу · '+v.rivals.join(', ')+'. '+(j.quote.alone>j.quote.claim?'До встречи '+j.claim+' вместо '+j.quote.alone+'.':'После округления цена та же.')):''}
      ${split('Ждём '+shortDate(j.due),'Припасы '+cost(j.fee))}
      ${!free?split('<span class="row">'+(gear(s,g).map(x=>item(x.good,24)).join('')||I('bag',18))+' '+gear(s,g).length+' / 3</span>',
        small('open:fit.'+g.id,I('target',16)+' Сравнить подготовку')):note('Вольные решают сами. Премию вернут при отказе у входа.')}</div>`:''}
    ${change?`<div class="assign">
      ${B('revert-route',I('undo',17),'btn soft','Вернуть прежний план','aria-label="Вернуть прежний план"')}
      ${B(v.stop?'why:'+v.stop:'assign',assign,'btn primary grow'+(v.stop?' muted-btn':''),v.stop||'Применить к этой декаде')}</div>
      ${note('Сейчас · '+expected(g)+(ground(g.order)?'':' · '+modes[g.order].name))}`:
      aside(free?'Пока решают сами · '+expected(g)+'. Для другой цели выберите место или смените темп.':'Назначено · '+expected(g)+'. '+(ground(g.order)?'Только на эту декаду.':'Повторяют, пока хватает сил.'),'teal','check')}
      ${free?contract(g):split(small('team:'+g.id,'Люди отряда '+I('arrow',15)),small('stock:'+g.id,'Кладовая '+I('arrow',15)))}`
}
export function maze(){
  const g=selected()
  return `<div class="maze-grid">
    <div>${chooseTeam()}
      <section class="paper atlas-card">${mapImage(g)}${mapStrip()}</section></div>
    <aside class="paper planner">${g?routePanel(g):empty('Сначала соберите отряд.',B('open:gate','К воротам','btn soft'))}</aside></div>`
}
export function atlasHelp(){
  return modal('Чернила и уголь','Старые ярусы меняются',
    `<p>По верёвке до двери двадцать дней. Один и тот же коридор за это время может дважды оказаться над водой и снова уйти под неё.</p>
    ${sub('Знаки на карте')}
    ${note('Римская цифра — ярус. Малое число рядом — сколько отрядов выбрало это место. Круговая стрелка отмечает недавний сдвиг. Яркая линия показывает связь с выбранным местом, красный пунктир — закрытый переход.')}
    ${sub('Сведения')}
    ${note('Свежий лист помогает ещё '+validity(s)+' дек. после проверки, пока ход не сдвинется. Разведка или два отчёта после выхода закрепляют постоянный ориентир. Уголь стирается, чернильная отметка остаётся.')}
    ${sub('Новые участки')}
    ${note('Идите на III за подходом к IV. Оттуда можно выйти к двум участкам V. Одна из дорог доведёт до VI. При успехе участки ниже открываются автоматически. Разведка помогает и при отступлении без травмы.')}
    ${trailGuide()}
    ${sub('Кому достанется добыча')}
    ${note('Повторные выходы истощают участок. После передышки запас начинает возвращаться. Если несколько отрядов уходят к одной жиле, каждый получит меньше. На первые три яруса осталось спроса на '+outsideDemand(s)+' монет. Потом базовая цена вдвое ниже.')}
    ${aside('До постановки печати можно менять людей, цель и вещи сколько угодно. Для сравнения выберите другую точку на карте. Чтобы изменить план, нажмите «Назначить выход».','teal','map')}`,
    B('close','К карте','btn primary'),'medium')
}
export function place(id:number){
  const p=s.routes[id],a=atlas[id],g=selected()
  if(!p.reveal)return modal('Неизведанное · Ярус '+levels[a.tier],'Нет карты',
    note('Нужны сведения с предыдущего участка. Успешный промысел или разведка покажут подход.')+
    a.parent.map(n=>B(s.routes[n].reveal?'inspect:'+n:'open:path.'+n,s.routes[n].reveal?siteName(n):'Ярус '+levels[atlas[n].tier],'btn soft')).join(' '),
    B('close','Вернуться','btn primary'))
  const v=weather[p.weather],ways=junction(s,id,g?activeFolk(s,g).length:0)
  return modal(a.stock+' · '+(longRoute(id)?'Двадцать':'Десять')+' дней',siteName(id),
    `${vignette(id,'vista')}<p>${a.text}</p>
    ${aside('<b>'+v.name+'</b> · '+(bonus(v.mod)||'без прибавок к сложности')+'<br>'+v.detail,'teal','wave')}
    <div class="metrics tight">${metric('Запас',[40,60,80,100][p.richness]+'%') }${metric('Выходов',p.runs)}${metric('Сдвигов',p.shifted)}${metric('Отчётов',p.reports)}</div>
    ${s.t?small('open:layers.'+id,I('book',14)+' Сверка листов · как менялся участок'):''}
    ${priorAt(id)}
    ${sub(news(s,p),chip(p.permanent?'Чернила':'Уголь',p.permanent?'ok':''))}
    ${note(p.seen<0?'Устный рассказ, пока без точных меток.':'Последняя сверка · '+d10(p.seen)+' · '+p.witness)}
    ${note('Базовая стоимость '+a.price+' мон. Состояние жилы, темп, снаряжение и другие отряды меняют добычу.')}
    ${ways.length?sub('Подходы для '+(g?g.name:'отряда')):''}
    ${ways.map(w=>`<div class="inset">
      ${split('<b>'+w.label+'</b>',chip(w.state,w.closed?'risk':w.turns?'amber':'ok'))}
      ${note(w.description)}
      ${w.closed?'':note('Меняет требования · '+bonus(w.extra)+'. '+(w.bonus?'Знакомое место · путь +1'+(w.bonus>1?', вынос +1.':'.'):'')+
        (w.turns?' Без обхода ещё +1 путь и +2 вынос к требованиям.':''))}</div>`).join('')}
    ${sub('Что может измениться')}
    ${a.weather.map(k=>split(weather[k].name,bonus(weather[k].mod)||'Тихо','fact')).join('')}
    ${p.runs?more('Записи в книге',s.tales.map((x,i)=>x.route===id?B('open:tale.'+i,shortDate(x.turn)+' · '+team(s,x.team).name+' · '+risks[x.result.kind],'rowbtn'):'').join('')):''}`,
    (!s.end?surveyButton(id):'')+B('inspect:'+id,'На карте '+I('arrow',15),'btn primary'),'medium')
}

function modifierLines(lines:Line[]){
  return `<div class="math-list"><div><span>Причина</span>${axes.map(k=>'<b>'+k+'</b>').join('')}</div>
    ${lines.filter(x=>x.add.some(y=>y!==0)).map(x=>`<div><span>${x.why}</span>${x.add.map(y=>'<b>'+(y?tally(y):'·')+'</b>').join('')}</div>`).join('')}</div>`
}
export function maths(forecast:Three,need:Three,lines:Line[],base:Line[]){
  return `${more('Из чего сложилась готовность',modifierLines(lines)+split('<b>Вместе</b>',three(forecast),'total'))}
    ${more('Что потребовал ход',modifierLines(base)+split('<b>Нужно</b>',three(need),'total'))}`
}
export function odds(id:string){
  const g=id==='try'?proposed(selected()!):team(s,Number(id))
  const v=preview(s,g),j=v.job,list=v.trials
  const signs=seasonSigns(s,j),k=signs[0]
  const climates=signs.length>1
  const groups=(Object.keys(risks) as Kind[]).map(kind=>({kind,n:list.filter(a=>a.kind===kind).length})).filter(x=>x.n)
  return modal('До выхода · '+g.name,siteName(j.route),
    `${v.stop?aside(v.stop,'warn','caution'):''}
    ${split('Готовность '+three(j.forecast),'Нужно '+three(climates?j.need:demandAt(j,k)))}
    ${note(names(s,j.members)+(climates?'. Требования до смены состояния. Меняющиеся условия ниже.':'. '+weather[k].name+'.'))}
    ${maths(j.forecast,climates?j.need:demandAt(j,k),j.bonus,climates?j.demand:[...j.demand,{why:weather[k].name,add:weather[k].mod}])}
    ${climateBars(v)}
    ${cargo(j.quote)}
    ${emblemsOnRoad(j)}
    ${artHint(j)}${roadWarnings(j)}${strainNote(v,true)}
    ${sub('Чем может закончиться',chip(list.length+' вариантов'))}
    <div class="risk-list">${groups.map(x=>`<div><span>${risks[x.kind]}</span>
      ${bar(x.n,list.length,['lost','wound'].includes(x.kind)?'danger-bar':'')}<b>${pct(x.n*100/list.length)}</b></div>`).join('')}</div>
    ${note('Из запаса по трём навыкам берём наименьший. Если хватило всего, цель достигнута. При нехватке 1 отряд спасает часть груза, при 2 отступает. Дальше возможны травмы и потеря связи. На пределе риск выше, трос и лекарка иногда помогают пережить срыв.')}
    ${sub('Возможные встречи')}
    ${signs.map(key=>{
      const trials=list.filter(x=>x.climate===key)
      return more(weather[key].name+' · нужно '+demandAt(j,key).join(' / '),
        `<div class="encounters">${trials.map(x=>`<div><span><b>${x.danger.name}</b> <small>${bonus(x.danger.mod)||'Без помех'}${x.boosts.length?' · '+x.boosts.map(b=>b.why+' '+bonus(b.add)).join(', '):''}</small></span><span>${risks[x.kind]}${x.guarded?' · помощь':''}</span><b>${x.harvest}</b></div>`).join('')}</div>`,'',!climates)
    }).join('')}
    ${note('Одна строка — один равновероятный исход. Условия дальней дороги зависят от сдвига, повторяющиеся строки увеличивают шанс. Проверка готовности старшим проходит до выхода.')}
    ${aside('После дороги возможен недобор у весов · '+leakRisk(s,j)+'% для партий дороже 50. Снизить его можно в счетах.','teal','cash')}`,
    B('close','Вернуться','btn soft')+B('team:'+g.id,'К отряду','btn primary'),'medium')
}
export function tale(index:number){
  const x=s.tales[index],v=x.result,a=v.danger,g=team(s,x.team)
  return modal(words([d10(x.turn),g.name,modes[x.order].name]),siteName(x.route),
    `<div class="tale-panel">
      <div>${vignette(x.route,'narrow',v.climate)}
        <div class="tale-intro"><div class="troop">${x.people.map(id=>B('open:hero.'+id,face(id,42),'round',s.names[id])).join('')}</div>
      ${chip(risks[v.kind],['wound','lost'].includes(v.kind)?'risk':'ok')}</div></div><div>
    ${x.swap?aside('<b>Сдвиг в пути</b> · '+x.swap,'warn','wave'):''}
    ${x.approach?note(x.approach):''}
    <h3>${a.name}</h3><p>${a.text} ${x.narrative}</p>${a.clue?note(a.clue):''}
    ${aside(x.turnBack+' '+(v.guarded?'Сработала страховка. ':'')+(v.gain?'Чехлы сохранили товар на '+v.gain+'. ':'')+(v.salvage?'Нашли тюки на '+v.salvage+'. ':'')+(v.extraLoad?'Вторая ходка · товар ещё на '+v.extraLoad+'.':''),
      v.gap<0?'warn':'teal','target')}
    </div></div>
    <div class="metrics tight">${metric('На весах',x.gross)}${metric('Людям',x.kept)}${metric('В план',plus(x.receipt))}${metric('В кассу',plus(x.gross*.06))}</div>
    ${cargo(x.quote,x)}
    ${emblemsOnRoad(x)}
    ${small('open:layers.'+x.route+'.'+x.begun,I('map',14)+' Сравнить лист при выходе с последним')}
    ${x.clue?aside(x.clue,'warn','coin'):''}${x.refining?note(x.refining):''}
    ${v.wagons?note('К сигналу с вышки подошли подводы. Принято на '+v.wagons+' больше.'):''}
    ${artifact(x)}
    ${pocketNotes(x)}
    ${x.reasons.length?showReasons(index):''}
    <div class="math-list">
      <div><span>Расчёт</span>${axes.map(k=>'<b>'+k+'</b>').join('')}</div>
      ${[['Готовность',...x.base],['Встреча',...a.mod.map(plus)],...v.boosts.map(b=>[b.why,...b.add.map(plus)]),['В итоге',...totalWith(add3(x.base,a.mod),v.boosts)],['Требовалось',...x.need],['Запас',...v.diff.map(tally)]].map(
        row=>`<div><span>${row[0]}</span>${row.slice(1).map(z=>'<b>'+z+'</b>').join('')}</div>`).join('')}
    </div>
    ${maths(x.base,x.need,x.bonus,x.demand)}
    ${spent(x)}${x.gear.length?more('Расход вещей',x.gear.map(note).join('')):''}
    ${x.reward?aside(x.reward,'teal','map'):''}`,
    B('close','Назад','btn soft')+(g.gone?'':B('team:'+x.team,'К отряду '+I('arrow',15),'btn primary')),'wide')
}
export function shortReason(index:number){
  return keyChange(s.tales[index])
}
function showReasons(index:number){
  const x=s.tales[index]
  return `<section class="effect-note">
    ${sub('Что изменило исход',chip('До весов · '+x.result.harvest))}
    ${x.reasons.map(z=>`<div class="comparison">
      <span class="${z.benefit>0?'positive':'negative'}">${I(z.benefit>0?'check':'caution',16)} ${z.factor}
        <small>${bonus(z.add)||'Стоимость груза'}</small>
      </span><span>${other(z)} · ${risks[z.kind].toLowerCase()}<small>Товар на ${z.amount}</small></span></div>`).join('')}
    ${note('В той же встрече убираем по одному эффекту. Маршрут, темп, люди и случайность остаются прежними. Разницы между строками не складываются.')}
    </section>`
}
