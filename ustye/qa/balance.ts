import type { Mode, Origin } from '../sim/types'
import { simulate, styles } from './play'
import { sum } from '../sim/core'
const count=Number(process.argv[2]||20)
const modes=(process.argv[3]||'charter').split(',') as Mode[]
const origins:Origin[]=['ink','word','craft']
const results=[]
for(const mode of modes)for(const style of styles){
  const data=Array.from({length:count},(_,i)=>simulate(i?'Выход-'+i:'Холодная',style,mode,origins[i%3]))
  const pct=(fn:(r:typeof data[number])=>boolean)=>Math.round(data.filter(fn).length/count*100)
  const mean=(fn:(r:typeof data[number])=>number)=>Math.round(sum(data.map(fn))/count*10)/10
  const scores=data.map(a=>a.score).sort((a,b)=>a-b)
  results.push({mode,style,win:pct(r=>r.won),min:scores[0],p50:scores[count>>1],max:scores[count-1],cash:mean(r=>r.s.cash),
    visit:pct(r=>r.tries>0),door:pct(r=>r.reached>0),twice:pct(r=>r.reached>=2),
    injured:pct(r=>r.s.wounded>0),died:pct(r=>r.s.deaths>0),exit:mean(r=>r.s.exits),
    debt:pct(r=>r.s.debt>0),level:mean(r=>r.s.master.level),actions:mean(r=>r.moves)})
}
console.table(results)
