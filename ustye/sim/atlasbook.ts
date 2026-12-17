import type { Journey, Kind, Run, State, Three } from './types'
import { applyPlan, finish } from './game'
import { add3, sum } from './core'
import { atlas, fresh, junction, news, weather } from './maze'
import { traceAt } from './traces'
import { completed, deck, harmful, seasonSigns, trial } from './forecast'
import { newSeason } from './new'

// Each column is the real chart seen before departure, after that decade's
// orders. An area discovered on the return trip appears on the next chart.
function sheet(s:State){
  return {
    t:s.t,tide:s.weather,
    rows:s.routes.map(p=>{
      if(!p.reveal)return
      const trace=traceAt(s,p.id)
      return {id:p.id,weather:p.weather,since:p.since,shifted:p.shifted,permanent:p.permanent,
        reports:p.reports,richness:p.richness,anchor:p.anchor>=s.t,sign:p.sign,witness:p.witness,
        status:news(s,p),fresh:fresh(s,p),seen:p.seen,trace,
        approaches:junction(s,p.id,2).map(x=>({id:x.id,label:x.label,state:x.state,closed:x.closed})),
        leaving:s.teams.filter(g=>g.active?.route===p.id).map(g=>g.id)}
    })
  }
}
export type Chart=ReturnType<typeof sheet>
export function charts(run:Run,s:State){
  let at=newSeason(run.start)
  const list:Chart[]=[]
  for(const cmds of run.turns){
    const from=applyPlan(at,cmds)
    list.push(sheet(from))
    at=finish(from)
  }
  if(!s.end)list.push(sheet(s))
  return list
}
export function chartDifferences(a:Chart,b:Chart){
  const summary=b.rows.flatMap((q,id)=>{
    if(!q)return []
    const p=a.rows[id]
    const before=p?.approaches.filter(x=>!x.closed).map(x=>x.id)||[]
    const after=q.approaches.filter(x=>!x.closed).map(x=>x.id)
    const gates=p?q.approaches.filter(x=>before.includes(x.id)!==after.includes(x.id)):[]
    const changes=p?q.shifted-p.shifted:0
    const stock=p?(q.richness-p.richness)*20:0
    const trace=p?.trace?.turn!==q.trace?.turn
    const ink=q.permanent&&!p?.permanent
    const fresh=p?Number(q.fresh)-Number(p.fresh):0
    return [{p,q,gates,changes,stock,ink,fresh,trace}]
  })
  return {summary,shifted:summary.filter(x=>x.changes),newPaths:summary.filter(x=>!x.p),
    closed:summary.flatMap(x=>x.gates.filter(y=>y.closed)),open:summary.flatMap(x=>x.gates.filter(y=>!y.closed))}
}
// Conditional ten-card distributions: hold departure, prices, crew and local
// observations fixed. Do not mix illustrative climates back into the forecast.
export function byClimate(s:State,j:Journey){
  const allowed=seasonSigns(s,j)
  const variants=atlas[j.route].weather.map(k=>{
    const pile=deck(s,j,k)
    const cases=pile.map(card=>trial(s,j,card,k))
    const n=(kind:Kind)=>cases.filter(c=>c.kind===kind).length
    const weak:Three=[0,0,0]
    for(const z of cases)if(z.gap<0)weak[z.weak]++
    return {k,allowed:allowed.includes(k),current:k===s.routes[j.route].weather,
      need:add3(j.need,weather[k].mod),clear:cases.filter(completed).length*100/cases.length,
      injury:cases.filter(harmful).length*100/cases.length,missing:n('lost')*100/cases.length,
      partial:n('touch'),safe:n('safe'),max:Math.max(...cases.map(x=>x.harvest)),
      mean:sum(cases.map(x=>x.harvest))/cases.length,weak,
      severe:cases.filter(harmful).sort((a,b)=>a.gap-b.gap)[0]?.danger.name}
  }).sort((a,b)=>Number(b.allowed)-Number(a.allowed)||a.clear-b.clear||b.injury-a.injury)
  const valid=variants.filter(x=>x.allowed)
  const clear=Math.round(sum(valid.map(x=>x.clear))/valid.length)
  const injury=Math.round(sum(valid.map(x=>x.injury))/valid.length)
  const missing=Math.round(sum(valid.map(x=>x.missing))/valid.length)
  return {variants,valid,clear,injury,missing}
}
