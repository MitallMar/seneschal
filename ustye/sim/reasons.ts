import type { State, Journey, Trial, Influence, Kind, Line, Three } from './types'
import { add3, diff3 } from './core'
import { trial } from './forecast'
import { methods } from './crews'
import { traceLabel } from './traces'
import { weather } from './maze'

const penalty:Record<Kind,number>={safe:0,touch:1,loss:3,wound:6,lost:9,empty:2}
function compare(actual:Trial,alt:Trial,why:string,add:Three):Influence|undefined{
  const benefit=(penalty[alt.kind]-penalty[actual.kind])*300+actual.harvest-alt.harvest
  if(!benefit)return
  return {factor:why,add,kind:alt.kind,amount:alt.harvest,benefit}
}
export const totalWith=(n:Three,changes:Line[])=>changes.reduce((v,k)=>add3(v,k.add),n)
// A local comparison inside the encounter. Do not draw another card or alter the saved
// weather. Removing the direct bonus of an item also removes its situational mitigation.
export function explain(s:State,j:Journey,result:Trial){
  const out:Influence[]=[]
  for(const entry of j.bonus){
    if(/ · (ведёт|защищает|поднимает)$/.test(entry.why))continue
    const copy={...j,forecast:diff3(j.forecast,entry.add)}
    if(entry.item)copy.supply=j.supply.filter(a=>a!==entry.item)
    if(entry.aid)copy.aid=0
    const alt=trial(s,copy,result.danger,result.climate)
    const boost=entry.item?result.boosts.filter(b=>b.item===entry.item):[]
    const reason=compare(result,alt,entry.why,totalWith(entry.add,boost))
    if(reason)out.push(reason)
  }
  // Removing the other crew also restores the novice pack technique. Do not
  // combine this test with changing the reserves or the price of surface goods.
  const offer=j.quote
  const priceEffect=(when:boolean,claim:number,why:string,caution=j.caution)=>{
    if(!when)return
    const alt=trial(s,{...j,claim,caution},result.danger,result.climate)
    const change=compare(result,alt,why,[0,0,0])
    if(change)out.push(change)
  }
  priceEffect(offer.others>0,offer.alone,'Спор за жилу',0)
  priceEffect(offer.full!==j.claim,offer.full,'Истощённый участок')
  priceEffect(offer.unsold!==j.claim,offer.unsold,'Купцы насытились')
  if(result.wagons)out.push({factor:'Подводы по сигналу дозора',add:[0,0,0],kind:result.kind,amount:result.harvest-result.wagons,benefit:result.wagons})
  for(const fitted of result.boosts.filter(b=>b.owner!==undefined)){
    const without={...j,emblems:j.emblems.filter(e=>e.owner!==fitted.owner)}
    const alt=trial(s,without,result.danger,result.climate)
    const change=compare(result,alt,fitted.why,fitted.add)
    if(change)out.push(change)
  }
  if(j.art){
    const alt=trial(s,{...j,art:undefined},result.danger,result.climate)
    const boost=result.boosts.find(b=>b.tactic)
    const change=compare(result,alt,methods[j.art.type].name,boost?.add||[0,0,0])
    if(change)out.push(change)
  }
  for(const a of j.trails){
    const copy={...j,trails:j.trails.filter(t=>t!==a)}
    const alt=trial(s,copy,result.danger,result.climate)
    const boost=result.boosts.find(b=>b.trace===a.route)
    const change=compare(result,alt,boost?.why||traceLabel[a.code],boost?.add||[0,0,0])
    if(change)out.push(change)
  }
  if(j.savedWeather!==result.climate){
    const alt=trial(s,j,result.danger,j.savedWeather)
    const diff=diff3(weather[j.savedWeather].mod,weather[result.climate].mod)
    const change=compare(result,alt,'Смена хода',diff)
    if(change)out.push(change)
  }
  return out.sort((a,b)=>Math.abs(b.benefit)-Math.abs(a.benefit))
}
