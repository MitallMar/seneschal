import type { Team, Order } from '../sim/types'
import { shortDate, mark } from '../sim/core'
import { modes } from '../sim/data'
import { canPlan, effectOf, otherRoutes, simpleOrder, workModes } from '../sim/routes'
import { siteName } from '../sim/maze'
import { s, ui, figures } from './state'
import { percent } from './receipts'
import { B, I, aside, chip, empty, face, label, modal, note, pct, small, split, sub } from './common'

const coins=(x:number)=>String(Math.round(x*10)/10).replace('.',',')
const goal=()=>mark(s)<=s.collected
export function planLink(choice:Team){
  if(s.end)return ''
  const g=s.teams[choice.id]
  const changed=choice.order!==g.order||choice.route!==g.route||choice.backup!==g.backup||choice.via!==g.via
  const x=changed?effectOf(s,choice):undefined
  const a=figures.likely/25
  const left=changed&&x?.view.stop?'Без выхода':x&&x.blocked>0?'Не хватает '+x.blocked+' мон.':
    'Все отряды · ≈'+coins(a)+(x&&Math.abs(x.total-a)>=.05?' → '+coins(x.total):'')
  const right=goal()?'План закрыт':x?.ok||figures.dist.ok?
    percent(figures.dist.ok)+(x&&Math.abs(x.ok-figures.dist.ok)>.0001?' → '+percent(x.ok):''):'Все цели'
  return B('open:destinations.'+g.id+'.'+simpleOrder(g,choice.order),
    '<span>'+left+'</span><b>'+right+' '+I('chevron',13)+'</b>','route-totals',
    'Средний взнос всех отрядов и шанс закрыть план этой баркой. Сравнить направления.')
}
export function destinationPage(group?:number,tempo?:Order){
  const crews=canPlan(s)
  const g=crews.find(x=>x.id===group)||crews.find(x=>x.id===ui.selected)||crews[0]
  if(!g)return modal('К этой барке','Все поручения в силе',empty('Нет отрядов, которым можно поменять маршрут.'))
  const mode=simpleOrder(g,tempo),rows=otherRoutes(s,g,mode)
  const name='replace:destinations.'
  const date=shortDate(s.t)
  const remaining=mark(s)-s.collected
  return modal('К этой барке · '+date,'Куда отправить отряд',
    `<div class="row wraps test-troop">${crews.map(x=>B(name+x.id+'.'+simpleOrder(x,mode),face(x.lead,25)+x.name,'btn sm '+(x.id===g.id?'teal':'soft'))).join('')}</div>
    ${sub('Темп',chip(g.type==='free'?'Уговор за премию':'Своё распоряжение'))}
    <div class="row wraps">${workModes(g).map(k=>B(name+g.id+'.'+k,modes[k].name,'btn sm '+(mode===k?'teal':'soft'))).join('')}</div>
    ${aside('Сейчас по всем отрядам в среднем <b>'+coins(figures.likely/25)+' мон.</b> к '+date+
      (remaining>0?'. До плана '+remaining+'. Шанс выполнить этой баркой <b>'+percent(figures.dist.ok)+'</b>.':'. План месяца выполнен.'),'teal','flag')}
    ${note('Выберите строку, чтобы рассмотреть выход на карте. Поручение подтвердите там. В последней колонке общий шанс закрыть план к '+date+'.')}
    <div class="itinerary">
      <div class="journey-row">${['Участок','Успех / срыв','Отряд','Все к '+date,'План'].map(x=>'<small>'+x+'</small>').join('')}</div>
      ${rows.map(x=>{
        const marginal=x.total-figures.likely/25
        const bad=x.view.stop||x.blocked>0
        const extra=x.view.stop|| (x.blocked>0?'Не хватает '+x.blocked+' мон.':'')
        const selected=x.route===g.route&&mode===g.order
        const info=[!x.due&&!bad?'Позднее · '+shortDate(x.view.job.due):'',x.charge?'Премия '+x.charge:'',x.view.rivals.length?'Спор за жилу':''].filter(Boolean).join(' · ')
        return B('consider:'+g.id+'.'+x.route+'.'+mode,
          `<span><b>${siteName(x.route)}</b>${selected?'<small>В плане</small>':''}</span>
          <span>${x.view.stop?'Отказ':'<b>'+pct(x.view.clear)+'</b> <b class="'+(x.view.injured?'negative':'')+'">'+pct(x.view.injured)+'</b>'}</span>
          <span>${x.view.stop?'—':coins(x.levy)}</span>
          <b class="${Math.abs(marginal)<.05?'':marginal>0?'positive':'negative'}">${coins(x.total)}</b>
          <span>${goal()?I('check',16):percent(x.ok)}</span>
          ${extra||info?'<small class="colwide '+(extra?'negative':'')+'">'+(extra||info)+'</small>':''}`,
          'journey-row'+(selected?' current':''),'Открыть на карте · '+siteName(x.route))
      }).join('')}
    </div>
    ${note('Взносы в монетах. В столбце отряда средняя доля в день возвращения. Для дальних выходов условия и расчёт у весов ещё могут измениться. В общий взнос входят только те, кого ждут сейчас.')}
    ${split(label('Цель'),small('open:charter','Условия грамоты'))}
    ${note('При смене цели проводник выберет доступный путь сам. Запасной ход можно добавить на карте. Срыв включает травмы и пропажу.')}`,
    small('open:receipts','Расчёт у весов')+B('close','Закрыть','btn soft'),'wide')
}
