import type { State, Team, Preview } from '../sim/types'
import { activeFolk, deposit, freeCash, mark, meetLeft, plus, pressure, shortDate, team } from '../sim/core'
import { alternative } from '../sim/school'
import { upkeep } from '../sim/town'
import { weighing } from '../sim/receipt'
import { atlas } from '../sim/maze'
import { homeForecast, restAtHome } from '../sim/strain'
import { preview } from '../sim/forecast'
import { figures, s } from './state'
import { aside, more, note, small, split, tally } from './common'

const round=Math.round
export function reserve(price=0){
  // The audit deposit itself pays the second clerk. Don't count it twice.
  return freeCash(s)-figures.fees-upkeep(s)-price
}
export function bridge(gap:number){
  const n=[5,10,15].find(a=>a>=gap&&a+1+s.debt<=pressure(s).debt)
  return (gap>0?'Не хватает '+gap+' мон. ':'')+
    (n?'Аванс +'+n+' сейчас, вернуть '+(n+1)+' к зиме. ':'Одного доступного аванса не хватит. ')+
    (deposit(s)?'Верните расчёт «По записи», чтобы освободить '+deposit(s)+' мон. ':'')+
    'До печати можно отменить расход (Z) или сократить дорожные припасы. '+small('go:money','Счета')
}
export function spendNote(price:number){
  const gap=price-freeCash(s)
  if(gap>0)return note('На покупку свободно '+freeCash(s)+'. '+bridge(gap))
  const rest=reserve(price)
  return note('После оплаты в кассе '+(s.cash-price)+'. '+(rest<0?'До выручки на припасы и содержание не хватает '+(-rest)+'. '+small('go:money','Как покрыть'):
    'Сверх залога, припасов и содержания останется '+rest+'.'))
}
export function cashPlan(){
  const o=figures.dist
  const side=figures.refund+o.service-o.commission-o.refining-o.hire
  const rest=reserve()
  const after=s.cash+o.amount*.06+side-upkeep(s)-weighing(s.policy)-figures.fees
  return `<div class="reckoning">
    ${split('<b>В кассе '+s.cash+'</b>','Долг '+s.debt+' / '+pressure(s).debt)}
    ${note('У весов занято '+deposit(s)+', дорожные припасы '+figures.fees+', содержание '+upkeep(s)+' за декаду.')}
    ${split('Запас без выручки','<b>'+tally(rest)+'</b>')}
    ${note('С приёмки ждём ≈ '+round(o.amount*.06)+' мон. Остаток ≈ <b>'+round(after)+'</b> с учётом рейсов, весов и содержания. Прочие выплаты, постой, подряды и премии отдельно.')}
    ${figures.free<0?aside('На отправку денег нет. '+bridge(-figures.free),'warn'):rest<0?aside('Без выручки есть риск долга. '+bridge(-rest),'warn'):''}
  </div>`
}
export function cargoPlan(f=figures){
  const n=3-s.t%3,need=f.dist.target,avg=round(f.likely)
  const left=Math.max(0,need-avg)
  const pace=n===1?(need>f.high?'Даже лучший рейс не закроет срок.':need<=f.low?'Хватает даже нижней оценки.':'Срок зависит от встреч и приёмки.'):
    left?'Потом потребуется в среднем ≈ '+Math.ceil(left/(n-1))+' за барку. '+(avg*n<need?'Нынешний темп ниже нужного.':'При таком среднем успеваем.'):'Средняя оценка уже покрывает рубеж.'
  return `<div class="reckoning">
    <b>К ${shortDate(s.t+n-1)} · ${need?'ещё '+need+' товара':'рубеж пройден'}</b>
    ${note('Взнос '+s.collected+' из '+mark(s)+'. Барок до сверки · '+n+'. Сейчас ожидается ≈ '+avg+' ('+f.low+'–'+f.high+'). '+(need?pace:''))}
    ${need&&avg*n<need?note('Сравните свежую жилу без соседей, снаряжение и темп. Дальний отряд может опоздать. '+small('go:maze','На карту')):''}
  </div>`
}
export function routeCost(g:Team,v:Preview){
  const f=alternative(s,g),delta=round(f.likely-figures.likely)
  const j=v.job
  const rows=v.hold?[]:homeForecast(s,v,atlas[j.route].tier)
  const recovery=restAtHome(s).fatigue
  const peak=Math.max(0,...rows.map(x=>x.fatigue))
  return `<div class="dispatch-cost">
    ${!v.hold&&!v.stop?note('Припасы '+j.fee+' · возврат '+shortDate(j.due)+'. '+(j.due>s.t?'К этой барке груза не будет.':'')):''}
    ${note('Все отряды к барке ≈ <b>'+round(f.likely)+'</b> товара ('+plus(delta)+' к приказам), в кассу ≈ '+round(f.likely*.06)+' до расходов.')}
    ${f.free<0?aside(bridge(-f.free),'warn'):''}
    ${rows.length&&!v.stop?more('Усталость после возвращения · до '+peak+(peak>=6?' · нужен отдых':''),
      rows.map(x=>split(s.names[x.p.id],'<b>'+x.p.fatigue+' → '+x.fatigue+'</b>','fact')).join('')+
      note('С учётом восстановления дома (до '+recovery+'). При 6 следующий выход закрыт. Отдых снимает до 6 за декаду.')):''}
    ${g.order==='rest'?note('Вся декада без добычи. До −6 усталости, тяга снизится.'):''}
  </div>`
}
export function evening(before:State,after:State,id:number){
  const group=team(before,id)
  const status=(state:State)=>{
    const v=preview(state,team(state,id))
    return v.hold||v.stop||'выход доступен · успех '+v.clear+'%'
  }
  return '1 личный день месяца · 0 монет · 0 встреч. Вечер не занимает место выхода в этой декаде. Приказ остаётся в силе. '+
    'До — '+status(before)+'. После — '+status(after)+'. Усталость / настроение · '+
    activeFolk(before,group).map(p=>{
      const q=after.folks.find(a=>a.id===p.id)!
      return before.names[p.id]+' '+p.fatigue+'→'+q.fatigue+' / '+p.mood+'→'+q.mood
    }).join(', ')+'.'
}
export function contractReminder(){
  return s.t%3===1&&!s.replies.some(x=>x.id==='request'+Math.floor(s.t/3))?
    aside('Последняя декада для подряда. '+(meetLeft(s)?'Нужна одна встреча, свободно '+meetLeft(s)+'.':'Встреч не осталось. Можно отменить расход встречи до печати.')+' '+small('go:contracts','К покупателям'),'warn'):''
}
