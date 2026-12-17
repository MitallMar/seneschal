import type { Person, Site } from '../sim/types'
import { onBooks, party, shortDate } from '../sim/core'
import { options } from '../sim/people'
import { places } from '../sim/shops'
import { homeStory, aim, capital, contribution, founders, resident, residents, wishes } from '../sim/settlers'
import { homeButton } from './homes'
import { s } from './state'
import { B, I, aside, chip, face, label, modal, note, small, split, sub } from './common'

function card(p:Person){
  const a=aim(s,p),w=a.wanted,id=p.id
  const tell=p.stake?places[a.site].n+' · личный вклад в '+shortDate(p.stake.turn):
    w.goal+' · '+a.n+' / '+w.need+(a.ready?' · '+a.problem:'')
  return B('open:hero.'+id,face(id,40)+`<span class="grow"><b>${s.names[id]} · ${w.name}</b>
    <small>${tell}</small></span>`+I('chevron',14),'rowbtn')
}
export function desire(p:Person){
  const a=aim(s,p),w=a.wanted
  const call=small('open:site.'+a.site,places[a.site].n+' '+I('arrow',14))
  if(p.stake){
    return `<article class="local-goal">
      ${split(label(w.name),chip('Вклад · '+shortDate(p.stake.turn),'ok'))}
      ${note(homeStory(s,p.id))}
      ${split(call,small('open:neighbors','Все вкладчики'))}
      ${p.status==='retired'?note('Остался жить в стане. Вклад учитывается у землемера.'):resident(p)?note('До решения об отъезде на декаду больше. Склонность к утайке ниже на 6 п.'+(p.id===2?' Пока Милен в стане и здоров, сила поиска +1.':'')):''}
    </article>`
  }
  return `<article class="local-goal">
    ${split(label('Личная цель · '+w.name),chip(a.n+' / '+w.need,a.ready?'ok':''))}
    <p>${w.goal}. ${a.ready?a.problem+'.':''}</p>
    ${note('После успеха вложит '+capital+' своих монет. Нужны открытые двери, здоровье и '+(capital+3)+' мон. на руках после расходов. Заведение получит до '+contribution+' опыта.')}
    ${split(call,small('open:neighbors','Цели остальных'))}
  </article>`
}
export function neighbors(){
  const local=residents(s)
  const aspiring=onBooks(s).filter(p=>!p.stake).sort((a,b)=>Number(aim(s,b).ready)-Number(aim(s,a).ready))
  const gone=s.folks.filter(p=>p.stake&&!resident(p))
  return modal('Книга землемера','Кто пускает корни',
    `${aside('Возвращаясь с добычей, люди копят на свою мечту. Если подходящее заведение открыто, они могут вложить в него '+capital+' монет. Платит сам искатель. +'+contribution+' опыта заведению до его предела, жителям +2 доверия.','teal','home')}
     ${homeButton()}
     ${sub('Уже вложились',chip('Остаются · '+local.length,'ok'))}
     ${local.map(card).join('')||note('Первые имена внесём после расчёта.')}
     ${aspiring.length?sub('Ради чего работают')+aspiring.map(card).join(''):''}
     ${gone.length?sub('Уехали или погибли')+gone.map(card).join('')+note('Их вклад остался в стане.'):''}`,
    B('open:gate','К воротам','link')+B('close','Закрыть','btn primary'),'medium')
}
export function invested(id:Site){
  const f=founders(s,id)
  const ready=onBooks(s).filter(p=>wishes[p.id].site===id&&!p.stake&&aim(s,p).ready)
  if(!f.length&&!ready.length)return ''
  const who=(p:Person)=>small('open:hero.'+p.id,s.names[p.id])
  return `<div class="investments">
    ${f.length?split('<b>Вложились</b> · '+f.map(who).join(', '),small('open:neighbors','Вклады '+I('arrow',14))):''}
    ${ready.length?note('Цель близка · '+ready.map(who).join(', ')+'. Проверьте здоровье, личный кошелёк и условия.') : ''}
  </div>`
}
export function mayLeave(){
  const risk=onBooks(s).filter(p=>{
    const g=party(s,p.id)
    if(g?.active||g?.missing||p.debt||p.injured)return false
    const a=options(s,p)
    return a.asks.length&&a.left<=1&&!a.grace
  })
  return !risk.length?'':aside('<b>На пороге отъезда</b><br>'+risk.map(p=>{
    const g=party(s,p.id)
    return small('open:hero.'+p.id,s.names[p.id])+(g&&g.type!=='house'?' и отряд «'+g.name+'»':'')+' · '+options(s,p).asks[0]
  }).join('<br>')+note('Если условия не улучшатся к расчёту, они могут уйти.'),'warn','group')
}