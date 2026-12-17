import type { Run, State, Team } from './types'
import { activeFolk, idle, mark, signed } from './core'
import { play } from './game'
import { defaults, newRun, schoolSeed } from './new'
import { ledger } from './travel'
import { lureLimit } from './people'
import { upkeep } from './town'

export function schoolRun():Run{
  return {...newRun({...defaults,seed:schoolSeed}),school:{marks:[],folded:false,off:false}}
}

// Only decisions made before the test survive a replay. Recreate everything
// (including the weather, private purses and the free crews) from those turns.
export function retryTest(r:Run):Run{
  if(!r.school||r.turns.length!==3||r.draft.length)throw Error('Повтор доступен сразу после третьей барки, до приказов октября.')
  const end=play(r,false),rpt=end.reports[2]
  const previous=[rpt.posted,rpt.cash,rpt.debt,Math.max(0,...activeFolk(end,end.teams[0]).map(p=>p.fatigue))]
  return {...r,turns:r.turns.slice(0,2),draft:[],draftSlices:[],
    school:{marks:['exam'],folded:false,off:false,previous}}
}

export function targetFor(s:State){
  return Math.max(350,(mark(s,2)-(s.reports[1]?.levy||0))*25)
}
export function schoolResult(start:State,after:State){
  const r=after.reports[2]
  const g=after.teams[0]
  const people=activeFolk(after,g)
  const max=Math.max(0,...people.map(p=>p.fatigue))
  const ready=signed(after).includes(g)&&idle(g)&&people.length>=2&&max<=4&&people.every(p=>p.pull<lureLimit(after))
  const guard=upkeep(after)
  const cash=r.cash>=guard&&!r.debt
  const goal=targetFor(start)
  return {r,people,max,ready,guard,cash,goal,cargo:r.posted>=goal,passed:cash&&ready&&r.posted>=goal&&!after.end}
}

// Re-price all crews together, including neighbours who gain or lose a share.
// No actual encounter, hidden seed draw or future turn enters the estimate.
export function alternative(s:State,choice:Team){
  const copy={...s,teams:s.teams.map(g=>g.id===choice.id?choice:g)}
  return ledger(copy)
}
