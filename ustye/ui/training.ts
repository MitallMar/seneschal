import { names } from '../sim/heritage'
import type { Journey, Team } from '../sim/types'
import { levels } from '../sim/data'
import { activeFolk, bond, idle, team } from '../sim/core'
import { crewRank, eligible, grades, method, methodIds, methods, practiced } from '../sim/crews'
import { threads, trained } from '../sim/links'
import { s } from './state'
import { B, C, I, aside, bar, chip, face, label, modal, note, small, split, sub } from './common'

function progress(g:Team){
  const n=crewRank(g)
  return g.fame+(n>=4?' · мастерство':' / '+grades[n])
}
export function schoolRow(g:Team){
  const n=crewRank(g)
  const ready=eligible(g)&&idle(g)&&!s.end
  const working=method(g,activeFolk(s,g).map(p=>p.id))
  const title=ready?'Выбрать приём':g.tactic?methods[g.tactic].name:'Обучение отряда'
  const sub=g.tactic&&!working?'Не хватает знатоков':progress(g)
  return B('open:method.'+g.id,`<div class="grow">
    ${split('<b>Опыт отряда · '+levels[n]+'</b>','<small>'+sub+'</small>')}
    ${bar(g.fame,grades[n]??24,'gold')}</div>
    ${chip(title,ready?'amber':working?'ok':'')}${I('chevron',16)}`,'crew-school row'+(ready?' ready':''),'Приёмы, общий опыт и люди, которые могут обучить новичков')
}
export function groupLesson(id:number){
  const g=team(s,id),rank=crewRank(g)
  const full=practiced(g,activeFolk(s,g).map(p=>p.id))
  const automatic=g.type!=='house'
  const can=eligible(g)&&!s.end&&idle(g)
  return modal('Опыт отряда · '+levels[rank],'«'+g.name+'»',
    `${split(label('За эту осень'),'<b>'+progress(g)+'</b>')}
     ${bar(g.fame,grades[rank]??24,'gold')}
     ${note('За удачный выход дают столько опыта, на каком ярусе побывали. Упражнения или неудачный выход с возвращением дают 1. Рост на 6, 14 и 24 очках.')}
     ${aside(full.length>1?'Приём могут выполнить вместе · '+names(s,full)+'.':'Приёму нужны двое со стажем в отряде. Каждому хватит двух возвращений или одной общей тренировки.',full.length>1?'teal':'warn','group')}
     ${sub('Общий приём',chip(g.tactic?'Выбран':automatic?'Решают сами':rank<2?'Со II ступени':can?'Выберите один':'Дождитесь возвращения',can?'amber':''))}
     ${automatic?note('Старшие сохраняют право выбрать свой приём даже на сезонном договоре.'):note('Выбор на весь сезон. Следующие ступени усиливают выбранный приём.')}
     ${methodIds.map(k=>{
       const a=methods[k],chosen=g.tactic===k
       return `<article class="school ${chosen?'picked':''}">
         ${split('<h3>'+a.name+'</h3>',chosen?chip('Освоено','ok'):can?C('method.'+id+'.'+k,'Принять','btn teal sm'): '')}
         ${note('«'+a.leader+'»')}
         <div class="ladder">${a.steps.map((t,i)=>`<div class="${i+2<=rank?(chosen?'learnt':'learning'):''}">
           <b>${levels[i+2]}</b><span>${t}</span></div>`).join('')}</div>
       </article>`
     }).join('')}
     ${sub('Кто знает сигналы')}
     ${g.members.map(id=>B('open:hero.'+id,face(id,32)+'<b class="grow">'+s.names[id]+'</b>'+
       chip(Math.min(2,g.joint[id]||0)+' / 2',full.includes(id)?'ok':'')+I('chevron',14),'rowbtn')).join('')}
     ${note('Один знакомый с приёмом человек не сможет проделать всё за остальных. При замене участников опыт отряда сохраняется.')}
     ${tiesPanel(g.members)}`,
     small('team:'+id,'В отряд')+B('close','Закрыть','btn primary'),'medium')
}
export function tiesPanel(ids:number[],member=-1){
  const list=threads(ids).filter(x=>member<0||x.pair.includes(member))
  return list.length?`<section class="ties">
    ${list.map(x=>{
      const good=trained(s,x)
      const active=activeFolkOf(ids,x.pair)
      const score=bond(s,...x.pair)
      return `<div class="tie">
        ${split('<b>'+x.title+'</b>',active?chip(good?'Вместе':'Связь '+score+' / '+x.need,good?'ok':'amber'):chip('Не в строю'))}
        <div class="row wraps">${x.pair.map(id=>small('open:hero.'+id,face(id,26)+s.names[id])).join(I('link',14))}</div>
        ${note(good?x.after:x.before+' Помогут совместные выходы и упражнения.')}
      </div>`
    }).join('')}</section>`:''
}
function activeFolkOf(ids:number[],pair:number[]){
  return pair.every(id=>ids.includes(id)&&s.folks.some(p=>p.id===id&&!p.injured&&p.status==='hired'))
}
export function joinWarning(g:Team){
  const fresh=threads(activeFolk(s,g).map(p=>p.id)).filter(x=>!trained(s,x))
  const trouble=fresh.filter(t=>t.clash.some(x=>x<0))
  return trouble.length?aside(trouble.map(x=>x.before).join(' ')+' '+small('open:method.'+g.id,'Сыгранность '+I('arrow',14)),'warn','link'):''
}
export function artHint(j:Journey){
  const art=j.art
  return art?note('Приём отряда · '+methods[art.type].name+' '+levels[art.rank]+'. '+methods[art.type].steps.slice(0,art.rank-1).join(' ')):''
}