import {DAY,places,things,loads,bag,docked,paths,deep} from './common.mjs'
import {outlook} from './knowledge.mjs'

// Route quotes are external hypotheses. Never inspect a remote site's current condition.
export function crossing(from,to){
  if(from<0)return places[to].out
  if(!paths[from].includes(to))return Infinity
  return 3+Math.ceil(Math.abs(places[to].out-places[from].out)*.8)
}
export function marchDose(dose,tier,h,phase='work',ward=0){
  const gross=deep({dose:0,tier,phase,seconds:h*3600}).dose
  return Math.round(100*dose+gross*(100-ward))/100
}
export function detour(i){return 4+2*places[i].tier}
export function homeHours(i,blocked=false){return places[i].back+(blocked?detour(i):0)}
export function reserve(i,dose,elapsed,extra=0,spare=0,ward=0){
  const level=places[i].tier,back=homeHours(i,true)
  const projected=marchDose(marchDose(dose,level,extra,'work',ward),level,back,'back',ward)
  const h=96-elapsed-extra-back
  return {ok:h>=spare&&projected<=440,h,back,dose:projected}
}
export function mobility(w,a){
  let ward=0,rope=true,guard=1,medic=false,scout=false
  for(const id of a.members){
    const p=w.people[id]
    if(!p.onRope)rope=false
    if(p.skill===2)guard++
    if(p.skill===3)medic=true
    if(p.skill===1)scout=true
    if(p.skill===4)ward=w.c.ward
  }
  return {ward,rope,guard:Math.min(3,guard),medic,scout}
}
export function available(w,a){
  let fit=w.t
  for(const id of a.members)fit=Math.max(fit,w.people[id].fit)
  return fit
}
// Pure decision. The caller passes only the captain, their party, public quotes and clock.
export function options(p,a,t,skills,{fixed=false,threshold=1.6,survey=false,prefer=null}={}){
  const home=docked(a),used=bag(a),from=home?-1:a.i
  const spent=home?0:t-a.left
  const list=[]
  let reason='Нет подходящей дороги'
  for(let i=0;i<places.length;i++){
    if(!p.known[i]||(!home&&a.visits.includes(i)))continue
    const r=places[i]
    if(r.rope&&!skills.rope)continue
    const travel=crossing(from,i)
    if(!Number.isFinite(travel))continue
    const camp=!home&&a.fatigue+travel>=16?6:0
    if(camp&&!reserve(from,a.dose,spent,camp,0,skills.ward).ok){reason='Стоянка лишит пути домой';continue}
    const transit=marchDose(a.dose,home?r.tier:places[from].tier,camp,'work',skills.ward)
    const at=marchDose(transit,r.tier,travel,'out',skills.ward)
    const elapsed=spent+travel+camp
    const safe=reserve(i,at,elapsed,3,6-p.risk,skills.ward)
    if(!safe.ok){reason='Нет резерва для обратного обхода';continue}
    const m=p.book[i]
    const unknown=p.known[i]===1
    const pred=outlook(m,t,r.prior,fixed)
    const danger=m&&pred.age<96?m.nest:1
    if(danger>skills.guard+p.risk-1){reason='Слишком опасно по записям';continue}
    const trail=m?.trace!=null&&t-m.trace<2*DAY
    const g=things[r.kind],room=loads[a.members.length][Math.min(3,Math.floor(elapsed/DAY))]
    const n=unknown?0:Math.min(g.orders,Math.floor((room[0]-used.g)/g.g),Math.floor((room[1]-used.ml)/g.ml))
    if(!unknown&&(!n||!g.price)){reason='Нет места для подходящей партии';continue}
    const test=survey&&!!m&&m.stock===0&&pred.age>=30*DAY
    if(!test&&!unknown&&pred.units<1){reason='Нет признаков целой партии';continue}
    // Unknown branches use a common survey value, never the material, price or actual count.
    const expected=unknown?null:Math.min(n,pred.units)
    const yieldScore=unknown?0:g.price*expected*(a.focus===r.kind?1.32:1)/(travel+r.back+camp+12)
    const info=unknown?(skills.scout?4.7:3.3)+p.risk*.45:!m?1:0
    const purpose=p.aim===0?yieldScore*.26:p.aim===1?(unknown?5:!m?2:0)+r.tier*.35:
      (m?.nest===0?1.1:0)+(trail?1:0)
    const risk=-(6-p.risk)*(danger*.3+r.tier*.22)-(trail?1.1:0)
    const score=yieldScore+info+purpose+risk+(test?4:0)
    const min=home?threshold:.8
    if(score<min&&!test&&prefer!==i){reason='Городская работа надёжнее';continue}
    const label=unknown?'Разведать ответвление':test||pred.probe?'Проверить возобновление':
      !m?'Первый осмотр':m.source!=='self'?'Проверить сообщение':'Привычный промысел'
    list.push({i,travel,camp,elapsed,spare:safe.h,score,expected,unknown,label,
      reason:label+' · '+(unknown?'состав неизвестен':g.name.toLowerCase()+' до '+n+' ед.')+
        (trail?' · чужие следы':'')+' · резерв '+safe.h+' ч'})
  }
  list.sort((l,r)=>Number(r.i===prefer)-Number(l.i===prefer)||r.score-l.score||l.i-r.i)
  return {list,reason}
}
