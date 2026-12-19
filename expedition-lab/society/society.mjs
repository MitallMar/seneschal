import {DAY,MONTH,places,draw,docked} from './common.mjs'
import {ground,daily} from './ground.mjs'
import {arrive,land,atSite,wake} from './trips.mjs'
import {here,fieldPeople} from './scale.mjs'
import {encounters} from './contact.mjs'
import {populate,council} from './people.mjs'
import {marchDose} from './navigation.mjs'

export function society(seed=1847,options={}){
  const c={n:10,growth:5,renew:null,after:5,exchange:true,mutual:true,nests:true,
    careers:true,rotate:true,ward:20,settle:true,jobs:true,targets:3,fixed:false,fatal:false,...options}
  if(!Number.isInteger(seed)||!Number.isInteger(c.n)||c.n<1||c.n>100||
    ![0,10,20,30].includes(c.ward)||!Number.isInteger(c.targets)||c.targets<1||c.targets>3||
    [c.growth,c.after].some(x=>!Number.isInteger(x)||x<0||x>100))throw Error('Bad scenario')
  const w={version:'world.society.2',t:0,seed,c,people:[],groups:[],pool:[],active:[],times:{},
    sites:places.map((_,i)=>ground(seed,i)),events:[],seq:0,totals:{},pairs:places.map(()=>({})),
    board:[],surveyAfter:0,delivered:places.map(()=>0),supplies:{issued:0,spent:0,spoiled:0,returned:0}}
  populate(w,c.n)
  return w
}
function elapse(w,h){
  for(const id of w.active){
    const a=w.groups[id]
    if(docked(a)){a.dose=Math.max(0,Math.round(a.dose*100-h*500)/100);continue}
    const r=places[a.i]
    a.dose=marchDose(a.dose,r.tier,h,a.phase==='back'?'back':a.phase==='march'?'out':'work',a.skills.ward)
    if(a.phase!=='camp')a.fatigue+=h
  }
  w.t+=h
}
function boundary(w,near){
  if(w.t%DAY===0)daily(w)
  const sites=new Map(),pads=new Map(),arrivals=[]
  for(const id of w.active){
    const a=w.groups[id]
    if(here(a)){
      if(!pads.has(a.i))pads.set(a.i,new Set())
      pads.get(a.i).add(a.pad)
    }
    if(a.at!==w.t)continue
    if(a.phase==='back')land(w,a)
    else if(a.phase==='march')arrivals.push(a)
  }
  if(w.t%MONTH===0)council(w)
  for(const a of arrivals){
    if(!pads.has(a.i))pads.set(a.i,new Set())
    arrive(w,a,pads.get(a.i))
  }
  for(const id of w.active){
    const a=w.groups[id]
    if(docked(a)&&a.at<=w.t)wake(w,a)
    if(!here(a))continue
    if(!sites.has(a.i))sites.set(a.i,[])
    sites.get(a.i).push(a)
  }
  for(let i=0;i<places.length;i++)if(!sites.has(i)&&Object.keys(w.pairs[i]).length)w.pairs[i]={}
  for(const [i,list] of sites){
    const local=near==='all'||i===near
    if(local)for(const a of list)fieldPeople(w,a)
    encounters(w,w.sites[i],list)
    const order=list.filter(a=>a.at===w.t)
    order.sort((a,b)=>draw(w.seed,i,w.t,a.id,86)-draw(w.seed,i,w.t,b.id,86)||a.id-b.id)
    for(const a of order)atSite(w,a,list,local)
  }
}
// Distant calculation skips idle intervals. Near mode reconstructs the actors at occupied sites.
// A caller can stop between events without generating an extra visit or contact.
export function run(w,h,near=-1,until=null){
  if(!Number.isSafeInteger(h)||h<0)throw Error('Whole hours required')
  const end=w.t+h
  while(w.t<end){
    let next=w.t+DAY-w.t%DAY
    for(const id of w.active)next=Math.min(next,w.groups[id].at)
    if(next<=w.t)throw Error('Stale timer at '+w.t)
    if(end<next){elapse(w,end-w.t);break}
    const seq=w.seq
    elapse(w,next-w.t)
    boundary(w,near)
    if(until&&until(w,seq))break
  }
  return w
}
