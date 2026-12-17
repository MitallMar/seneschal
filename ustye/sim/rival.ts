import type { Bid, State } from './types'
import { byOwner } from './homes'
import { pocket } from './wallets'
import { levels } from './data'
import { book, cash, dice, freeCash, idle, lit, meeting, meetLeft, merit, mood, onBooks, party,
  person, remember, rep, requireThat, shortDate, spend } from './core'
import { leave, options } from './people'
import { places } from './shops'

// A rival looks at known accomplishments. The offer is personal for salaried
// adventurers, but a pre-existing company negotiates and leaves together.
export function scout(s:State){
  if(s.bid||s.t<4||s.t>5)return
  const candidates=onBooks(s).flatMap(p=>{
    const g=party(s,p.id)
    if(!g||!idle(g)||byOwner(s,p.id)||p.level<3||p.debt||p.injured||[14,18].includes(p.id))return []
    const proof=s.tales.filter(x=>x.people.includes(p.id)&&['safe','touch'].includes(x.result.kind)).length
    if(proof<2)return []
    const site=options(s,p).id,grade=Math.min(4,p.level)
    if(lit(s,site)>=grade)return []
    const score=p.level*7+Math.min(5,proof)+p.highest*2+p.wait*2+dice(s,'rival.'+p.id,8)
    const people=g.type==='house'?[p.id]:g.members.slice()
    const price=10+p.level*5+4*(people.length-1)
    return [{score,id:p.id,site,grade,price,people,source:g.id,proof}]
  })
  const best=candidates.sort((a,b)=>b.score-a.score)[0]
  if(!best)return
  const {id,site,grade,price,people,source,proof}=best
  s.bid={id,site,grade,price,people,source,proof,start:s.t,due:s.t+1,result:''}
  const msg='С восточного входа предлагают зимнее место. '+places[site].n+' '+levels[grade]+
    ' к '+shortDate(s.bid.due)+' или свой уговор.'+(people.length>1?' Отряд решает вместе.':'')
  remember(s,person(s,id),msg)
  book(s,'people','story',s.names[id]+' · два места на зиму',msg,'rival')
}

export const inBid=(s:State,id:number)=>!!s.bid&&!s.bid.result&&s.bid.people.includes(id)
export const termMet=(s:State,b:Bid)=>lit(s,b.site)>=b.grade||!!byOwner(s,b.id)
export const matchPrice=(s:State,b:Bid)=>Math.max(8,b.price-3*s.master.word-(s.stamps['keep'+b.id]!=null?6:0))
export const referral=12
export function bidIssue(s:State,letter=false){
  const b=s.bid
  if(!b||s.end||b.result||s.t>b.due)return 'Дело решено.'
  const p=person(s,b.id),g=party(s,b.id)
  if(!['hired','camp'].includes(p.status))return 'Человека уже нет в стане.'
  if(g&&!idle(g))return 'Нужна встреча после возвращения.'
  if(p.injured)return 'Дождитесь выписки.'
  if(!letter){
    if(meetLeft(s)<1)return 'Нужна одна встреча.'
    const gap=matchPrice(s,b)-freeCash(s)
    if(gap>0)return 'Не хватает '+gap+' мон.'
  }
  return ''
}
function conclude(s:State,b:Bid,result:Bid['result'],title:string,text:string){
  b.result=result
  b.decided=s.t
  b.text=text
  remember(s,person(s,b.id),text)
  book(s,'people',result==='left'?'down':result==='void'?'note':'story',s.names[b.id]+' · '+title,text,'rival')
}
function renew(s:State,b:Bid,signed:boolean){
  for(const id of b.people){
    const p=person(s,id)
    if(!['hired','camp'].includes(p.status))continue
    p.grace=Math.max(p.grace,b.due+1)
    p.wait=0
    mood(p,signed?12:8)
  }
  rep(s,'free',signed?3:6)
  merit(s,signed?2:4,'recruit')
}
export function negotiate(s:State,letter:boolean){
  const b=s.bid
  const reason=bidIssue(s,letter)
  requireThat(b&&!reason,reason)
  const p=person(s,b.id)
  if(letter){
    const together=b.people.length>1
    leave(s,p,together?'Старшая увела своих по вашему письму на восток.':'С рекомендательным письмом я отправляюсь на восток.')
    cash(s,referral,'contract','За подготовку · '+s.names[b.id])
    rep(s,'free',together?11:10)
    merit(s,2,'recruit')
    conclude(s,b,'recommend','по вашему письму',
      (together?'Отряд ушёл целиком. ':'Место в связке свободно. ')+'Соседи заплатили за подготовку '+referral+' мон. Доверие искателей в итоге +8. Можно пригласить ещё одного специалиста.')
  }else{
    meeting(s)
    const amount=matchPrice(s,b)
    spend(s,amount,'contract','Зимние подъёмные · '+s.names[b.id])
    for(const [i,id] of b.people.entries())pocket(s,person(s,id),Math.floor(amount/b.people.length)+Number(i<amount%b.people.length),'winter')
    renew(s,b,true)
    conclude(s,b,'terms','решено за столом','Гонец вернулся за гору с пустым договором. За зиму вперёд выплачено '+amount+' мон. Доверие искателей +3.')
  }
}
export function weighBid(s:State){
  const b=s.bid
  if(!b||b.result)return
  const p=person(s,b.id),g=party(s,p.id)
  if(!['hired','camp'].includes(p.status)){
    conclude(s,b,'void','разговор окончен','Письмо вернули гонцу. Встреча сорвалась.')
    return
  }
  if(s.t<b.due)return
  if(termMet(s,b)){
    renew(s,b,false)
    conclude(s,b,'stay','остаётся в Устье',byOwner(s,b.id)?
      'Теперь здесь свой дом. Гонцу отдали письмо с отказом. Доверие искателей +6.':places[b.site].n+' '+levels[b.grade]+
      ' уже есть в стане. За тем же идти на восток незачем. Доверие искателей +6.')
  }else if(p.injured||g&&!idle(g)){
    if(s.t<8){
      b.due=s.t+1
      book(s,'people','note',s.names[p.id]+' · сделка отложена','Восточный писарь будет ждать до '+shortDate(b.due)+'.','rival')
    }else conclude(s,b,'void','лодка ушла','До ледостава переговоры так и не состоялись.')
  }else{
    leave(s,p,'Восточный двор дал на зиму лучшие условия.')
    conclude(s,b,'left','на восточный склон',(b.people.length>1?'Вся связка уехала. ':'Место в отряде свободно. ')+places[b.site].n+' '+levels[b.grade]+' здесь не дождались.')
  }
}
