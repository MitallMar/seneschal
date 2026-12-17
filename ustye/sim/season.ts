import type { State } from './types'
import { months, turns } from './data'
import { book, cash, crews, freeCash, gain, mark, merit, onBooks, posted, pressure, rep,
  requireThat, signed, spend, sum } from './core'
import { attend, privateSmith, roomCount, upkeep } from './town'
import { openPlot, visitSurveyor } from './plots'
import { arrive, morale, riverParty } from './people'
import { remake } from './maze'
import { freePlans } from './forecast'
import { onWatch } from './finds'
import { runTrips } from './travel'
import { closeMail, lateNews, reckon } from './stories'
import { settleIn } from './settlers'
import { fillOrders } from './pool'
import { weighWords } from './vows'
import { scout, weighBid } from './rival'
import { recordCity } from './city'
import { collect } from './contracts'

export function borrow(s:State,amount:number){
  requireThat([5,10,15].includes(amount),'Неизвестный размер аванса.')
  requireThat(s.debt+amount+1<=pressure(s).debt,'Превышен предел поручительства.')
  s.debt+=amount+1
  cash(s,amount,'credit','Краткий аванс')
  book(s,'money','note','Занято '+amount+' монет','Вернуть '+(amount+1)+' до ледостава.','money')
}
export function repay(s:State,amount:number){
  const n=Math.min(s.debt,amount)
  requireThat(n>0&&[5,10,99].includes(amount),'Ссуды нет.')
  spend(s,n,'credit','Возврат аванса')
  s.debt-=n
}
export function credit(s:State){
  if(s.cash<0){
    const money=-s.cash
    s.debt+=money+1
    s.overdue++
    cash(s,money,'credit','Покрытие обязательных расходов')
    rep(s,'guild',-6)
    book(s,'money','down','Гильдия внесла '+money+' монет','Долг с платой за аванс '+s.debt+
      ' из '+pressure(s).debt+'. Три покрытия подряд ведут к отзыву грамоты.','money')
  }else s.overdue=0
  if(s.t===turns-1&&s.debt>0&&s.cash>0){
    const paid=Math.min(s.cash,s.debt)
    cash(s,-paid,'credit','Окончательный расчёт')
    s.debt-=paid
  }
}
function outcome(s:State){
  const last=s.t===turns-1
  const reason=s.debt>pressure(s).debt?'Долг превысил предел поручительства в '+pressure(s).debt+' мон.':
    s.overdue>=3?'Двор три декады подряд не смог оплатить обязательные расходы.':
    s.trust.guild<=0?'Гильдия больше не доверяет этому двору.':
    s.trust.lord<=0?'Владетель закрыл заставу.':
    !last?'':
    s.collected<s.quota?'Гильдии не хватает '+(s.quota-s.collected)+' мон. до сезонного плана.':
    s.debt?'После расчёта осталось вернуть '+s.debt+' мон.':
    !signed(s).length?'К зиме не осталось ни одной своей или договорной группы хотя бы из двоих.':''
  if(reason){
    s.end='lost'
    s.reason=reason
  }else if(last){
    s.end='won'
    s.reason='Сезонный взнос внесён. Аванс погашен. На зиму есть кому остаться.'
  }
}
export const totalGross = (s:State)=>sum(s.trades.map(a=>a.gross))
export const depth = (s:State)=>Math.max(0,...s.teams.map(t=>t.progress))
export const finishedTeams = (s:State)=>crews(s).filter(a=>a.visits.includes(7)).length
export function monthly(s:State){
  const month=months[Math.floor(s.t/3)]
  if(s.t%3!==2)return ''
  if(s.collected>=mark(s)){
    rep(s,'guild',7);rep(s,'lord',4);merit(s,4,'charter')
    if(s.t<8)cash(s,8,'grant','Премия за срок')
    book(s,'office','up',month+' · срок выдержан',s.t<8?'Гильдия прислала 8 монет. Доверие гильдии +7, владетеля +4.':'Доверие гильдии +7, владетеля +4.','charter')
    return 'yes'
  }
  rep(s,'guild',-10);rep(s,'lord',-5)
  book(s,'office','down',month+' · ниже плана',s.t<8?'Доверие гильдии −10, владетеля −5. Недостачу можно покрыть позже.':'Барка уже ушла.','charter')
  return 'no'
}

export function close(s:State){
  requireThat(!s.end&&s.t<turns,'Эта партия окончена.')
  const base=upkeep(s)
  // Ordinary service in unanswered letters doesn't change a dispatch retroactively.
  runTrips(s)
  closeMail(s)
  if(s.policy==='audit'){cash(s,-3,'service','Второй весовщик');rep(s,'free',-2)}
  privateSmith(s)
  attend(s)
  collect(s)
  reckon(s)
  settleIn(s)
  weighWords(s)
  weighBid(s)
  morale(s)
  cash(s,-base,'upkeep','Содержание стана')
  s.master.wages+=base
  s.master.done+=s.master.sessions
  merit(s,1+s.master.sessions,'visit')
  const seal=monthly(s)
  credit(s)
  outcome(s)
  weighWords(s,true)
  s.reports.push({
    debt:s.debt,wounded:s.wounded,deaths:s.deaths,
    city:recordCity(s),turn:s.t,cash:s.cash,delta:gain(s),levy:s.collected,posted:posted(s),teams:crews(s).length,
    folk:onBooks(s).length,rooms:roomCount(s),fame:s.trust.free,quota:mark(s),
    stayed:signed(s).length,level:s.master.level,top:depth(s),seal,verdict:s.reason
  })
  s.t++
  if(s.end)return
  s.master.sessions=0
  for(const w of Object.values(s.street))w.used=0
  s.effects=s.effects.filter(e=>e.until>=s.t)
  if(s.policy!=='normal'&&freeCash(s)===0){
    s.policy='normal'
    book(s,'money','note','Весы вернулись к обычной записи','На прежние условия нет свободного серебра.','money')
  }
  remake(s)
  onWatch(s)
  lateNews(s)
  visitSurveyor(s)
  if(openPlot(s)==='street')riverParty(s)
  arrive(s)
  fillOrders(s)
  scout(s)
  freePlans(s)
}
