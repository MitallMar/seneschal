import type { Person, State, Transfer, Use } from './types'
import { requireThat, sum } from './core'

export const labels:Record<Use,string>={
  home:'Свой дом',loot:'С выхода',sign:'Подъёмные при найме',winter:'Зимние подъёмные',keep:'Поддержка двора',
  upgrade:'Новые доспехи',repair:'Ремонт',pool:'Складчина',bed:'Постой',bath:'Бани',stake:'Вклад в дело'
}
export function pocket(s:State,p:Person,amount:number,use:Use,ref?:number){
  if(!amount)return
  requireThat(Number.isSafeInteger(amount)&&p.money+amount>=0,'Неверный личный расчёт.')
  p.money+=amount
  s.transfers.push({id:p.id,turn:s.t,use,amount,ref})
}
export function purse(s:State,p:Person){
  const list=s.transfers.filter(x=>x.id===p.id)
  const earn=sum(list.filter(x=>x.amount>0).map(x=>x.amount)),cost=-sum(list.filter(x=>x.amount<0).map(x=>x.amount))
  const initial=p.money+cost-earn
  return {p,list,initial,earn,cost}
}
export const inTown=(p:Person)=>['hired','camp','retired'].includes(p.status)
export function funds(s:State){
  const rows=s.folks.map(p=>purse(s,p)).filter(x=>x.list.length||inTown(x.p)||x.p.available<0)
    .sort((a,b)=>Number(inTown(b.p))-Number(inTown(a.p))||b.earn-a.earn||a.p.id-b.p.id)
  const by=(f:(x:Transfer)=>boolean)=>sum(s.transfers.filter(f).map(x=>x.amount))
  const spending=(...uses:Use[])=>Math.abs(by(x=>uses.includes(x.use)))
  const purses=sum(rows.map(x=>x.p.money))
  const first=sum(rows.map(x=>x.initial)),earned=by(x=>x.amount>0),spent=Math.abs(by(x=>x.amount<0))
  const away=sum(rows.filter(x=>!inTown(x.p)).map(x=>x.p.money))
  const share=sum(s.tales.map(x=>x.kept)),premium=sum(s.tales.map(x=>x.bounty)),held=sum(s.teams.map(x=>x.pay))
  return {rows,first,earned,spent,purses,away,here:purses-away,share,premium,held,issued:by(x=>x.use==='loot'),
    goods:spending('repair','upgrade'),pooled:spending('pool'),board:spending('bed','bath'),invest:spending('stake','home'),housing:spending('home')}
}
