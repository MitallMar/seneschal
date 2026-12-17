import type { Run } from '../sim/types'
import { beginning, identify, objective, scenarios } from '../sim/scenarios'
import { d10, remainingDays } from '../sim/core'
import { run, s, ui } from './state'
import { B, I, aside, chip, face, label, metric, modal, note, small, split } from './common'

const painting=(i:number,cls='')=>`<div class="art sample-paint ${cls}" style="background-position:${i%2*100}% ${[13,23,87,82][i]}%" aria-hidden="true"></div>`
export function samples(){
  return modal('Книга двора · четыре короткие партии','Начать с середины осени',
    `<div class="shorts-grid">${scenarios.map((a,i)=>B('short:'+i,painting(i)+`<div class="blurb">
      ${split(label(a.theme),chip((9-beginning(i))*10+' дней'))}
      <h3>${a.title} ${I('arrow',17)}</h3>
      <span>${a.goal}</span></div>`,'story-card')).join('')}</div>
    ${note('Выберите ситуацию. Каждая начнётся как отдельная партия, все прежние решения можно посмотреть в книге. Правила и план такие же, как при игре с сентября.')}`,
    B('close','Назад','btn soft')+B('setup','Полная осень '+I('arrow',15),'btn primary'),'wide')
}
export function storyName(r:Run){
  const n=identify(r)
  return n>=0?scenarios[n].title:''
}
export function shortStatus(){
  const n=identify(run)
  if(n<0)return ''
  const c=scenarios[n]
  if(s.end){
    const done=s.end==='won'&&objective(s,n)
    return aside('<b>'+c.title+' · '+(done?'цель достигнута':'цель не достигнута')+'</b><br>'+c.goal+
      ' '+small('open:shorts','Другие ситуации'),done?'teal':'warn','flag')
  }
  return small('open:brief',I('book',15)+' '+c.title,'','Цель короткой партии')
}
export function briefing(){
  const n=identify(run),c=scenarios[n]
  if(!c||s.end)return samples()
  const t=beginning(n)
  return modal('Короткая партия · '+d10(s.t),c.title,
    painting(n,'story-wide')+`<div class="row brief-head">${face(s.start.portrait,54)}<div>
      ${label('Старшина · '+c.name)}<p>${c.text}</p></div></div>
      <div class="metrics tight">${metric('До зимы',remainingDays(s)+' дн.') }${metric('Внесли',s.collected+' / '+s.quota)}${metric('Касса',s.cash)}</div>
      ${aside('<b>'+c.goal+'</b><br>'+c.first,'teal','flag')}
      ${note('В книге есть вся история с 1 сентября. Правила те же, что в полной партии. Ответ можно пересмотреть до печати.')}`,
    small('open:report.'+(t-1),'Что было раньше')+B('dismiss','Ко двору','btn soft')+B(c.action,c.label+' '+I('arrow',16),'btn primary'),'medium')
}
export function freshBrief(){
  const n=identify(run)
  return ui.page==='game'&&n>=0&&s.t===beginning(n)&&!s.end&&!run.draft.length
}
