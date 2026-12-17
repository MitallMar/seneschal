import { messenger } from './finds'
import { bidNotice } from './rival'
import { plots } from '../sim/plots'
import { fateOfStreet, landReminder } from './plot'
import { residents } from '../sim/settlers'
import { mayLeave } from './locals'
import { artNames, dayName, freeDay } from '../sim/master'
import { methods } from '../sim/crews'
import type { Plot, Tactic, State, Site, Good, Order, Origin } from '../sim/types'
import { folk, levels, modes, months, origins, policies, skills, talents } from '../sim/data'
import { d10, meetLeft, meetings, plus, pressure, shortDate, signed, team } from '../sim/core'
import { siteName } from '../sim/maze'
import { places, wares } from '../sim/shops'
import { applyPlan } from '../sim/game'
import { pending, mail } from '../sim/stories'
import { requests } from '../sim/contracts'
import { depth, totalGross } from '../sim/season'
import { legacy } from '../sim/epilogue'
import { rescuePower } from '../sim/travel'
import { s, run, routes, figures, base } from './state'
import { B, I, art, aside, chip, count, empty, expected, face, h, metric,
  modal, more, note, pct, schoolCount, skillsAvailable, small, split, sub, tally, words } from './common'
import { undecided } from './compare'
import { byTurn, eventRow, forecasts, obligations, talesOf, transactionList } from './book'

export function calendar(){
  const rule=pressure(s)
  return modal('3256 год · 56-й год Прилива','Осенние барки',
    months.map((m,i)=>{
      const t=i*3,now=s.t>=t&&s.t<t+3&&!s.end
      return `<article class="cal ${now?'present':''}">
        ${split('<h3>'+m+'</h3>',chip('План · '+rule.marks[i],now?'ok':''))}
        ${note(['Примите первых людей и выберите промысел.','Военный сбор. Следите за обещаниями и переменой ходов.','Зимний подвоз обойдётся в 2–9 монет за декаду, в зависимости от доверия владетеля. На дальний спуск уходите до последней декады.'][i])}
        <div class="days">${[t,t+1,t+2].map(n=>{
          const r=s.reports[n]
          const title=`<b>${d10(n)}</b><small>${r?'Взнос '+r.levy+' · касса '+r.cash:s.t===n&&!s.end?'Сейчас':n===8?'Последняя барка':n%3===2?'Сверка плана':n%3===1?'Последний подряд':'Новый месяц'}</small>`
          return r?B('open:report.'+n,title,'select-card'):`<div class="select-card ${n===s.t&&!s.end?'on':''}">${title}</div>`
        }).join('')}</div>
      </article>`
    }).join('')+note('Девять равных декад по 10 дней. Итоги прошлых барок можно читать в любой момент.'),
    B('open:charter','К грамоте','link')+B('close','Закрыть','btn primary'),'medium')
}
export function actionName(state:State,cmd:string){
  const [op,a,b,c]=cmd.split('.')
  const shop=places[a as Site],title=shop?.n||'',d=folk(Number(a))?.n||''
  const group=team(state,Number(a))?.name||''
  switch(op){
  case 'counter':return 'Подъёмные на зиму'
  case 'reference':return 'Рекомендация соседям'
  case 'plot':return 'Разметка · '+plots[a as Plot].title
  case 'deed':return 'Расчёт с артелью'
  case 'build':return 'Открытие · '+title
  case 'refine':return 'Доводка · '+title
  case 'fund':return 'Наставник · '+title
  case 'path':return title+' · '+(state.street[a as Site].path==='none'?shop.branches:shop.mastery)[b==='one'?0:1][0]
  case 'buy':return 'Купить · '+wares[a as Good].n
  case 'equip':{
    const x=state.kit.find(x=>x.id===Number(a))
    return (x?wares[x.good].n:'Оснастка')+' → '+(b==='store'?'кладовая':team(state,Number(b)).name)
  }
  case 'armor':return (b==='new'?'Новые доспехи · ':'Починка · ')+d
  case 'day':return artNames[a as Origin]+' · '+dayName(state,a as Origin,+b)
  case 'study':return 'Школа · '+origins[a as Origin].name
  case 'talent':return 'Приём · '+talents.find(x=>x.id===a)?.name
  case 'invite':return 'Гонец за искателем · '+d
  case 'hire':return 'Наём · '+d
  case 'move':return d+' → '+(Number(b)<0?'резерв':team(state,Number(b)).name)
  case 'form':return 'Новый отряд'
  case 'method':return group+' · '+methods[b as Tactic].name
  case 'lead':return group+' · ведёт '+folk(Number(b)).n
  case 'fire':return 'Расторгнуть договор · '+d
  case 'focus':case 'tutor':return d+' · '+(op==='focus'?'учить ':'урок · ')+skills[Number(b)]
  case 'healer':return 'Лекарь · '+d
  case 'keep':return 'Поддержка · '+d
  case 'order':case 'offer':return words([group,modes[c as Order].name,!['train','rest'].includes(c)&&siteName(Number(b))])
  case 'via':return group+' · смена подхода'
  case 'backup':return group+' · запасной путь'
  case 'sign':return 'Договор · '+group
  case 'signal':return (Number(b)>=4?'Ответ гонцу · ':'Помощь · ')+group
  case 'rescue':return 'Помощь · '+group
  case 'survey':return 'Сверка · '+siteName(Number(a))
  case 'weight':return 'Весы · '+policies[a as State['policy']].name
  case 'agree':return 'Подряд · '+requests.find(x=>x.id===a)?.title
  case 'reply':return mail.find(x=>x.id===a)?.list.find(x=>x.id===b)?.label||'Письмо'
  case 'loan':return 'Аванс · '+a
  case 'repay':return 'Возврат аванса'
  default:return 'Распоряжение'
  }
}
function actionList(){
  let current=base
  return run.draft.map(cmd=>{
    const name=actionName(current,cmd),next=applyPlan(current,[cmd])
    const money=next.cash-current.cash,visit=next.master.sessions>current.master.sessions
    current=next
    return split((visit?I('quill',14)+' ':'')+name,money?tally(money):'','fact')
  }).reverse().join('')||empty('Распоряжений пока нет.')
}
export function meetingsPanel(){
  return modal('На десять дней','Личные встречи',
    `<div class="meetings">${Array.from({length:meetings(s)},(_,i)=>`<span class="${i<s.master.sessions?'used':''}">${I('quill',22)}</span>`).join('')}
    <b>Свободно · ${meetLeft(s)} из ${meetings(s)}</b></div>
    ${note('Встреча нужна для найма, части переговоров, наставника, открытия заведения и срочной помощи. Печать, покупка вещей, расстановка людей и выбор навыков её не занимают.')}
    <div class="menu-grid">${B('go:letters','Письма','btn soft') }${B('go:contracts','Подряды','btn soft')}
    ${B('open:gate','Найм','btn soft')}${B('go:sites','Заведения','btn soft')}</div>
    ${small('open:changes','Как изменился план '+I('arrow',15))}
    ${h('Распоряжения',count(run.draft.length))}${actionList()}`,
    (run.draft.length?B('open:reset','Снять всё','link negative')+B('undo',I('undo',16)+' Отменить последнее','btn soft'):B('dismiss','К делам','btn primary')),'medium')
}
export function reset(){
  return modal('До печати','Снять все распоряжения?',
    note('Люди, вещи, деньги и свободные встречи вернутся к началу текущей декады. Прожитые дни сохранятся.'),
    B('close','Нет','btn soft')+B('reset','Снять всё','btn danger'))
}
export function review(){
  const letters=pending(s).filter(a=>a.due===s.t)
  const blocked=figures.free<0
  return modal('Перед печатью · '+(s.t+1)+' из 9',d10(s.t),
    `${s.t===8?aside('Последняя барка. После расчёта спишут долг и проверят условия грамоты. Каждый пропавший отряд потребует зимнего поиска за 18 монет сверх первого взноса.','warn','snow'):''}
    ${undecided()}${forecasts()}
    ${run.draft.length?small('open:changes','Сравнить с началом декады '+I('arrow',15)):''}
    ${blocked?aside('На припасы не хватает '+-figures.free+' монет. '+small('go:money','К авансам и весам'),'warn','coin'):''}
    ${obligations()}
    ${h('Что делают отряды',small('go:teams','Изменить'))}
    ${routes.map(r=>{
      const g=r.g,v=r.view
      let extra=words([modes[g.order].name,'цель '+pct(v.clear),'травма или пропажа '+pct(v.injured),r.due?'к этой барке':'ждём '+shortDate(v.job.due)])
      if(g.missing){
        const m=rescuePower(s,g)
        extra='Поиск · '+m.value+' из '+m.need+'. '+(m.deficit>0?'Может быть поздно.':'Помощи достаточно.')
      }else if(v.stop)extra=v.stop+' Останутся отдыхать.'
      else if(v.hold)extra='Останутся в стане.'
      return B('team:'+g.id,`${face(g.lead,44)}<div class="grow"><b>${g.name} · ${expected(g)}</b><small>${extra}</small></div>
        ${v.risk||v.stop||g.missing?I('caution',18):I('chevron',16)}`,'rowbtn'+(v.stop||v.risk||g.missing?' urgent':''))
    }).join('')||aside('Некому выходить. '+small('open:gate','Собрать отряд'),'warn','caution')}
    ${routes.map(r=>messenger(r.g,true)).join('')}
    ${bidNotice(true)}${landReminder()}${mayLeave()}
    ${letters.length?sub('Без ответа случится следующее')+
      letters.map(m=>B('open:letter.'+m.id,`${face(m.face,34)}<span class="grow"><b>${m.name}</b>
      <small>${m.list.at(-1)!.label}. ${m.list.at(-1)!.impact}</small></span>${I('chevron',15)}`,'rowbtn urgent')).join(''):''}
    ${!signed(s).length?aside('К зиме нужен хотя бы один договорной или свой отряд от двух человек.','warn','caution'):''}
    ${skillsAvailable()||schoolCount()||meetLeft(s)||freeDay(s)?`<div class="row wraps reminders">
      ${skillsAvailable()?small('open:master','Умения · '+skillsAvailable()):''}
      ${freeDay(s)?small('open:personal',s.t%3===2?'Последний личный день месяца':'Личное участие'):''}
      ${schoolCount()?small('go:sites','Специализации · '+schoolCount()):''}
      ${meetLeft(s)?small('open:meetings','Свободные встречи · '+meetLeft(s)):''}</div>`:''}
    ${more('Распоряжения · '+run.draft.length,actionList())}
    ${note('Печать завершает декаду. Назад эти десять дней не вернуть.')}`,
    B('dismiss','К делам','link')+(blocked?B('go:money','Пополнить кассу','btn primary'):B('seal','Поставить печать '+I('next',19),'btn primary')),'medium')
}
export function report(t:number){
  const r=s.reports[t]
  if(!r)return calendar()
  const now=r.turn===s.t-1
  const lines=byTurn(t).filter(x=>!x.action?.startsWith('tale.'))
  const important=lines.filter(x=>x.tone!=='note'||x.action==='letters')
  const upcoming=now&&!s.end?base.records.filter(x=>x.turn===s.t):[]
  const due=r.levy-(t?s.reports[t-1].levy:0)
  const tales=talesOf(t)
  const next=now&&s.end
  return modal('Барка · '+(t+1)+' из 9',d10(t),
    `<div class="metrics tight">${metric('Товар',r.posted)}${metric('Внесли',plus(due))}
      ${metric('С начала осени',r.levy+' / '+r.quota)}${metric('Касса',r.cash+' '+tally(r.delta))}</div>
    ${r.seal?aside(r.seal==='yes'?'Месячный срок выдержан.'+(t<8?' Премия 8 монет.':''):
      t<8?'Срок пропущен. Ещё можно наверстать.':'План не выполнен.',r.seal==='yes'?'teal':'warn','flag'):''}
    ${tales?sub('Вести из лабиринта','<small>Откройте рассказ</small>')+tales:''}
    ${upcoming.length?sub('Утром у крыльца')+upcoming.slice(0,3).map(eventRow).join(''):''}
    ${important.length?sub('Что изменилось')+important.slice(0,6).map(eventRow).join(''):''}
    ${more('Все записи за декаду · '+lines.length,lines.map(eventRow).join(''))}
    ${more('Как сошлись деньги',transactionList(t))}
    ${!next&&now?note('Сейчас '+d10(s.t)+'. Новые письма · '+pending(s).length+'. Встречи восстановлены.'):''}`,
    B('go:history','Летопись','link')+B(next?'open:ending':'close',next?'Судьба двора '+I('arrow',16):now?'К новой декаде '+I('next',16):'Закрыть','btn primary'),'medium')
}
export function ending(){
  const x=legacy(s)
  return modal(x.won?'Первая осень · Грамота в силе':'Уступка дороги · Грамота отозвана',x.won?'Ключ остаётся дома':'Двор забрал откупщик',
    `${art('keys','end-art '+(x.won?'keep-keys':'lose-keys'))}
      <p class="end-copy">${x.hearth}</p>
      ${aside('<b>'+s.reason+'</b><br>'+x.future,x.won?'teal':'warn',x.won?'flag':'scroll')}
      <div class="metrics tight">
        ${metric('Взнос',s.collected+' / '+s.quota)}${metric('Касса',s.cash)}${metric('Долг',s.debt)}
        ${metric('Отрядов по договору',x.reliable)}</div>
      ${h(x.keys===2?'Две связки ключей':x.keys===1?'Одна связка ключей':'На ближних жилах')}
      <p>${x.road}</p>
      ${note(x.craft)}${fateOfStreet()}
      ${small('open:neighbors','Остаются со своим вкладом · '+residents(s).length+' '+I('arrow',15))}
      <div class="metrics tight">
        ${metric('Добыча',totalGross(s))}${metric('Глубина',levels[depth(s)])}${metric('У Белой двери',x.visits)}
        ${metric('Старшина',s.master.level+' ур.')}</div>
      ${note(words(['Ушли · '+s.exits,'Погибли · '+s.deaths,'Травм · '+s.wounded,'Неожиданностей · '+s.surprises]))}
      ${x.portraits.map(p=>B('open:hero.'+p.id,face(p.id,42)+'<span class="grow">'+p.text+'</span>'+I('chevron',16),'rowbtn')).join('')}
      ${x.won?more('Какой город здесь может вырасти',art('03-gorod','full-art')+note('Так могло бы выглядеть Устье через несколько лет. В этой игре вы прожили первую осень.')):
      more('Что можно сделать иначе',note(s.collected<s.quota?'В провалах плана проверьте спрос и простои. Второй отряд может осваивать соседний участок. Доводка в мастерских добавляет стоимость, но требует серебра. Риск оправдан, если есть кому идти на помощь.':'Удержите запас на содержание и поиск. Попробуйте пригласить вторую группу, пока первая ещё готова выходить.'))}
      ${B('dismiss','Осмотреть стан и записи','link')}`,
      B('retry',I('reset',16)+' Та же осень','btn soft')+B('setup','Другая партия '+I('arrow',16),'btn primary'),'wide')
}
