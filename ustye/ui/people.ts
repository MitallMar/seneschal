import type { Person, Team, Origin } from '../sim/types'
import { folk, levels, modes, origins, skills, status, talents, tenure } from '../sim/data'
import { activeFolk, bench, bond, crews, did, harmony, has, idle, party, person,
  shortDate, workers, xpNeed } from '../sim/core'
import { preview, quality } from '../sim/forecast'
import { ownKey } from './homes'
import { badge } from './keepsake'
import { wordLink } from './vows'
import { bertTeaches, byPost, initialNeed, invitationLimit, postTest, postage, sent } from '../sim/people'
import { healCost, hireCost, lessonGain, lessonPrice, lureLimit, needRep, nextRank, options, patience } from '../sim/people'
import { headcount, maintenance, repairing, roomCount, smithGrade, upgradePrice, vacancy } from '../sim/town'
import { pending } from '../sim/stories'
import { places } from '../sim/shops'
import { siteName } from '../sim/maze'
import { ui, s, selected } from './state'
import { aidChoices, chancePanel, contract, rescuePanel } from './route'
import { comparePerson } from './fitting'
import { personalKey } from './master'
import { kinName } from '../sim/heritage'
import { passport } from './lineage'
import { desire } from './locals'
import { joinWarning, schoolRow, tiesPanel } from './training'
import { kitPanel } from './store'
import { B, C, I, IB, applicants, aside, attrLine, bar, chip, cost, count, empty, esc, face, h, label, metric,
  modal, more, note, pct, rnk, shortTeam, skillRow, small, split, sub, words } from './common'

function individual(p:Person,g:Team){
  const d=folk(p.id),o=options(s,p)
  const status=words([
    p.injured&&'Лечение · '+p.injured+' дек.'||'',
    p.pull>=5&&'Сильная тяга', p.fatigue>=4&&'Усталость '+p.fatigue,
    o.asks.length?(o.left<=2&&!o.grace&&!p.injured&&!p.debt?'До отъезда · '+o.left+' дек.':o.asks[0].replace(' (есть —)',' · нет в стане')):'',p.debt?'По расписке':''
  ])
  return B('open:hero.'+p.id,`<div class="row">${face(p.id,56,p.injured?'sick':'')}
    <div class="grow">
      <b>${s.names[d.id]}</b> ${rnk(p.level)} ${p.id===g.lead?I('crown',16):''}
      <small>${d.job} · ${kinName(p.id)}</small><small class="hero-nature">${p.character}</small>
      ${bar(p.xp,nextRank(p),'gold','Опыт '+p.xp+' из '+nextRank(p))}
    </div>${I('chevron',16)}</div>
    ${attrLine(p.id)}
    <small class="${status?'negative':''}">${status||words(['Настрой '+p.mood,'Усталость '+p.fatigue,'Тяга '+p.pull])}</small>`,'hero-card',d.habit)
}
function partyHistory(g:Team){
  const history=s.tales.map((x,i)=>x.team===g.id?
    B('open:tale.'+i,`<b>${shortDate(x.turn)}</b><span class="grow">${siteName(x.route)} · ${x.result.danger.name}</span><b>${x.gross}</b>${I('chevron',15)}`,'rowbtn'):'').filter(Boolean)
  return history.length?more('История выходов · '+history.length,history.reverse().join('')):''
}
function teamSummary(g:Team){
  const active=activeFolk(s,g),hand=active.map(p=>p.id),score=harmony(s,hand)
  return `<article class="paper party-card">
    ${split(label(tenure[g.type])+`<h2>${g.name}</h2>`,
      B('open:gate',I('group',16)+' Состав','btn soft sm','Найм, резерв и перевод людей'))}
    <div class="metrics tight">${metric('В строю',active.length+' / '+g.members.length)}
      ${metric('Сыгранность',pct(score),'По здоровым людям. От 35% легче вынос, от 75% прибавка ко всем трём качествам.')}
      ${metric('Выручка',g.gross)}${metric('Глубина',levels[g.progress])}
    </div>
    ${schoolRow(g)}${joinWarning(g)}
    <div class="roster">${workers(s,g).map(p=>individual(p,g)).join('')}</div>
    ${score<35?aside('Связка впервые в таком составе. Вынос −1. Общие упражнения и выходы укрепят доверие.','warn','link'):''}
    ${kitPanel(g)}${partyHistory(g)}
  </article>`
}
function orders(g:Team){
  if(g.missing)return rescuePanel(g)
  const v=preview(s,g),hold=v.hold,free=g.type==='free'
  return `${split(label('Распоряжение'),chip(g.active?'В глубине':free?g.agency?'Уговор':'Свой выбор':hold?'В стане':modes[g.order].name,'ok'))}
    ${h(hold||siteName(g.route),IB('open:path.'+g.route,'map','Карточка участка'))}
    ${!hold?note(words([g.active?'Вышли '+shortDate(g.active.turn):modes[g.order].name,'ждём '+shortDate(v.job.due),v.job.fee?'припасы '+v.job.fee:''])):note(modes[g.order].text)}
    ${!hold?chancePanel(v,'odds.'+g.id):''}
    ${g.active?aidChoices(g):`
      ${v.rivals.length&&!hold?aside('Добычу делят с отрядом «'+v.rivals.join('», «')+'».','warn','group'):''}
      ${B('plan:'+g.id,(free?'Предложить выход':'Подготовить выход')+' '+I('arrow',17),'btn primary full')}
      ${!free?`<div class="row quick-actions">
        ${(['train','rest'] as const).map(mode=>C('order.'+g.id+'.'+g.route+'.'+mode,I(mode==='train'?'sword':'bed',15)+' '+modes[mode].name,'btn soft grow sm'+(g.order===mode?' chosen':''),modes[mode].text)).join('')}
        </div>${note('Отдых и упражнения займут десять дней. Другие распоряжения действуют до смены плана.')}`:
        note('Вольные ходят сами. Можно предложить разовую премию. Старшие откажутся, если до выхода видна нехватка сил.')}
    `}
    ${contract(g)}${!free?B('stock:'+g.id,I('bag',16)+' Открыть кладовую','btn soft full'):''}`
}
export function teamsPage(){
  const g=selected()
  return `<div class="teams-grid">
    <aside class="paper teams-rail">
      ${h('Отряды',count(crews(s).length))}
      ${crews(s).map(x=>`<div class="${g===x?'active-team':''}">${shortTeam(x)}</div>`).join('')}
      ${B('open:gate',I('plus',17)+' Найм и резерв','btn soft full')}
      ${sub('У ворот',count(applicants().length))}
      ${applicants().map(p=>B('open:hero.'+p.id,skillRow(p.id),'rowbtn')).join('')||note('Пока никого.')}
      ${bench(s).length?sub('Резерв')+bench(s).map(p=>B('open:hero.'+p.id,skillRow(p.id),'rowbtn')).join(''):''}
      ${B('open:words',I('quill',16)+' Слово старшины','btn soft full')}
      <div class="row wraps reader-links">${small('open:people','Знакомые')}${small('open:peoples','Народы '+I('arrow',15))}</div>
    </aside>
    ${g?teamSummary(g)+'<aside class="paper orders">'+orders(g)+'</aside>':empty('Не осталось отрядов.',B('open:gate','Собрать связку','btn soft'))}</div>`
}

function hireButton(p:Person){
  const extra=did(s,'intake')&&!did(s,'second'),min=needRep(s,p.id)
  return C('hire.'+p.id,'В резерв '+cost(hireCost(s,p.id),!extra),'btn teal sm',
    (extra?'Вторая подпись за ту же встречу.':'Одна встреча на двоих.')+' В резерве выберите отряд.',
    s.trust.free<min?'Нужно доверие искателей '+min+'. Сейчас '+s.trust.free+'.':'')
}
function sidelines(id:number,fromModal=false){
  const all=crews(s).filter(a=>a.type==='house'&&idle(a)&&!a.members.includes(id)&&a.members.length<8)
  const g=party(s,id)
  const b=all.map(x=>C('move.'+id+'.'+x.id,'В «'+x.name+'»','btn soft sm','В отряде '+x.members.length+' из 8')).join('')
  const back=g?C('move.'+id+'.-1','В резерв','btn soft sm','Снять с выхода. Если отряд опустеет, он распадётся.'):''
  return `<div class="row wraps">${b}${back}${fromModal&&!g?B('open:gate','Собрать отряд','link'):''}</div>`
}
function summons(id:number){
  const who=person(s,id)
  if(who.status==='loose')return hireButton(who)
  if(who.status!=='away')return chip(status[who.status],'ok')
  if(who.available<90)return chip('Прибудет '+(who.available%3*10+1)+' '+['сен','окт','ноя'][Math.floor(who.available/3)],'ok')
  const note=postTest(s,id)
  return s.end?'':C('invite.'+id,'Послать гонца '+cost(postage(s)),'btn teal sm','Приедет через десять дней. Соглашение о найме оплачивается отдельно.',note)
}
export function invitations(){
  return modal('Найм · приглашения '+sent(s).length+' / '+invitationLimit(s),'Вести с переправы',
    `${aside('Гильдия дала одно приглашение. Ещё по одному можно получить на IV ступени двора и за рекомендацию на восток. Гонец уходит без личной встречи. В следующую декаду ищите гостя у ворот.','teal','mail')}
     ${byPost.map(id=>{
       const d=folk(id),min=needRep(s,id),site=d.drive,ok=s.street[site].level>=initialNeed(id)
       const possible=person(s,id).status==='away'&&person(s,id).available>=90
       return `<article class="invite-row">
         <div>${B('open:hero.'+id,face(id,70)+`<span class="grow">
           <b>${s.names[d.id]} ${rnk(d.rank)}</b><small>${d.job} · ${kinName(id)}</small>${attrLine(id)}</span>${I('chevron',14)}`,'rowbtn')}
         ${note(d.habit)}</div>
         <div>
           ${split(small('open:site.'+site,places[site].n+' '+levels[initialNeed(id)]),I(ok?'check':'lock',15))}
           ${note('Доверие '+s.trust.free+' / '+min+' · наём '+hireCost(s,id)+' мон.')}
           ${summons(id)} ${comparePerson(id,'link')}
           ${possible&&postTest(s,id)?'<small class="negative">'+postTest(s,id)+'</small>':''}
         </div>
       </article>`
     }).join('')}
     ${note('Плата за гонца не возвращается. Доверие искателей проверят ещё раз в момент найма. Подпись займёт обычную встречу.') }`,
    small('open:gate','К воротам')+B('close','Закрыть','btn primary'),'wide')
}
export function gate(){
  const people=applicants(),reserve=bench(s)
  const rooms=headcount(s)+' / '+roomCount(s)
  const extra=did(s,'intake')&&!did(s,'second')
  return modal('Найм · постой '+rooms,'У ворот',
    `${aside(extra?'В этой встрече есть ещё место для одной подписи.':'Одной личной встречи хватает на двух новичков. После найма они ждут назначения в резерве.','teal','quill')}
    ${sub('Предлагают услуги',small('open:invite',I('mail',15)+' Пригласить специалиста '+count(Math.max(0,invitationLimit(s)-sent(s).length))))}
    ${people.map(p=>`<div class="candidate">
      ${B('open:hero.'+p.id,skillRow(p.id)+`<span class="card-attr">${attrLine(p.id)}</span>`,'row grow')}
      <div class="sign-up">${hireButton(p)}
      <small>Ждёт до ${shortDate(p.available+2)}</small></div></div>`).join('')||note('Пока тихо. Известия о хороших выходах привлекают приезжих.')}
    ${sub('Резерв',count(reserve.length))}
    ${reserve.map(p=>`<div class="candidate">
      <div class="row">
      ${B('reserve:'+p.id,`<span class="box-tick">${ui.reserve.includes(p.id)?I('check',16):''}</span>`,'toggle'+(ui.reserve.includes(p.id)?' chosen':''),'В новую связку','aria-label="Выбрать · '+s.names[p.id]+'"')}
      ${B('open:hero.'+p.id,skillRow(p.id),'row')}</div>${sidelines(p.id)}</div>`).join('')||note('Назначайте сюда своих людей из действующих отрядов.')}
    ${reserve.length?note('Для новой связки отметьте от 2 до 8 человек. Первый отмеченный станет старшим.'):''}
    ${crews(s).filter(g=>g.type==='house'&&idle(g)).map(g=>more(g.name+' · '+g.members.length+' чел.',
      g.members.map(id=>`<div class="candidate">${B('open:hero.'+id,skillRow(id),'row')}${sidelines(id)}</div>`).join(''))).join('')}
    ${crews(s).filter(g=>g.type==='free').map(g=>`<div class="candidate">${B('team:'+g.id,'«'+g.name+'» · '+g.members.length+' чел.','link')}${small('team:'+g.id,'Обсудить договор '+I('arrow',15))}</div>`).join('')}`,
    small('open:peoples','Народы у переправы')+(reserve.length?B('form','Собрать отряд · '+ui.reserve.length,'btn primary'+(ui.reserve.length<2?' muted-btn':'')):B('go:teams','К отрядам','btn primary')),'wide')
}
export function peopleBook(){
  const present=s.folks.filter(p=>p.status!=='away')
  return modal('Знакомые · '+present.length,'Имена в книге',present.map(p=>{
    const g=party(s,p.id)
    return B('open:hero.'+p.id,skillRow(p.id)+'<span class="grow"></span><span>'+words([g?.name,status[p.status]])+'</span>'+I('chevron',17),'rowbtn')
  }).join(''),small('open:peoples','Народы')+B('open:gate','К воротам','btn primary'),'medium')
}
function training(p:Person,assigned:boolean,inHouse:boolean){
  const n=nextRank(p),d=folk(p.id)
  const capped=p.level>=8,bonus=lessonGain(s)+d.grow
  return `${sub(p.title||'Навыки',capped?chip('Высшая ступень','ok'):chip('Опыт '+p.xp+' / '+n))}
    ${!capped?bar(p.xp,n,'gold'):''}
    <div class="skills-row">
    ${skills.map((k,i)=>{
      const state=i===p.focus
      const title=`<b>${k}</b> <strong>${p.skill[i]}</strong><small>${state?I('xp',13)+' Изучает':'В запасе'}</small>`
      return !capped&&assigned&&inHouse?C('focus.'+p.id+'.'+i,title,'select-card'+(state?' on':''),'Повышается при следующем уровне'):
        `<div class="select-card ${state?'on':''}">${title}</div>`
    }).join('')}</div>
    ${!capped?note('С ростом уровня +1 к выбранному навыку. На чётных ступенях +1 к силе. '+(assigned&&inHouse?'Нажмите на навык, чтобы сменить обучение.':'')):''}
    ${!capped&&assigned&&!p.injured&&party(s,p.id)?.type!=='free'?
      split('<small>Личный урок · +'+bonus+' опыта</small>',did(s,'teach'+p.id)?chip('Урок прошёл','ok'):
        C('tutor.'+p.id+'.'+p.focus,bertTeaches(s)?'Урок Бертила · бесплатно':'Наставник '+cost(lessonPrice(s),true),'btn soft sm',(bertTeaches(s)?'Без встречи. ':'За одну встречу. ')+skills[p.focus]+' · +'+bonus+' опыта.'),'lesson'):''}`
}
function equipment(p:Person,available:boolean){
  const issue=vacancy(s,'forge')<1?'Заказы кузни заняты.':''
  const gate=repairing(s,p)?'Нужен кузнец следующей ступени.':''
  return `${sub('Личный комплект',small('open:site.forge','Кузня '+rnk(s.street.forge.level)))}
    ${split('Ступень '+levels[p.craft]+' · действует как '+levels[quality(p)],'Состояние '+p.condition+' / 5')}
    ${bar(p.condition,5,p.condition<=1?'danger-bar':'')}
    ${note('В среднем по связке хорошая броня добавляет защиту. Мастер может подогнать доспехи вплоть до '+levels[smithGrade(s)]+' ступени. Искатели сами платят за посильный ремонт.')}
    ${available?`<div class="row wraps">
      ${p.condition<5?C('armor.'+p.id+'.repair','Починить '+cost(maintenance(p)),'btn soft sm','Вернуть полную прочность.',issue):''}
      ${p.craft<6?C('armor.'+p.id+'.new','Подогнать до '+levels[p.craft+1]+' '+cost(upgradePrice(p)),'btn soft sm','Полная прочность и +1 к качеству.',gate||issue):''}
    </div>`:''}`
}
function demands(p:Person,available:boolean){
  const o=options(s,p),pr=9+p.level-s.master.word,delay=patience(s,p)
  const tell=o.asks.length?(o.grace?'Даёт время · '+o.grace+' дек.':p.injured?'Отложено до выписки':p.debt?'Пока на расписке':'До решения · '+o.left+' дек.'):'Условия устраивают'
  const headline=o.asks.length?'Может уйти':'Запросы к стану'
  return `${sub(headline,chip(tell,!o.asks.length?'ok':o.left<=2?'risk':'amber'))}
    ${o.asks.length?aside(o.asks.join(' · ')+(party(s,p.id)?.type!=='house'&&party(s,p.id)?'. Может уйти весь отряд.':''),'warn','bed'):
    note('Здесь важно · '+places[o.id].n+'. С ростом уровня поднимутся и требования.')}
    ${o.asks.length?bar(p.wait,o.limit,'danger-bar','Чем дольше ждёт, тем ближе отъезд. Отпущенное время зависит от настроения.'):''}
    ${more('Сколько будет ждать',note('По уровню · '+delay.base+' дек. '+(delay.help.length?'Дают дополнительное время · '+delay.help.join(', ')+'. ':'')+'Условия дают до двух дополнительных декад. Свой дом даёт ещё одну сверх этого. Во время болезни, экспедиции и отсрочки обычное терпение не расходуется. Сейчас прошло '+p.wait+' из '+delay.limit+'.'))}
    <div class="row wraps">${B('open:site.'+o.id,places[o.id].n+' '+rnk(s.street[o.id].level),'link')}
      ${available&&s.stamps['keep'+p.id]==null?C('keep.'+p.id,'Дать поддержку '+cost(pr,true),'btn soft sm','Один раз. Настроение +14, на руки '+pr+', отсрочка на эту и следующую декаду.'):''}
    </div>`
}
export function hero(id:number){
  const d=folk(id),p=person(s,id),g=party(s,id)
  const here=['camp','hired'].includes(p.status)
  const available=!s.end&&here&&(!g||idle(g))
  const own=!g||g.type==='house',visiting=p.status==='loose'
  const remote=p.status==='away'&&byPost.includes(id)
  const named=g?g.name+' · '+(g.lead===id?'ведёт отряд':tenure[g.type]):remote&&p.available>=90?'Ждёт приглашения':status[p.status]
  const friends=g?.members.filter(x=>x!==id)||[]
  const isMilen=id===2&&!has(s,'milen')&&!s.t
  const canHeal=available&&(p.injured||p.fatigue||p.pull)&&!did(s,'heal'+id)&&(s.t>0||id!==2||isMilen)
  return modal(words([d.job,named]),s.names[d.id]+' · '+p.level+' ур.',
    `<div class="hero-intro">${face(id,122)}
      <div>${passport(id,p.character,d.age)}<p>${d.past}</p>${note(d.habit)}</div></div>
    <div class="metrics tight">${metric('Сила',p.power,'Участвует в расчёте выноса вместе со страховкой')}
      ${metric('Рост',d.grow+' / 3','Чем выше, тем больше опыта за каждое занятие и выход.')}
      ${metric('В кошельке',p.money,'Личный кошелёк на сегодня')}
      ${metric('Настроение',p.mood+'%','При настроении ниже 26 страдают путь и вынос.')}
      ${metric('Выходов',p.tours)}${metric('Глубина',levels[p.highest])}</div>
    ${p.status==='retired'?aside(has(s,'bert')==='teach'?'Учит искателей. Первый личный урок за декаду без платы и встречи. Опыт занятия +2.':'Служит у подъёма. Поиск +3, защита с запасным путём +1.','teal','xp'):comparePerson(p.id)}
    ${id===18&&pending(s).some(m=>m.id==='bert')?B('open:letter.bert','Щит у порога · ответить Бертилу','btn teal sm'):''}
    ${s.transfers.some(x=>x.id===id)?B('open:pocket.'+id,I('coin',15)+' Личный счёт','btn soft sm'):''}
    ${ownKey(p)}
    ${badge(p)}
    ${wordLink(id)}
    ${s.bid?.people.includes(id)?B('open:rival',I('mail',15)+(s.bid.result?' Зимний уговор':' Зовут на восток · до '+shortDate(s.bid.due)),'btn teal sm'):''}
    ${p.debt?aside('По расписке осталось выплат · '+p.debt+'. Каждое возвращение с заработком снимает одну.','teal','scroll'):''}
    ${p.injured?aside('На лечении ещё до '+p.injured+' дек. Остальные могут пойти без этого человека.','warn','aid'):''}
    ${here?`<div class="condition">${metric('Усталость',p.fatigue+' / 6','При 6 не выйдет на промысел. Передышка и баня помогут.',p.fatigue>=4?'negative':'')}
      ${metric('Тяга глубины',p.pull+' / '+lureLimit(s),'На пределе человек может сам уйти вниз. При 5 растёт сложность защиты.',p.pull>=5?'negative':'')}
      ${canHeal?isMilen?B('open:letter.milen','К крыльцу','btn sm soft'):C('healer.'+id,'Лекарь '+cost(healCost(s,p),true),'btn sm soft','Сократит лечение, снимет усталость и часть тяги.'):''}</div>`:''}
    ${training(p,available,own)}
    ${here||visiting||p.stake||remote?desire(p):''}
    ${here||visiting?demands(p,available):''}
    ${equipment(p,available&&g?.type!=='free')}
    ${g?tiesPanel(g.members,id):''}
    ${friends.length?more('Связи в отряде',friends.map(a=>`<div class="row friend">
      ${face(a,31)}${small('open:hero.'+a,s.names[a])}${bar(bond(s,id,a),4)}
      <b>${Math.min(4,bond(s,id,a))} / 4</b></div>`).join('')):''}
    ${available&&own?`${sub('Распределение') }${sidelines(id,true)}
      ${p.status==='camp'&&!p.debt?small('open:leave.'+id,'Расторгнуть договор','negative'):''}`:''}
    ${p.memory.length?more('Память · '+p.memory.length,p.memory.map(x=>`<div class="memory"><small>${shortDate(x.turn)}</small><span>${x.text}</span></div>`).join(''),'',true):''}
`,
    B('close','Назад','link')+
    (remote?summons(id):visiting&&!s.end?hireButton(p):available&&g&&own&&g.lead!==id&&!p.injured?
      C('lead.'+g.id+'.'+p.id,'Назначить старшим','btn teal'):g?B('team:'+g.id,'Отряд «'+g.name+'»','btn soft'):
      p.status==='camp'?B('open:gate','В резерв','btn soft'):''),'medium')
}
export function leaveCheck(id:number){
  return modal('Договор','Отпустить искателя?',skillRow(id)+note('Человек покинет стан до конца игры. До печати действие можно отменить.'),
    B('close','Назад','btn soft')+C('fire.'+id,'Расторгнуть','btn danger'))
}
export function master(){
  const m=s.master,can=m.level>=3&&!m.talent
  return modal(origins[s.start.origin].title,esc(s.start.name)+' · старшина',
    `<div class="row portrait-header">${face(s.start.portrait,80)}<div class="grow">
      ${split('<h3>Уровень '+m.level+'</h3>',chip('Свободно очков · '+m.points,m.points?'ok':''))}
      ${bar(m.xp,xpNeed(m.level),'gold')}
      ${note(m.xp+' / '+xpNeed(m.level)+' опыта · встреч за осень '+(m.done+(s.end?0:m.sessions)))}
    </div></div>
    ${personalKey()}
    ${(Object.keys(origins) as Origin[]).map(k=>{
      const o=origins[k],n=m[k]
      return `<article class="school">
        ${split('<h3>'+o.name+' '+rnk(n)+'</h3>',n>=4?chip('Освоено','ok'):m.points&&!s.end?C('study.'+k,'Освоить '+levels[n+1],'btn teal sm',o.ranks[n]):'')}
        <div class="ladder">${o.ranks.map((text,i)=>`<div class="${i<n?'learnt':i===n?'learning':''}">
          <b>${i<n?I('check',15):levels[i+1]}</b><span>${text}</span></div>`).join('')}</div></article>`
    }).join('')}
    ${sub('Особый приём',m.talent?chip('Освоен','ok'):can?chip('Выберите один','amber'):chip('С III уровня'))}
    <div class="talents">${talents.map(x=>{
      const inside=`<b>${x.name}</b><small>${x.note}</small>`
      return can&&!s.end?C('talent.'+x.id,inside,'select-card'):`<div class="select-card ${m.talent===x.id?'on':m.talent?'dim':''}">${inside}</div>`
    }).join('')}</div>`,
    B('close','Вернуться','btn primary'),'medium')
}
