import type { Engraver, Journey, Person, Preview, Site, Tale } from '../sim/types'
import { axes, levels, modes, risks } from '../sim/data'
import { freeCash, meetLeft, onBooks, party, shortDate, team } from '../sim/core'
import { atlas, siteName } from '../sim/maze'
import { act } from '../sim/game'
import { preview } from '../sim/forecast'
import { artisans, craftNames, etchIssue, etchPrice, etched, familiar, owned, potency, sources } from '../sim/keepsake'
import { places } from '../sim/shops'
import { readyAs } from '../sim/compare'
import { proposed } from './route'
import { s, ui } from './state'
import { B, C, I, aside, chip, cost, face, modal, more, note, pct, rnk, small, split, sub, words } from './common'

const symbols:Record<Engraver,string>={
  forge:'M12 9L24 5 36 9 40 20 34 22 32 19 34 36 24 42 14 36 16 19 14 22 8 20ZM16 8Q24 24 32 8M15 27L24 32 33 27M24 17V42M10 15L14 17M38 15L34 17',
  lab:'M23 7V3M23 40V44M5 24H2M42 24H45M35 34L40 40M9 10L13 14M35 13L40 8M7 39L12 34M8 24a15 15 0 1 1 30 0A15 15 0 0 1 8 24ZM15 24Q15 16 23 16M28 32Q32 29 32 24M20 24 23 20 26 24 23 28Z',
  loom:'M9 14L39 35 33 42 5 19ZM18 20L30 8Q37 3 40 9Q44 14 39 19L31 28M22 30L15 40Q9 45 6 39L14 25M31 19L38 11M14 34L20 27M18 22L24 26 21 30 15 26Z'
}
const token=(k:Engraver)=>`<span class="engraved token-${k}" aria-hidden="true"><svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="${symbols[k]}"/></svg></span>`
const open=(id:number)=>'open:emblem.'+id
const rates=(v:Preview)=>v.hold||v.stop?'Отряд остаётся в стане':pct(v.clear)+' / '+pct(v.injured)+' / '+pct(v.risk)
export function badge(p:Person){
  const e=owned(s,p.id)
  if(!e&&(s.end||!['hired','camp'].includes(p.status)||!p.tours||party(s,p.id)?.type==='free'))return ''
  const has=sources(s,p.id).length>0
  return B(open(p.id),(e?token(e.site):I('star',21))+'<span class="grow"><b>'+
    (e?etched(e.site,e.route)+' '+levels[e.quality]:'Именная вещь')+'</b><small>'+
    (e?'Возвращений · '+e.uses+' · срабатываний · '+e.helped:has?'Выбрать мастера и знак пройденного участка.':'После первого успеха с III яруса.')+
    '</small></span>'+I('chevron',15),'rowbtn')
}
function gradeInfo(l:number,axis:number){
  return 'Если опасность снижает навык «'+axes[axis]+'», вещь даёт +1. На отмеченном участке ещё +1.'+
    (l>=3?' Срабатывает также, когда из-за состояния хода нужно на 2 больше по этому навыку.':'')+
    (l===5?' Мастер уже подогнал вещь, сразу ещё +1.':l===4?' После одного возвращения ещё +1.':' После двух возвращений ещё +1.')
}
export function emblem(id:number,route:number){
  const g=party(s,id)
  const e=owned(s,id)
  const proofs=sources(s,id)
  const back=small('open:hero.'+id,'Личное дело')+B('close','Назад','btn soft')
  if(e){
    const made=craftNames[e.site]
    const threshold=familiar(e)
    const gradual=e.quality===5||e.uses>=threshold
    const history=s.tales.flatMap((t,i)=>{
      const y=t.emblems.find(z=>z.owner===id)
      if(!y)return []
      const fired=t.result.boosts.some(b=>b.owner===id)
      return [B('open:tale.'+i,`<span class="grow"><b>${siteName(t.route)}</b><small>${shortDate(t.turn)} · ${t.result.danger.name} · ${risks[t.result.kind]}</small></span>
        ${fired?chip(axes[made.axis]+' +'+potency(y,t.route),'ok'):chip('Без прибавки')}${I('chevron',15)}`,'rowbtn')]
    })
    return modal(s.names[id]+' · '+places[e.site].n+' '+levels[e.quality],etched(e.site,e.route),
      `<div class="sig-lead">${token(e.site)}<div><b>${made.note}</b>
      ${note('Мастер · '+s.names[e.maker]+' · '+shortDate(e.turn)+'. '+gradeInfo(e.quality,made.axis))}</div></div>
      ${aside('Сейчас при срабатывании · '+axes[made.axis]+' +'+potency(e,e.route)+' на своём участке, +'+potency(e,-1)+' на других. '+
        (gradual?'Вещь по руке.':threshold-e.uses===1?'Ещё одно возвращение усилит вещь.':'Вещь усилится через два возвращения.'),'teal','star')}
      ${sub('Откуда взялся знак')}
      ${B('open:tale.'+e.report,face(id,39)+'<span class="grow"><b>'+siteName(e.route)+'</b><small>Первый успех · '+shortDate(s.tales[e.report].turn)+'</small></span>'+I('chevron',15),'rowbtn')}
      ${sub('В деле',chip('Срабатываний · '+e.helped))}
      ${history.reverse().join('')||note('Ждёт первого выхода вместе с владельцем.')}
      ${note('Именная вещь остаётся у владельца, даже если он сменит отряд или покинет стан. Если в связке несколько вещей одного вида, сработает самая сильная.') }`,back,'medium')
  }
  if(!proofs.length)return modal(s.names[id],'Именная вещь',
    note('Сначала вернитесь с товаром с III яруса или глубже. Мастер перенесёт на вещь знак места, в котором отличился искатель. Нужна мастерская от II ступени.'),back,'medium')
  const chosen=proofs.find(t=>t.route===route)||proofs[0]
  const picked=chosen.route
  const onMap=ui.screen==='maze'&&ui.selected===g?.id
  const choice=g&&onMap?proposed(g):g
  const before=choice&&preview(s,choice)
  const measure=before&&!before.hold&&!before.stop&&before.job.members.includes(id)
  const estimate=measure&&g&&choice?sub(g.name+' · '+siteName(choice.route),chip(modes[choice.order].name))+
    note((onMap?'Для цели на карте':'По назначению')+' · успех / срыв / в том числе пропажа. Сейчас '+rates(before!)+'.'):''
  return modal('Снаряжение · '+s.names[id],'Именной заказ',
    `<div class="row wraps">${face(id,42)}<div class="grow"><b>Знак пройденного участка</b>
      ${note('Только одна вещь на человека. Остаётся с владельцем и не занимает место в поклаже отряда.')}</div></div>
    <div class="row wraps">${proofs.map(x=>B('replace:emblem.'+id+'.'+x.route,siteName(x.route),
      'btn sm '+(x.route===picked?'teal':'soft'))).join('')}</div>
    ${small('open:tale.'+chosen.report,'При первом успехе · '+s.tales[chosen.report].result.danger.name+' '+I('arrow',13))}
    ${estimate}
    ${artisans.map(k=>{
      const issue=etchIssue(s,id,k,picked),d=craftNames[k],grade=s.street[k].level
      const cmd='engrave.'+id+'.'+k+'.'+picked
      let compare=''
      if(!issue&&measure&&g&&choice){
        const copy=act(s,cmd)
        const next=preview(copy,readyAs(team(copy,g.id),choice))
        const helped=next.trials.filter(x=>x.boosts.some(b=>b.owner===id)).length
        const color=next.clear>before!.clear||next.injured<before!.injured?'positive':''
        compare='<small class="'+color+'"><b>'+rates(next)+'</b> · сработает в '+helped+' из '+next.trials.length+' исходов</small>'
      }
      return `<section class="inset">
        <div class="row">${token(k)}<span class="grow"><b>${etched(k,picked)}</b> ${rnk(grade)}
        <small>${places[k].n} · ${axes[d.axis]}</small>${compare}</span>
        ${!issue?C(cmd,'Заказать '+cost(etchPrice(s,k),true),'btn sm teal','За одну встречу с мастером'):small('open:site.'+k,'К мастеру')}</div>
        ${issue?note(issue):''}
        ${more('Когда помогает',note(d.note+' '+gradeInfo(Math.max(2,grade),d.axis)))}
      </section>`
    }).join('')}
    ${note('Мастер получает '+(4+Number(s.master.craft>=2))+' опыта, старшина 2, настроение владельца +5. Для каждого навыка учитывается сильнейшая вещь. Она помогает в пути. Старший решает, идти ли, без расчёта на неё.') }`,
    split('<b>'+freeCash(s)+' мон.</b>','Встреч · '+meetLeft(s))+B('close','Назад','btn soft'),'medium')
}
export function stampLink(site:Site){
  if(!artisans.includes(site as Engraver))return ''
  return B('open:patrons.'+site,token(site as Engraver)+'<span class="grow"><b>Именной заказ</b><small>Со II ступени · личная вещь со знаком места</small></span>'+I('chevron',15),'rowbtn')
}
export function patrons(key:string){
  const maker=artisans.includes(key as Engraver)?key as Engraver:null
  const crew=maker?null:team(s,+key)
  const candidates=onBooks(s).filter(p=>(!crew||crew.members.includes(p.id))&&party(s,p.id)?.type!=='free'&&sources(s,p.id).length)
  return modal(crew?.name||places[maker!].n,'Именные вещи',
    note('Мастеру нужен рассказ о первом успехе на III ярусе или глубже. Можно выбрать любой такой участок из личной истории. Выбор мастера определит, какой навык получит поддержку.')+
    (candidates.map(p=>B(open(p.id),face(p.id,40)+'<span class="grow"><b>'+s.names[p.id]+'</b><small>'+
      (owned(s,p.id)?'Уже есть именная вещь':sources(s,p.id).map(t=>atlas[t.route].name).join(' · '))+'</small></span>'+I('chevron',15),'rowbtn')).join('')||
      note('Своих людей с нужным опытом пока нет. Участники вольных отрядов могут получать заказы после заключения договора.')),
    B('close','Назад','btn soft'),'medium')
}
export function emblemsOnRoad(j:Journey|Tale){
  if(!j.emblems.length)return ''
  return more('Именные вещи · '+j.emblems.length,j.emblems.map(e=>{
    const z='result' in j?j.result.boosts.find(b=>b.owner===e.owner):null
    return B(open(e.owner),token(e.site)+'<span class="grow"><b>'+etched(e.site,e.route)+'</b>'+
      '<small>'+words([s.names[e.owner],axes[craftNames[e.site].axis]+' +'+potency(e,j.route),'result' in j?z?'сработало':'не сработало':'при срабатывании'])+'</small></span>'+I('chevron',15),'rowbtn')
  }).join(''))
}
