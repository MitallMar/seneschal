import { openStory } from '../sim/scenarios'

// Fixed, legal continuations. A change to a bot's preference between two good orders
// should not change our victory, rescue, goal or what-if regression cases.
const endings=[
  [
    'study.ink path.inn.two path.bath.one plot.street reply.levy.beds order.0.4.work order.2.1.press',
    'build.lab build.loom study.word path.lab.one order.0.2.press order.2.0.work reply.tihon.equal',
    'path.forge.two refine.lab order.0.4.work survey.4 order.2.2.light',
    'study.word weight.normal loan.15 deed agree.teams repay.99 order.0.0.work order.2.0.press',
    'path.office.one path.yard.two path.bath.one reply.last.iron weight.now order.0.3.press order.2.3.seek',
    'study.craft path.loom.one refine.loom order.0.4.press order.2.3.work'
  ],
  [
    'study.ink agree.white build.loom buy.seal.2 buy.cloak.2 order.0.7.light survey.7 order.2.1.press',
    'path.office.one path.loom.one path.yard.two reply.last.iron signal.0.0 order.2.3.press',
    'study.ink buy.seal.0 buy.iron.2 order.0.4.press order.2.3.press'
  ],
  [
    'path.office.one path.loom.one path.yard.two reply.last.iron rescue.0.2 order.2.3.press',
    'study.ink order.0.4.press order.2.0.press'
  ],
  [
    'study.ink build.loom order.2.4.light survey.4'
  ]
]
export function sampleWin(n:number){
  const r=openStory(n)
  r.turns.push(...endings[n].map(line=>line.split(' ')))
  return r
}
