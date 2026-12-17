import type { Journey, Person, Preview, State } from './types'
import { bond, lit, minmax, peak, person, spec } from './core'
import { roots } from './heritage'
import { landRank } from './plots'

export const riskOfCall=(code:string)=>code==='spore'||code==='answer'
export const fieldDelay=(s:State,id:number)=>Number(roots[id].kind==='orc'&&!lit(s,'clinic'))
export function crowdedPair(s:State,ids:number[]){
  const friends=ids.filter(id=>roots[id].kind==='forest')
  for(const a of ids)if(roots[a].kind==='gnome'){
    const b=friends.find(id=>bond(s,a,id)<2)
    if(b!=null)return [a,b]
  }
  return []
}
export function restAtHome(s:State){
  const baths=lit(s,'bath')
  return {
    fatigue:Number(landRank(s,'street')>=3)+Number(baths>0)+Number(spec(s,'bath')),
    pull:Number(baths>=3)+Number(spec(s,'lab',2))
  }
}

// The same function powers the risk sheet, the actual journey and the permanent report.
// Recovery in town occurs later, after this visit is logged. A missing party cannot use it.
export function strain(s:State,j:Journey,p:Person,tier:number,alarm:boolean){
  const id=p.id,kind=roots[id].kind,press=j.order==='press'
  const wax=j.supply.includes('seal'),tea=j.supply.includes('tea')
  const call=Number(kind==='issar'&&tier===6&&!wax)
  const held=Number(kind==='orc'&&alarm)
  const shift=Number(kind==='gnome'&&tier>=5&&j.order!=='light')
  const exposure=Number(tier>=4)+Number(tier>=6)+(alarm?2:0)+Number(id===2&&alarm)+call-held
  const soft=Number(wax)+(j.members.includes(26)?3:2)*Number(tea)
  const load=1+Number(tier>3)+Number(press)+Number(id===18||id===25)-Number(peak(s,'inn',2)&&tier<5)+shift
  const pull=minmax(p.pull+exposure-soft,0,12)
  const fatigue=minmax(p.fatigue+load,0,8)
  const detail=call?'Иссары · зов VI сильнее на 1':held?'Остарн · тяга от встречи слабее на 1':shift?'Гномы · долгая смена, усталость +1':
    id===2&&alarm?'Марево · тяга +1':''
  return {id,before:p.pull,start:p.fatigue,pull,fatigue,detail}
}
export function homeForecast(s:State,v:Preview,tier:number){
  const j=v.job,after=restAtHome(s)
  const alarm=v.trials.some(x=>riskOfCall(x.danger.code))
  const quiet=v.trials.some(x=>!riskOfCall(x.danger.code))
  return j.members.map(id=>{
    const p=person(s,id)
    const lo=strain(s,j,p,tier,alarm&&!quiet),hi=alarm?strain(s,j,p,tier,true):lo
    const light=Math.max(0,lo.pull-after.pull),heavy=Math.max(0,hi.pull-after.pull)
    const fatigue=Math.max(0,lo.fatigue-after.fatigue)
    return {p,light,heavy,fatigue,detail:hi.detail}
  })
}
