import type { Person, Transfer } from '../sim/types'
import { byOwner } from '../sim/homes'
import { funds, inTown, labels, purse } from '../sim/wallets'
import { party, person, shortDate, team } from '../sim/core'
import { siteName } from '../sim/maze'
import { places } from '../sim/shops'
import { status } from '../sim/data'
import { s } from './state'
import { B, I, aside, chip, empty, face, h, metric, modal, more, note, small, split, sub, tally, words } from './common'

const line=(label:string,n:number)=>split(label,'<b>'+n+' мон.</b>','fact')
export function walletButton(){
  const {spent}=funds(s)
  return B('open:wallets',I('group',16)+' Личные счета · в стане потратили '+spent+' '+I('arrow',15),'btn soft sm full')
}
export function cashbooks(){
  const f=funds(s)
  const sections=[['Личные вещи',f.goods],['Постой и бани',f.board],['Складчина',f.pooled],['Вклады и дома',f.invest]] as const
  const bill=line('70% учтённой добычи',f.share)+line('Разовые премии вольным за выходы',f.premium)+
    line('Остатки у старших до дележа',f.held)+line('На руки с выходов',f.issued)
  return modal('Счета · За всю осень','Деньги искателей',
    `<div class="metrics tight">${metric('Привезли',f.first)}${metric('Получили',f.earned)}${metric('Потратили',f.spent)}${metric('Осталось',f.purses)}</div>
    ${note(f.away?'В стане осталось '+f.here+' мон. За теми, кто уехал или погиб, числится ещё '+f.away+' мон.':'Все сбережения пока в стане.')}
    ${more('Как разделили добычу · '+f.issued+' мон. на руки',bill+
      note('Целые монеты делят между участниками выхода. Остаток ждёт следующего расчёта отряда. Сверх этого люди получили ещё '+(f.earned-f.issued)+' мон. при найме, за зимовку и в помощь.'))}
    ${h('Что досталось стану',chip(f.spent+' мон.'))}
    ${f.spent?`<div class="shares privat" aria-hidden="true">${sections.map(([,n])=>`<div style="flex:${n};min-width:0;${n?'':'display:none'}"></div>`).join('')}</div>
    <div class="share-legend">${sections.map(([key,n])=>`<span><i></i>${key} <b>${n}</b></span>`).join('')}</div>
    ${note('Это продажи и вклады в заведения. В свою кассу филиал забирает только оговорённую долю семейного постоя.')}`:
      note('После возвращения люди расплатятся за постой и услуги. Об оснастке вскладчину можно договориться после первой продажи.')}
    ${s.homes.length?small('open:houses','Из них на частные дома · '+f.housing+' мон. '+I('arrow',15)):''}
    ${s.pools.length?`<div class="row wraps">${s.pools.map(p=>B('open:pool.'+p.team,'Складчина · '+team(s,p.team).name+' '+I('chevron',14),'btn soft sm')).join('')}</div>`:''}
    ${sub('Кошельки',chip('Монеты'))}
    ${f.rows.map(x=>{
      const g=party(s,x.p.id)
      return B('open:pocket.'+x.p.id,`${face(x.p.id,40)}<span class="grow"><b>${s.names[x.p.id]}</b>
        <small>${words([g?.name||status[x.p.status],x.initial+' при себе',tally(x.earn),tally(-x.cost)])}</small></span><b>${x.p.money}</b>${I('chevron',15)}`,'rowbtn')
    }).join('')}`,small('open:neighbors','Вкладчики стана')+B('close','Закрыть','btn soft'),'medium')
}
function label(p:Person,r:Transfer){
  const n=labels[r.use],x=r.ref
  if(x!=null&&r.use==='loot')return small('open:tale.'+x,n+' · '+siteName(s.tales[x].route))
  if(x!=null&&r.use==='pool')return small('open:pool.'+x,n+' · '+team(s,x).name)
  if(r.use==='home')return small('open:house.'+byOwner(s,p.id)!.key,n)
  if(r.use==='stake'&&p.stake)return small('open:site.'+p.stake.site,n+' · '+places[p.stake.site].n)
  if(r.use==='winter')return small('open:rival',n)
  if(r.use==='upgrade'||r.use==='repair')return small('open:site.forge',n)
  if(r.use==='bath'||r.use==='bed')return small('open:site.'+(r.use==='bath'?'bath':'inn'),n)
  return n
}
export function cashbook(id:number){
  const p=person(s,id),x=purse(s,p)
  let amount=x.initial
  return modal('Личный счёт · '+status[p.status],s.names[id],
    `<div class="metrics tight">${metric('При себе',x.initial)}${metric('Получено',x.earn)}
      ${metric('Расходы',x.cost||0)}${metric('Остаток',p.money)}</div>
    ${!inTown(p)?aside('Сейчас вне стана. Показан остаток по последней записи.','','book'):''}
    ${sub('По порядку',chip('Изменение · остаток'))}
    ${x.list.map(r=>{
      amount+=r.amount
      return split(shortDate(r.turn)+' · '+label(p,r),'<b>'+tally(r.amount)+' &nbsp; '+amount+'</b>','fact')
    }).join('')||empty('Ещё нет ни одной записи.')}
    ${note('Постой, личное снаряжение и вклад в заведение оплачиваются людьми из собственных средств. Открывайте строки, чтобы увидеть поход, мастерскую или общий заказ.')}`,
    small('open:wallets','Общий расчёт')+B('open:hero.'+id,'О человеке','btn soft'),'medium')
}
