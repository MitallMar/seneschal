import type { Coin, Entry, Origin, Person, ProgressSource, Reputation, Site, State, Team, Three } from './types'
import { folk, months, origins, starts, turns } from './data'

export const minmax = (x:number,lo:number,hi:number)=>Math.max(lo,Math.min(x,hi))
export const sum = (xs:number[])=>xs.reduce((a,b)=>a+b,0)
export const plus = (x:number)=>x>0?'+'+x:String(x).replace('-','−')
export const numberWord = (n:number, one:string, few:string, many:string)=>
  n+' '+(n%100>=11&&n%100<=14?many:n%10===1?one:n%10>1&&n%10<5?few:many)
export const periods = (n:number)=>numberWord(n,'декада','декады','декад')
export const add3 = (a:Three,b:Three):Three=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]]
export const diff3 = (a:Three,b:Three):Three=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]]
export const d10 = (t:number)=>t>=turns?'После ледостава':(1+t%3*10)+'–'+(10+t%3*10)+' '+['сентября','октября','ноября'][Math.floor(t/3)]
export const month = (t:number)=>months[Math.floor(Math.min(8,t)/3)]
export const shortDate = (t:number)=>t>=turns?'Зима':(10+t%3*10)+' '+['сен','окт','ноя'][Math.floor(t/3)]
export const pressure = (s:State)=>starts[s.start.mode]
export const mark = (s:State,t=s.t)=>pressure(s).marks[Math.min(2,Math.floor(t/3))]
export const left = (s:State)=>turns-s.t
export const person = (s:State,id:number)=>s.folks.find(a=>a.id===id)!
export const team = (s:State,id:number)=>s.teams.find(a=>a.id===id)!
export const party = (s:State,id:number)=>s.teams.find(a=>!a.gone&&a.members.includes(id))
export const idle = (g:Team)=>!g.active&&!g.missing&&!g.gone
export const crews = (s:State)=>s.teams.filter(g=>!g.gone)
export const onBooks = (s:State)=>s.folks.filter(a=>a.status==='hired'||a.status==='camp')
export const workers = (s:State,g:Team)=>g.members.map(id=>person(s,id))
export const activeFolk = (s:State,g:Team)=>workers(s,g).filter(a=>!a.injured&&a.status==='hired')
export const bench = (s:State)=>s.folks.filter(a=>a.status==='camp')
export const gear = (s:State,g:Team)=>s.kit.filter(a=>a.owner===g.id&&a.left>0)
export const lit = (s:State,id:Site)=>s.street[id].level
export const opened = (s:State)=>Object.values(s.street).filter(a=>a.level>0)
export const spec = (s:State,id:Site,side=1)=>s.street[id].path===(side===1?'one':'two')
export const peak = (s:State,id:Site,side=1)=>s.street[id].path2===(side===1?'one':'two')
export const has = (s:State,id:string)=>s.replies.find(r=>r.id===id)?.option
export const effect = (s:State,id:string)=>s.effects.find(e=>e.id===id&&s.t<=e.until)?.amount||0
export const timed = (s:State,id:string,length=1,amount=1)=>{
  s.effects=s.effects.filter(e=>e.id!==id)
  s.effects.push({id,amount,until:s.t+length-1})
}
export const did = (s:State,id:string)=>s.stamps[id]===s.t
export const stamp = (s:State,id:string)=>{s.stamps[id]=s.t}
export const remember = (s:State,p:Person,text:string)=>{
  p.memory.unshift({turn:s.t,text})
  if(p.memory.length>12)p.memory.length=12
}
export const pairKey = (a:number,b:number)=>Math.min(a,b)+'-'+Math.max(a,b)
export const bond = (s:State,a:number,b:number)=>s.pairs[pairKey(a,b)]||0
export function practice(s:State,ids:number[],n=1){
  for(const a of ids)for(const b of ids)if(a<b)s.pairs[pairKey(a,b)]=Math.max(0,bond(s,a,b)+n)
}
export function harmony(s:State,ids:number[]):number{
  let score=0,count=0
  for(const a of ids)for(const b of ids)if(a<b){score+=Math.min(4,bond(s,a,b)); count++}
  return count?Math.round(score*100/(4*count)):0
}
export const signed = (s:State)=>crews(s).filter(a=>a.type!=='free'&&a.members.length>=2)
export function requireThat(test:unknown,msg:string):asserts test{
  if(!test)throw new Error(msg)
}
// Seeded streams are named independently. Refreshing the page, viewing forecasts, or
// consuming an unrelated random number cannot change the site or the weather on a given day.
export function random(key:string){
  let x=0x811c9dc5
  for(let n=0;n<key.length;n++)x=Math.imul(x^key.charCodeAt(n),0x01000193)
  x=Math.imul(x^(x>>>16),0x7feb352d)
  x=Math.imul(x^(x>>>15),0x846ca68b)
  return ((x^(x>>>16))>>>0)/4294967296
}
export const dice = (s:State,key:string,sides:number,t=s.t)=>Math.floor(random(s.start.seed+'|'+t+'|'+key)*sides)
export const sample = <T>(s:State,key:string,values:T[],t=s.t)=>values[dice(s,key,values.length,t)]

export function book(s:State,group:Entry['group'],tone:Entry['tone'],title:string,text:string,action?:string){
  s.records.push({turn:s.t,group,tone,title,text,action})
}
export function rep(s:State,key:keyof Reputation,amount:number){
  s.trust[key]=minmax(s.trust[key]+amount,0,100)
}
export function mood(p:Person,amount:number){p.mood=minmax(p.mood+amount,0,100)}
export const names = (ids:number[])=>ids.map(id=>folk(id).n).join(', ')
export const deposit = (s:State)=>s.end?0:s.policy==='now'?(spec(s,'market',2)?6:12):s.policy==='audit'?3:0
export const freeCash = (s:State)=>Math.max(0,s.cash-deposit(s))
export function cash(s:State,amount:number,account:Coin['account'],label:string,gross=0){
  requireThat(Number.isSafeInteger(amount)&&Number.isSafeInteger(gross),'Счёт в целых монетах')
  if(!amount&&!gross)return
  s.cash+=amount
  s.trades.push({turn:s.t,amount,account,label,gross})
}
export function spend(s:State,cost:number,account:Coin['account'],label:string){
  requireThat(cost>=0,'Проверьте цену')
  requireThat(cost<=freeCash(s),'Не хватает '+(cost-freeCash(s))+' мон. Свободно '+freeCash(s)+
    (deposit(s)?'. Часть кассы занимает расчёт у весов.':'.'))
  cash(s,-cost,account,label)
}
export const meetings = (s:State)=>2+(s.master.talent==='coach'?1:0)+effect(s,'secretary')
export const meetLeft = (s:State)=>meetings(s)-s.master.sessions
export function meeting(s:State){
  requireThat(meetLeft(s)>0,'Все личные встречи на декаду заняты. Отмените распоряжение или дождитесь новой декады.')
  s.master.sessions++
}
export const xpNeed = (level:number)=>8+level*5
export function merit(s:State,amount:number,from:ProgressSource){
  if(amount<=0)return
  const x=s.master
  const line=x.history.find(a=>a.turn===s.t&&a.from===from)
  if(line)line.value+=amount
  else x.history.push({turn:s.t,from,value:amount})
  x.xp+=amount
  while(x.level<12&&x.xp>=xpNeed(x.level)){
    x.xp-=xpNeed(x.level)
    x.level++
    x.points++
    book(s,'office','up','Старшина · уровень '+x.level,
      'Выберите, какое умение усилить.'+(x.level===3?' Теперь можно освоить и особый приём.':x.level===4?' Теперь раз в месяц вы можете лично взяться за работу.':''),'master')
  }
}
export function study(s:State,key:Origin){
  const m=s.master
  requireThat(Object.hasOwn(origins,key)&&m[key]<4,'Эта школа пройдена')
  requireThat(m.points>0,'Новая ступень даётся с уровнем старшины.')
  const r=m[key]++
  m.points--
  book(s,'office','up',origins[key].name+' +1',origins[key].ranks[r],'master')
}
export const remainingDays = (s:State)=>10*(turns-s.t)
export const posted = (s:State,t=s.t)=>sum(s.trades.filter(x=>x.turn===t).map(x=>x.gross))
export const gain = (s:State,t=s.t)=>sum(s.trades.filter(x=>x.turn===t).map(x=>x.amount))
export const teamLink = (g:Team)=>'team.'+g.id
export const pathLink = (id:number)=>'maze.'+id
