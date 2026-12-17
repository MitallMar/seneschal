import type { State } from './types'
import { book, team } from './core'
import { atlas, siteName } from './maze'
import { completed } from './forecast'
import { residents } from './settlers'
import { openAny } from './plots'

export const minimumOwners=4
export function roadClaims(s:State){
  // The actual people at departure matter. A split of an old team cannot by itself
  // prove that there are two independent crews. At least half the witnesses must stay.
  const claims=s.tales.flatMap((x,index)=>{
    const g=team(s,x.team)
    const tier=atlas[x.route].tier
    if(!completed(x.result)||tier<4)return []
    const need=Math.max(2,Math.ceil(x.people.length/2))
    const staying=g.gone?[]:x.people.filter(id=>g.members.includes(id))
    return [{x,index,tier,g,need,staying,valid:staying.length>=need}]
  }).sort((a,b)=>b.tier-a.tier||b.x.turn-a.x.turn)
  const valid=claims.filter(a=>a.valid)
  for(const a of valid){
    const b=valid.find(b=>a.g.id!==b.g.id&&a.x.route===b.x.route&&a.x.people.every(id=>!b.x.people.includes(id)))
    if(b)return {claims,valid,proof:[a,b],keys:2}
  }
  return {claims,valid,proof:valid.slice(0,1),keys:valid.length?1:0}
}
export function localRights(s:State){
  const n=residents(s).length
  const opened=openAny(s)
  const papers=!!opened&&n>=minimumOwners
  return {owners:n,opened:!!opened,papers}
}
export function recordCity(s:State){
  const prior=s.reports.at(-1)?.city
  const {keys,proof}=roadClaims(s)
  const rights=localRights(s)
  if(keys===2&&prior?.keys!==2){
    book(s,'town','story','Вторая связка ключей',proof.map(p=>'«'+p.g.name+'»').join(' и ')+' вернулись с добычей из одного места. '+siteName(proof[0].x.route)+'. Удержите людей до зимы.','city')
  }else if(keys<2&&prior?.keys===2){
    book(s,'town','down','На глубине не осталось смены','Изменилась хотя бы одна из связок. Составы можно сверить в грамоте.','city')
  }else if(keys===1&&!prior?.keys){
    book(s,'town','up','Есть кому вести на глубину',proof[0].g.name+' · '+siteName(proof[0].x.route)+'. Для смены нужен второй отряд из других людей.','city')
  }
  if(rights.papers&&!prior?.papers){
    book(s,'town','story','В книге землемера хватило имён','Общая стройка работает. Вкладчиков в стане · '+rights.owners+'. Если к зиме останется четверо или больше, их запишут в общую грамоту.','city')
  }else if(!rights.papers&&prior?.papers){
    book(s,'town','down','Четвёртой подписи не хватает','Вкладчики уехали или погибли. Нужно удержать хотя бы четверых.','city')
  }
  return {keys,...rights}
}
