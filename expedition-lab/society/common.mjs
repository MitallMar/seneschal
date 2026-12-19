import {routes,goods,inputs,trial} from '../world.mjs'

export const DAY=24
export const YEAR=365*DAY
export const MONTH=30*DAY
export const things=goods
export const places=routes
export const loads={5:[[2000,10000],[7000,17600],[12000,25200],[17000,32800]],6:inputs.capacity}
export const jobTitles=['Охрана обозов','Проводники','Ремонт снастей']
export const motives=['Свой дом','Артель проводников','Вернуть своих']
export const careers=['Дом и хозяйство','Школа проводников','Служба в городе']
export const talents=['Запасы','Ориентирование','Охрана','Перевязка','Обереги','Оснастка']
export const equipment=['мерная сумка','моток верёвки','щит','аптечка','оберег','кирка']
export const paths=[[1,3],[0,2,4],[1,6],[0,5],[1,5,7],[3,4,8],[2,9],[4,8],[5,7,9],[6,8]]
export const deep=trial
export function draw(seed,a,b=0,c=0,d=0){
  let x=seed^Math.imul(a+1,0x9e3779b1)^Math.imul(b+1,0x85ebca77)^Math.imul(c+1,0xc2b2ae3d)^Math.imul(d,0x27d4eb2d)
  x=Math.imul(x^(x>>>16),0x7feb352d)
  x=Math.imul(x^(x>>>15),0x846ca68b)
  return ((x^(x>>>16))>>>0)/4294967296
}
export function ring(arr,value,limit){
  if(arr.length>=limit)arr.shift()
  arr.push(value)
}
export function count(w,key,n=1){w.totals[key]=(w.totals[key]||0)+n}
export function event(w,key,teams,msg,i=-1,extra={}){
  const e={n:++w.seq,t:w.t,key,teams:teams.map(a=>a.id),i,msg,...extra}
  w.events.push(e)
  if(w.events.length>450)w.events.splice(0,90)
  count(w,key)
  for(const a of teams){
    // No global sequence number, other groups' cargo or invisible events in a notebook.
    ring(a.log,{t:w.t,key,i,msg},42)
  }
  return e
}
export function milestone(w,p,tag,msg,withIds=[]){
  const e={t:w.t,tag,msg,withIds:[...withIds]}
  if(tag==='wound'&&p.wounds>3){
    p.lastWound=e
    return
  }
  if(tag==='rescue'&&p.saves>3){
    p.lastRescue=e
    return
  }
  p.bio.push(e)
}
export function cap(w,a){return w.people[a.leader]}
export function docked(a){return a.phase==='town'||a.phase==='jobs'}
export function bag(a){
  let g=0,ml=0,quote=0
  for(const lot of a.bag){
    const type=things[places[lot.i].kind]
    g+=type.g;ml+=type.ml;quote+=type.price
  }
  return {g,ml,quote}
}
export function gearRoom(a,h){
  const [g,ml]=loads[a.sizeAtStart||a.members.length][Math.min(3,Math.floor(h/DAY))]
  const used=bag(a)
  return {g:g-used.g,ml:ml-used.ml}
}
export function awake(w,p){return p.fit<=w.t&&p.state==='crew'}
export const clock=t=>'Год '+(1+Math.floor(t/YEAR))+' · день '+(1+Math.floor(t%YEAR/DAY))+' · '+String(t%DAY).padStart(2,'0')+':00'
