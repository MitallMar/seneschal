import type { Axis, Danger, Emblem, Engraver, Journey, Line, State, Three, Trial } from './types'
import { book, freeCash, idle, meeting, meetLeft, merit, mood, party, person,
  remember, requireThat, spend } from './core'
import { helper } from './heritage'
import { atlas, weather } from './maze'
import { places } from './shops'
import { vacancy, work } from './town'

export const craftNames:Record<Engraver,{n:string;axis:Axis;note:string}>={
  forge:{n:'Нагрудник',axis:1,note:'Стальные чешуйки гасят удар и звон.'},
  lab:{n:'Линза',axis:0,note:'Порошок под стеклом тянется к свежему воздуху.'},
  loom:{n:'Перевязь',axis:2,note:'На пряжке оставлена петля для второго тюка.'}
}
export const artisans=Object.keys(craftNames) as Engraver[]
const engraving=['','','Тёплый мох','Медный звон','Два отражения','Живой уголь','Встречная вода','Белый берег']
export const etched=(site:Engraver,route:number)=>craftNames[site].n+' «'+engraving[route]+'»'
export const etchPrice=(s:State,site:Engraver)=>10+2*s.street[site].level
export const familiar=(e:Emblem)=>e.quality>=4?1:2
export const potency=(e:Emblem,route:number)=>1+Number(e.route===route)+Number(e.uses>=familiar(e)||e.quality===5)
export const owned=(s:State,id:number)=>s.emblems.find(x=>x.owner===id)
export function sources(s:State,id:number){
  const paths=new Map<number,number>()
  for(const [i,t] of s.tales.entries()){
    if(atlas[t.route].tier<3||!t.people.includes(id)||!['safe','touch'].includes(t.result.kind))continue
    if(!paths.has(t.route))paths.set(t.route,i)
  }
  return [...paths.entries()].map(([route,report])=>({route,report})).reverse()
}
export function etchIssue(s:State,id:number,site:Engraver,route:number){
  if(!Object.hasOwn(craftNames,site))return 'Такой мастер именных заказов не делает.'
  const p=person(s,id),g=party(s,id)
  if(s.end)return 'Осень завершена.'
  if(!p||!['hired','camp'].includes(p.status))return 'Владелец должен жить в стане.'
  if(owned(s,id))return 'У этого человека уже есть именная вещь.'
  if(g?.type==='free')return 'У вольных своя оснастка. Нужен договор.'
  if(g&&!idle(g)||p.injured)return 'Для примерки дождитесь возвращения и выздоровления.'
  if(!sources(s,id).some(x=>x.route===route))return 'Нужен успешный выход этого искателя на выбранный участок с III яруса.'
  if(s.street[site].level<2)return 'Мастер начнёт принимать именные заказы со II ступени.'
  if(vacancy(s,site)<1)return 'До следующей декады заказов не примут.'
  if(!meetLeft(s))return 'Нужна встреча с мастером.'
  if(freeCash(s)<etchPrice(s,site))return 'Не хватает '+(etchPrice(s,site)-freeCash(s))+' мон.'
  return ''
}
export function engrave(s:State,id:number,site:Engraver,route:number){
  const issue=etchIssue(s,id,site,route)
  requireThat(!issue,issue)
  const p=person(s,id),w=s.street[site],name=etched(site,route)
  const maker=w.used>0&&w.level>=3?helper(site):places[site].face
  const cost=etchPrice(s,site)
  meeting(s);spend(s,cost,'kit',name+' · '+s.names[id])
  const report=sources(s,id).find(x=>x.route===route)!.report
  s.emblems.push({owner:id,site,route,report,maker,turn:s.t,quality:w.level,uses:0,helped:0})
  w.used++
  work(s,site,4+Number(s.master.craft>=2),cost)
  mood(p,5);merit(s,2,'gear')
  remember(s,p,name+'. На внутренней стороне стоит дата первого удачного выхода на участок.')
  book(s,'people','up',name+' · '+s.names[id],'Именной заказ. Мастер · '+s.names[maker]+'. Знак места · '+atlas[route].name+'.','emblem.'+id)
}
// Save the fitted grade and the wearer's practice at departure. Among several
// pieces serving one purpose, only the strongest takes the load.
export function carried(s:State,members:number[]){
  return s.emblems.filter(e=>members.includes(e.owner)).map(e=>({...e}))
}
export function personalHelp(s:State,j:Journey,d:Danger,k:string){
  const lines:Line[]=[]
  if(!j.emblems.length)return lines
  for(const site of artisans){
    const axis=craftNames[site].axis
    const fit=j.emblems.filter(e=>e.site===site&&(d.mod[axis]<0||e.quality>=3&&weather[k].mod[axis]>=2))
      .sort((a,b)=>potency(b,j.route)-potency(a,j.route)||a.turn-b.turn||a.owner-b.owner)[0]
    if(!fit)continue
    const add:Three=[0,0,0]
    add[axis]=potency(fit,j.route)
    lines.push({owner:fit.owner,why:s.names[fit.owner]+' · '+etched(site,fit.route),add})
  }
  return lines
}
export function wear(s:State,j:Journey,o:Trial){
  const changes=[]
  for(const worn of j.emblems){
    const e=owned(s,worn.owner)!
    const effective=o.boosts.some(x=>x.owner===e.owner)
    if(effective)e.helped++
    if(o.kind==='lost')continue
    e.uses++
    if(e.uses===familiar(e)&&e.quality<5){
      const label=etched(e.site,e.route)
      changes.push(s.names[e.owner]+' · снаряжение по руке. '+label+' даёт ещё +1.')
      remember(s,person(s,e.owner),'Снаряжение теперь как влитое. '+label+' даёт ещё +1 при срабатывании.')
      book(s,'people','up',s.names[e.owner]+' · снаряжение по руке',label+' теперь даёт ещё +1.','emblem.'+e.owner)
    }
  }
  return changes
}
