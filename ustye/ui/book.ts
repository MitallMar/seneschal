import type { Entry, State, Reputation } from '../sim/types'
import { months, policies, repNames, risks } from '../sim/data'
import { d10, deposit, freeCash, gain, has, mark, meetLeft, person, plus, pressure, shortDate, team } from '../sim/core'
import { locked, mail, pending, armyCount, type Letter } from '../sim/stories'
import { requests, completedDeal, currentRequest, deliver, type Request } from '../sim/contracts'
import { siteName } from '../sim/maze'
import { capacity, outsideDemand } from '../sim/forecast'
import { totalGross } from '../sim/season'
import { upkeep } from '../sim/town'
import { frame } from './below'
import { atlas } from '../sim/maze'
import { cargoPlan, cashPlan } from './insight'
import { riverLink } from './river'
import { walletButton } from './wallets'
import { charges, closeCost, moneyPolicy, riskLink } from './receipts'
import { shortReason } from './route'
import { s, ui, figures, routes, run } from './state'
import { B, C, I, IB, aside, bar, chip, count, empty, face, h, label, metric, modal, more, note, optionsOf, pct,
  small, split, sub, tally, words } from './common'
const bill=(text:string,n:number)=>split(text,'<b>'+tally(n)+'</b>','fact')
const names:Record<Entry['group'],string>={money:'Счета',people:'Люди',town:'Стан',road:'Дорога',office:'Гильдия'}
export function transactionList(t:number){
  const list=s.trades.filter(x=>x.turn===t)
  const init=t?s.reports[t-1].cash:pressure(s).cash
  return `${split('В начале декады','<b>'+init+'</b>','fact')}
    ${list.map(x=>bill(x.label+(x.gross?' · груз '+x.gross:''),x.amount)).join('')||note('Записей пока нет.')}
    ${split('Изменение · '+tally(gain(s,t)),'<b>Остаток '+(init+gain(s,t))+'</b>','total')}`
}
export function forecasts(){
  const q=mark(s)
  const {regular:turnCost,settle}=closeCost(figures.dist)
  const forecast=Math.round(figures.likely/25)
  const delta=Math.round(settle)
  return `<div class="metrics tight">
    ${metric('Добыча',figures.low+'–'+figures.high,'До вычета расходов, с учётом риска недобора и возможной доводки.')}
    ${metric('В план','≈ '+forecast,'Ожидаемая доля гильдии за эту декаду.')}
    ${metric('В кассу','≈ '+Math.round(figures.likely*.06),'До расходов.')}
    ${metric('Расходы',turnCost,'Содержание, походные припасы и вторые весы. Возможная плата меняле зависит от поступлений.')}
    </div>
    ${label('Взнос к концу месяца',s.collected+' / '+q)}${bar(s.collected,q,'','Светлая часть · ожидаемое поступление',forecast)}
    ${note('После рейсов и содержания около '+plus(delta)+' мон. Подряды, постой, месячные премии, особые сборы и долги считаются отдельно.') }
    ${cargoPlan()}${riskLink()}
    ${s.t%3===2&&s.collected+Math.floor(figures.high/25)<q?aside(s.t===8?'Даже верхней оценки не хватает до последней барки. Проверьте цели и темп.':'При таких выходах срок месяца не удержать. Позднее можно восполнить недобор.','warn','caution'):''}`
}
export function moneyPage(){
  const rule=pressure(s),total=totalGross(s)
  const paid=s.end?Math.max(0,s.t-1):s.t
  return `<div class="split page-title"><h2>Счета двора</h2>${B('open:charter','Условия грамоты '+I('scroll',16),'btn soft sm')}</div>
    <div class="ledger-grid">
    <article class="paper ledger">
    ${h('Приёмка',chip('За осень · '+total))}
    <div class="shares"><div style="width:70%">70</div><div style="width:20%">20</div><div style="width:6%">6</div><div style="width:4%">4</div></div>
    <div class="share-legend">${['Искатели','Владетель','Касса двора','Взнос гильдии'].map((k,i)=>`<span><i></i>${k} <b>${[total*.7,s.toll,total*.06,s.collected][i].toFixed(0)}</b></span>`).join('')}</div>
    ${walletButton()}
    ${!s.end?`${h('К этой барке',IB('review','scroll','Сверить выходы'))}
      ${forecasts()}
      ${routes.map(r=>B('team:'+r.g.id,`<div class="grow"><b>${r.g.name}</b> · ${r.view.hold||siteName(r.g.route)}
        <small>${r.view.stop||(r.view.hold?'Без добычи':!r.due?'Возвращение позже':words(['Утайка '+pct(r.leak),r.offer?'Доводка '+r.offer.value+' за '+r.offer.cost:'']))}</small></div>
        <b>${r.due?'≈ '+Math.round(r.money):'—'}</b>${I('chevron',15)}`,'rowbtn')).join('')}
      ${sub('Спрос на I–III ярусы',chip(outsideDemand(s)+' из '+capacity(s)))}${bar(outsideDemand(s),capacity(s),'gold')}
      ${note('По исчерпании спроса базовая цена ближней добычи падает вдвое. Глубокие ходы сохраняют цену.')}
      ${h('У весов',chip('Не сошлось · '+s.lost,s.lost?'risk':''))}
      <div class="stack">${(Object.keys(policies) as State['policy'][]).map(k=>{
        const chosen=k===s.policy
        return C('weight.'+k,`<b>${chosen?I('check',16)+' ':''}${policies[k].name}</b>
          <small>${moneyPolicy(k)}</small>`,'select-card'+(chosen?' on':''))
      }).join('')}</div>`:''}
      ${more('Кто продал мимо весов',note('Недобор в 50 монет может оказаться утайкой, поломкой или ошибкой. Риск растёт, если людям нечем заплатить за постой или они недовольны. Управляйте им через доверие, расчёт и торг. У дорогого груза и при выходах до отказа риск выше. Первая немедленная выплата в декаде приносит 1 доверие.'))}
    </article>
    <aside class="paper ledger">
      ${h('Касса',chip('Свободно · '+freeCash(s),'ok'))}
      <div class="metrics tight">${metric('В сундуке',s.cash)}${metric('Занято у весов',s.end?0:deposit(s))}
       ${metric('Долг',s.debt+' / '+rule.debt,'Предел поручительства',s.debt?'negative':'')}</div>
      ${!s.end?`${sub('До печати')}
      ${cashPlan()}
      ${bill('На выходы',-figures.fees)}${more('Содержание · −'+upkeep(s),charges())}
      ${s.policy==='audit'?bill('Второй весовщик',-3):''}
      ${obligations()}
      ${sub('Аванс гильдии',chip('Покрытий подряд · '+s.overdue+'/3',s.overdue?'risk':''))}
      ${note('За каждый аванс к долгу добавится 1 монета. Недостачу при расчёте покроют автоматически. К последней барке долг спишут из кассы.')}
      ${run.school&&!run.school.off&&s.debt+6<=rule.debt?B('sampleLoan','Проба аванса 5 · без подписи','btn soft sm'):''}
      <div class="row wraps">${[5,10,15].map(n=>C('loan.'+n,'Взять '+n,'btn soft sm','',''+(n+1+s.debt>rule.debt?'Лимит поручительства исчерпан.':''))).join('')}</div>
      ${s.debt?`<div class="row wraps">${[5,10,99].filter(x=>x===99||x<s.debt).map(n=>C('repay.'+n,n===99?'Вернуть весь долг':'Вернуть '+n,'btn soft sm')).join('')}</div>`:''}`:''}
      ${h('Движение денег',chip(d10(paid)))}
      ${riverLink()}
      ${transactionList(paid)}
      ${s.reports.slice(0,paid).reverse().map(x=>more(d10(x.turn)+' · '+plus(x.delta),transactionList(x.turn))).join('')}
    </aside></div>`
}
export function obligations(){
  const req=currentRequest(s),list=[]
  if(req&&!completedDeal(s,req))list.push(small('go:contracts',req.title)+' · '+deliver(s,req)+' / '+req.goal+
    '. Оплата +'+req.price+', если не успеть −'+req.penalty+'.')
  if(s.t<=5&&has(s,'roof')==='father')list.push('Слово плотнику · выходов Милена '+person(s,2).tours+' / 2 к концу октября.')
  if(s.t<=5&&has(s,'levy')==='load')list.push('В обоз · '+Math.min(2,armyCount(s))+' / 2 груза. По 4 мон. с каждого, штраф за недостачу 22.')
  if(s.t<=5&&has(s,'levy')==='delay')list.push('В конце октября придёт сборщик · 20 мон.')
  if(s.t<=5&&has(s,'roof')==='wait')list.push('В ноябре починят крышу за 5 мон.')
  if(s.t===8&&s.debt)list.push('При расчёте спишут долг · '+s.debt+' мон.')
  return list.length?aside(list.join('<br>'),'','scroll'):''
}

export function mailPreview(m:Letter){
  return B('open:letter.'+m.id,`${face(m.face,52)}<div class="grow"><small>${m.from}</small><b>${m.name}</b><small>${m.text.slice(0,76)}…</small></div>
    ${chip(m.due===s.t?'Сегодня':'До '+shortDate(m.due),m.due===s.t?'risk':'')}${I('chevron',15)}`,'rowbtn')
}
export function letter(id:string){
  const m=mail.find(x=>x.id===id)!,old=s.replies.find(r=>r.id===id)
  const available=!old&&pending(s).includes(m)
  const fallback=m.list.at(-1)!
  return modal(m.from,m.name,
    `<div class="letterhead">${face(m.face,83)}<p>${m.text}</p></div>
      ${available?`${split(label('До '+shortDate(m.due)),chip(freeCash(s)+' мон. · встреч '+meetLeft(s),'ok'))}
        <div class="answers">${m.list.map(a=>{
          const why=locked(s,a)
          return C('reply.'+id+'.'+a.id,`<div class="split"><b>${a.label}</b>
            <span class="price">${words([a.visit?I('quill',14)+' 1 встреча':'',a.cost?a.cost+' мон.':''])||I('chevron',16)}</span></div>
            <span>${a.impact}</span>${why?'<small>'+I('lock',13)+' '+why+'</small>':''}`,'select-card','',why)
        }).join('')}</div>
        ${note('Если не отвечать до срока · '+fallback.label.toLowerCase()+'.')}`:
        old?aside('<b>'+d10(old.turn)+' · '+old.line+'</b><br>'+m.list.find(a=>a.id===old.option)!.impact,'teal','check'):note('Письмо уже не требует ответа.')}`,
    (available&&id==='bert'?small('open:hero.18','Бертил')+small('open:site.yard','Учебный двор'):'')+
    (available&&['milen','levy'].includes(id)?small('open:site.clinic','Смотреть лечебницу '+I('arrow',15)):'')+
    B('close',available?'Отложить':'Назад','btn soft'),'medium')
}
function promise(r:Request){
  const done=completedDeal(s,r)
  const active=currentRequest(s,r.month)?.id===r.id,what=deliver(s,r)
  const reason=currentRequest(s)?'Месяц уже занят другим подрядом.':s.t%3===2?'Запись закрылась 20-го.':''
  return `<article class="paper contract">
    <div class="row">${face(r.face,58)}<div><small>${months[r.month]}</small><h3>${r.title}</h3></div></div>
    <p>${r.description}</p>
    ${split(r.check,'<b>'+what+' / '+r.goal+'</b>','check-contract') }${bar(what,r.goal)}
    <div class="row wraps">${chip('Оплата +'+r.price,'ok')}${chip('Штраф −'+r.penalty,'risk')}</div>
    ${note(r.extra)}
    ${active?aside(done?done==='win'?'Подряд оплачен':'Подряд сорван':'Подпись стоит. Расчёт с первой подходящей баркой.',done==='loss'?'warn':'teal','scroll'):
    s.end?'':C('agree.'+r.id,I('quill',16)+' Подписать · 1 встреча','btn soft full','',reason)}
    </article>`
}
function contracts(){
  const req=currentRequest(s)
  const alt=requests.filter(r=>r.month===Math.min(2,Math.floor(s.t/3)))
  return `${aside('Одна подпись до 20-го числа. Зачтут весь месяц. Оплата идёт в кассу. Взнос гильдии считают отдельно.','teal','scroll')}
    <div class="contracts">${(s.end?requests.filter(x=>currentRequest(s,x.month)?.id===x.id):alt).map(promise).join('')}</div>
    ${!s.end&&!req&&s.t%3===2?note('В этом месяце новые подписи уже не принимают.'):''}`
}
function reputation(){
  const repText:Record<keyof Reputation,string>={
    free:'Доверие открывает найм, договоры с вольными и приглашает ветеранов. От 65 риск утайки ниже ещё на 5 пунктов.',
    locals:'Растёт вместе с новыми дворами. От 65 открытие заведений дешевле на 2 монеты. Теснота отнимает доверие.',
    lord:'От 55 доверия зимнее содержание стоит 2 монеты вместо 5 за декаду. Ниже 35 оно стоит 9. При нуле заставу закроют.',
    guild:'Сроки, авансы и спасение людей. Если доверие кончится, двор отзовут досрочно.'
  }
  return `<div class="repute">
    ${(Object.keys(repText) as (keyof Reputation)[]).map((k,i)=>{
      const v=s.trust[k]
      return `<article class="paper reputation"><div class="row">${I(['group','town','crown','flag'][i],27)}
        <h3 class="grow">${repNames[k]}</h3><b>${v} / 100</b></div>${bar(v,100,v<25?'danger-bar':'')}
        ${note(repText[k])}</article>`
    }).join('')}</div>
    <div class="paper rep-book">${h('Кто о нас слышал',small('open:gate','К воротам'))}
    ${[
      ['Крачки','Доверие 38. Готовы обсуждать сезонный договор.'],
      [s.names[13],'Доверие 42. Следопытка хороша в разведке.'],
      ['Дирр','Доверие 55. Ветеран с восточной стороны горы.'],
      ['Белые совы','В начале октября придут при 58 доверия, позднее им хватит 45. Для договора нужны 55, лечебница, жилые дворы II и место для всех.']
    ].map(([k,v])=>split('<b>'+k+'</b>',v,'fact')).join('')}</div>`
}
const goEntry=(a:string)=>{
  const [k,v,t]=a.split('.')
  if(k==='finding'){
    const n=s.tales.findIndex(x=>x.team===Number(v)&&x.turn===Number(t))
    return n<0?'open:finding.'+v:'open:tale.'+n
  }
  if(k==='team'&&team(s,Number(v))?.gone)return 'open:people'
  if(k==='team')return 'team:'+v
  if(k==='maze')return 'inspect:'+v
  if(['hero','site','tale','charter','city','master','people','gate','neighbors','plot','invite','rival','vow','pool','house','emblem'].includes(k))return 'open:'+a
  return 'go:'+k
}
export function eventRow(r:Entry){
  const parts=`<div class="event-ico">${I(r.tone==='up'?'star':r.tone==='down'?'caution':r.tone==='story'?'quill':'info',16)}</div>
    <div class="grow"><b>${r.title}</b><small>${r.text}</small></div>${r.action?I('chevron',16):''}`
  return r.action?B(goEntry(r.action),parts,'rowbtn event '+r.tone):'<div class="rowbtn event '+r.tone+'">'+parts+'</div>'
}
export function byTurn(t:number,filter='all'){
  return s.records.filter(r=>r.turn===t&&(filter==='all'||r.group===filter))
}
export function talesOf(t:number){
  return s.tales.map((x,i)=>{
    if(x.turn!==t)return ''
    const remark=x.result.danger.code==='quiet'&&x.result.kind==='safe'?atlas[x.route].stock:x.result.danger.name
    return B('open:tale.'+i,`<span class="return-place">${frame(x.route)}</span><div class="grow">
      <small>${team(s,x.team).name} · ${siteName(x.route)}</small>
      <b>${remark}</b> ${chip(risks[x.result.kind],['lost','wound'].includes(x.result.kind)?'risk':'')}
      <small>${words([x.swap,x.turnBack.replace(/\.$/,''),'На весах '+x.gross])}</small>${x.reasons.length?'<small class="turn-insight">'+shortReason(i)+'</small>':''}</div>
      <span class="return-share"><b>+${x.receipt}</b><small>в план</small></span>${I('chevron',17)}`,
      'rowbtn tale-row','Читать, что случилось в походе')
  }).join('')
}
function history(){
  const t=ui.history===-1?Math.min(s.t,s.reports.length-(s.end?1:0)):ui.history
  const list=byTurn(t,ui.filter)
  const days=s.reports.map(r=>B('day:'+r.turn,`<div class="grow"><b>${d10(r.turn)}</b>
    <small>План ${r.levy} / ${r.quota}</small></div>${r.seal?chip(r.seal==='yes'?'Срок':'Недобор',r.seal==='yes'?'ok':'risk'):I('chevron',16)}`,'rowbtn'+(r.turn===t?' selected':'')))
  if(!s.end)days.push(B('day:'+s.t,d10(s.t)+' · сейчас','rowbtn'+(s.t===t?' selected':'')))
  return `<div class="history-grid">
    <aside class="paper">${h('Записи') }${days.reverse().join('')}</aside>
    <article class="paper">
    ${h(d10(t),s.reports[t]?small('open:report.'+t,'Сводка '+I('arrow',15)):'')}
    ${s.reports[t]?B('open:past.'+t,I('book',16)+' Что, если бы…','btn soft sm'):''}
    ${optionsOf([['filter:all','Всё'],...Object.entries(names).map(([k,v])=>['filter:'+k,v])],'filter:'+ui.filter,'small')}
    ${list.map(eventRow).join('')||empty('Пока нет записей в этом разделе.')}
    </article></div>`
}
function letters(){
  const inbox=pending(s)
  const answered=s.replies.filter(x=>mail.some(m=>m.id===x.id)).reverse()
  return `<div class="letters-grid"><div class="paper">
    ${h('Письма и просьбы',chip('Ждут ответа · '+inbox.length))}
    ${inbox.map(mailPreview).join('')||empty('Новых писем нет.')}
    ${obligations()}
    ${!s.end?small('go:contracts','Проверить подряды '+I('arrow',14)):''}
    </div><aside class="paper">
    ${h('Принятые решения')}
    ${answered.map(x=>B('open:letter.'+x.id,`<span class="grow"><small>${shortDate(x.turn)} · ${mail.find(m=>m.id===x.id)!.name}</small><b>${x.line}</b></span>${I('chevron',16)}`,'rowbtn')).join('')||note('Здесь останутся копии ответов.')}
    ${s.reports.length?small('go:history','Перейти к записям '+I('arrow',15)):''}
    </aside></div>`
}
export function bookPage(){
  const tab=ui.chapter
  return `<div class="split page-title"><h2>Книга двора</h2>${optionsOf([
    ['go:letters','Письма '+count(pending(s).length)],['go:contracts','Подряды'],['go:repute','Репутация'],['go:history','Летопись']],'go:'+tab)}</div>
    ${tab==='contracts'?contracts():tab==='repute'?reputation():tab==='history'?history():letters()}`
}
