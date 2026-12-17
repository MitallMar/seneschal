// Compare the same named autumn across mutually exclusive development plans.
import type { Mode, Origin, Plot, Tactic } from '../sim/types'
import { type Style, simulate } from './play'
import { sum } from '../sim/core'
import { openAny, plotIds } from '../sim/plots'
import { residents } from '../sim/settlers'
const count=Number(process.argv[2]||20)
const mode=(process.argv[3]||'charter') as Mode
const tests=(process.argv[4]||'town,league,risky').split(',') as Style[]
const init:Origin[]=['ink','word','craft']
const results=[]
for(const style of tests){
  const tactic:Tactic=style==='league'?'mentor':style==='town'?'pack':'relay'
  for(const plot of [undefined,...plotIds] as (Plot|undefined)[]){
    const data=Array.from({length:count},(_,i)=>simulate(i?'Выход-'+i:'Холодная',style,mode,init[i%3],false,{plot,tactic}))
    type Result=typeof data[number]
    const mean=(fn:(r:Result)=>number)=>Math.round(sum(data.map(fn))/count*10)/10
    const pct=(fn:(r:Result)=>boolean)=>Math.round(data.filter(fn).length/count*100)
    results.push({style,plot:plot||'none',win:pct(r=>r.won),built:pct(r=>openAny(r.s)),fee:mean(r=>r.s.deed?.cost||0),
      xp:mean(r=>r.s.deed?.xp||0),score:mean(r=>r.score),cash:mean(r=>r.s.cash),debt:pct(r=>r.s.debt>0),
      loan:pct(r=>r.s.trades.some(x=>x.account==='credit'&&x.amount>0)),neighbors:mean(r=>residents(r.s).length),
      injured:pct(r=>r.s.wounded>0),lost:pct(r=>r.s.deaths>0),exit:mean(r=>r.s.exits),door:pct(r=>r.tries>0)})
  }
}
console.table(results)
