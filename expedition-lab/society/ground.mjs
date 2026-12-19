import {DAY,places,draw,event,count} from './common.mjs'
export const stages=['Целина','Тропа','Дозор','Склад','Форпост']
export function ground(seed,i){
  const limit=places[i].prior,initial=Math.ceil(limit*(.35+.65*draw(seed,i,9)))
  return {i,limit,initial,stock:initial,grown:0,taken:0,carry:0,
    nest:draw(seed,i,10)<.33?2:0,species:'world.scavenger',quiet:-48,trace:null,
    blocked:0,wear:0,visitors:{},last:-1000,stage:0,store:0,traffic:0,patrol:0,peak:0,ruins:0}
}
function revise(w,s){
  if(!w.c.settle)return
  const old=s.stage
  const teams=Object.keys(s.visitors).length
  const built=(limit,k)=>s.wear>=(old>=k?limit*.65:limit)
  s.stage=built(55,4)&&teams>=3&&s.i>=2?4:
    built(28,3)&&teams>=2?3:built(15,2)?2:built(5,1)?1:0
  if(s.stage===old)return
  s.peak=Math.max(s.peak,s.stage)
  if(s.stage<old){
    s.ruins++
    if(old>=3&&s.stage<3){
      w.supplies.spoiled+=s.store;s.store=0
    }
  }
  event(w,old<s.stage?'build':'decay',[],stages[old]+' → '+stages[s.stage]+' · след проходов '+s.wear,s.i)
}
export function footprint(w,a,s){
  s.wear=Math.min(90,s.wear+3)
  s.last=w.t;s.traffic++
  s.visitors[a.id]=w.t
  s.trace={t:w.t,id:a.id,kind:'следы'}
  revise(w,s)
}
export function deposit(w,a,s){
  // A sealed dressing is part of the issued kit. It cannot be copied to the store.
  if(!a.medical||s.stage<3||s.store>=6||a.injured!=null)return
  if(draw(w.seed,a.id,w.t,22)<.45){
    a.medical--;s.store++
    event(w,'deposit',[a],'Оставили перевязочный пакет на складе',s.i)
  }
}
export function daily(w){
  const growth=w.c.renew!=null&&w.t>=w.c.renew?w.c.after:w.c.growth
  for(const s of w.sites){
    const i=s.i
    const amount=s.carry+growth*s.limit
    const add=Math.min(s.limit-s.stock,Math.floor(amount/100))
    s.carry=amount%100;s.stock+=add;s.grown+=add
    if(add)count(w,'growth',add)
    s.wear=Math.max(0,s.wear-1)
    for(const id in s.visitors)if(w.t-s.visitors[id]>45*DAY)delete s.visitors[id]
    revise(w,s)
    if(s.stage>=2)s.patrol++
    const roll=draw(w.seed,i,w.t,7),before=s.nest
    if(w.c.nests){
      if(!s.nest&&w.t-s.quiet>=48&&roll<(s.stage>=2?.035:s.trace?.t>=w.t-48?.28:.12))s.nest=1
      else if(s.nest&&roll<(s.stage>=2?.08:.3))s.nest=Math.min(4,s.nest+1)
      else if(s.nest&&roll>(s.stage>=2?.60:.88))s.nest--
      if(before!==s.nest)count(w,'nestChange')
    }
    if(i>1&&draw(w.seed,i,w.t,89)<.035){
      s.blocked=w.t+36
      count(w,'rockfall')
    }
  }
}
