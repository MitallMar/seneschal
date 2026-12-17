import type { People } from '../sim/heritage'
import type { Preview, Site, Tale } from '../sim/types'
import { castIds, heritage, helper, kinName, locals, peopleTitle, roots } from '../sim/heritage'
import { folk, status } from '../sim/data'
import { lit, numberWord, party, person } from '../sim/core'
import { atlas } from '../sim/maze'
import { places } from '../sim/shops'
import { lureLimit } from '../sim/people'
import { crowdedPair, homeForecast } from '../sim/strain'
import { s } from './state'
import { B, I, aside, chip, face, label, modal, more, note, small, split, sub, words } from './common'

const population=Object.keys(heritage) as People[]
const worksite:Record<number,Site>={6:'office',7:'loom',15:'forge',20:'market',22:'lab',23:'inn',32:'forge',33:'lab',34:'loom'}
const profession=(id:number)=>locals[id]||folk(id).job
const next=(id:number)=>{
  if(id===31)return small('open:plot','К межевым знакам')
  if(id===21)return small('go:book','Письма')
  const work=worksite[id]
  if(work)return small('open:site.'+work,places[work].n+' '+I('arrow',15))
  return B('open:hero.'+id,'Открыть досье '+I('arrow',15),'btn teal sm')
}
export function residentCard(id:number){
  const origin=roots[id],work=worksite[id]
  const p=person(s,id),where=p&&party(s,id)
  const link=p?(where?where.name:status[p.status]):work?lit(s,work)>=(id>=32?3:1)?places[work].n:id>=32?'Помощь с III ступени':'Ждёт открытия':''
  const other=castIds.filter(k=>k!==id&&roots[k].kind===origin.kind)
  return modal(words([kinName(id),profession(id)]),s.names[id],
    `<div class="root-card">
       ${face(id,174)}<div>${label(origin.home)}
       <p>${origin.line}</p>
       ${link?chip(link):''}</div>
    </div>
    ${sub(kinName(id),small('open:peoples','Все народы'))}
    <p>${heritage[origin.kind].tale}</p>
    ${aside(heritage[origin.kind].rule,'teal','map')}
    ${other.length?sub('Из того же народа')+'<div class="kin-bench">'+other.map(k=>B('replace:from.'+k,
      face(k,39)+'<span><b>'+s.names[k]+'</b><small>'+profession(k)+'</small></span>','rowbtn')).join('')+'</div>':''}`,
    B('close','Назад','link')+next(id),'medium')
}
export function peoples(){
  return modal('Книга двора · жители и гости · '+castIds.length,'Народы у переправы',
    `<div class="kin-grid">${population.map(kind=>{
      const ids=castIds.filter(id=>roots[id].kind===kind)
      return `<article class="kin-entry">${split('<h3>'+peopleTitle[kind]+'</h3>',chip(ids.length))}
        ${note(heritage[kind].rule)}
        <div class="kin-faces">${ids.map(id=>B('open:from.'+id,face(id,56)+'<span>'+s.names[id]+'</span>',
          'kin-face',profession(id)+' · '+roots[id].home)).join('')}</div>
        </article>`
    }).join('')}</div>
    ${note('В книгу внесены и те, о ком пока знают только со слов гонцов. У переправы собираются опытные проводники со всего света.') }`,
    small('open:invite','Приглашения')+B('open:gate','К воротам','btn primary'),'wide kin-ledger')
}
export const passport=(id:number,character:string,age:number)=>
  `${label(words([character,kinName(id)]),numberWord(age,'год','года','лет'))}
  ${small('open:from.'+id,roots[id].home+' '+I('arrow',14),'kin-more','Откуда родом и что это даёт в походе')}`
export function artisan(id:Site){
  const p=places[id],n=helper(id)
  if(n<0)return ''
  const ready=lit(s,id)>=3
  const master=()=>B('open:from.'+p.face,face(p.face,45)+'<span><b>'+s.names[p.face]+'</b><small>'+kinName(p.face)+' · '+profession(p.face)+'</small></span>','rowbtn')
  return `<div class="craft-people">${master()}
    ${B('open:from.'+n,face(n,45)+'<span><b>'+s.names[n]+'</b><small>'+kinName(n)+' · '+
      (ready?'Вторая смена':lit(s,id)===2?'Учится до III ступени':'Придёт на II ступени')+'</small></span>','rowbtn'+(ready?'':' waiting'))}</div>`
}
export function strainNote(v:Preview,full=false){
  if(v.hold||!v.job.members.length)return ''
  const j=v.job,rows=homeForecast(s,v,atlas[j.route].tier),limit=lureLimit(s)
  const bad=rows.filter(a=>a.heavy>=limit)
  const near=rows.filter(a=>a.heavy>=5)
  const pair=crowdedPair(s,j.members)
  const mixed=pair.length&&!j.supply.includes('cloak')
  if(!full){
    const why=mixed?pair.map(i=>s.names[i]).join(' и ')+' · защита −1. Помогут сигнальный шнур или общая тренировка.':''
    return (why?aside(why,'warn','link'):'')+(bad.length?aside('Тяга может достичь предела · '+bad.map(a=>s.names[a.p.id]).join(', ')+'. Проверьте настой и печать.','warn','caution'):'')
  }
  const value=(n:number,m:number)=>n===m?String(n):n+'–'+m
  const tired=rows.some(a=>a.fatigue>=6)
  return more('Наутро · '+(bad.length?'тяга у предела':tired?'понадобится отдых':near.length?'зов глубины':'усталость и тяга'),
    `<div class="tired-grid">
      <small>Связка</small><small>Усталость</small><small>Тяга</small>
      ${rows.map(({p,light,heavy,fatigue,detail})=>
        `${small('open:hero.'+p.id,s.names[p.id])}
        <b class="${fatigue>=6?'negative':''}">${p.fatigue} → ${fatigue}</b>
        <b class="${heavy>=limit?'negative':''}">${p.pull} → ${value(light,heavy)}</b>
        ${detail?'<small class="trip-extra">'+detail+'</small>':''}`
      ).join('')}</div>
      ${note('Если вернутся вовремя. Учтены нынешние бани, жильё и лавка. Усталость 6 не даст выйти снова. При тяге 5 труднее защищаться, при '+limit+' искатель может навсегда уйти в глубину.')}
      ${small('open:peoples','Особенности народов')}`,'',!!bad.length||tired)
}
export function spent(t:Tale){
  return more('Что стоил выход каждому',`<div class="tired-grid">
    <small>Связка</small><small>Усталость</small><small>Тяга</small>
    ${t.strain.map(x=>`${small('open:hero.'+x.id,s.names[x.id])}<b>${x.start} → ${x.fatigue}</b>
      <b>${x.before} → ${x.pull}</b>${x.detail?'<small class="trip-extra">'+x.detail+'</small>':''}`).join('')}</div>
    ${note('Состояние на последнем участке, до отдыха и лечения в стане.')}`)
}
