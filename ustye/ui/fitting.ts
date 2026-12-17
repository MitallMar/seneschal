import type { Order, Preview } from '../sim/types'
import { party, person } from '../sim/core'
import { folk, modes } from '../sim/data'
import { eligibleRoster, fitting, houses } from '../sim/fitting'
import { siteName } from '../sim/maze'
import { B, I, aside, chip, cost, face, label, modal, note, pct, split, sub, three, tip, words } from './common'
import { s, ui } from './state'

export function comparePerson(id:number,cls='btn soft sm'){
  if(!eligibleRoster(s,id))return ''
  const home=party(s,id)||houses(s).find(g=>g.id===ui.selected)||houses(s)[0]
  return B('open:roster.'+id+'.'+home.id,I('group',15)+(party(s,id)?' Вклад в отряд':' Примерить к отряду'),cls,'Что изменится на известных ярусах при смене состава')
}
const chance=(x:Preview,other?:Preview)=>{
  const change=!other||x.stop?'':other.stop||x.clear>other.clear?'positive':x.clear<other.clear?'negative':''
  const risk=!other||x.stop?'':x.injured<other.injured?'positive':x.injured>other.injured?'negative':''
  return `<div class="try-chance"><b${tip(x.stop||'Успех и риск травмы или пропажи')}>${x.stop?'<span class="negative">Отказ</span>':
    `<span class="${change}">${pct(x.clear)}</span> <span class="${risk}">${pct(x.injured)}</span>`}</b>
    <small>${three(x.job.forecast)}</small></div>`
}
export function rosterChoice(ids:string){
  const [id,target,drop,mode]=ids.split('.')
  return fitting(s,+id,+target,drop?+drop:-1,mode as Order)
}
export function fitPerson(ids:string){
  const pick=rosterChoice(ids)
  const [token,,out]=ids.split('.')
  const id=+token,p=person(s,id)
  const all=houses(s)
  if(!pick)return modal('Изменение состава','Выбор места в отряде',
    note('Временно вывести последнего человека можно в разделе состава через резерв. В полном отряде выберите, кого сменить.')+
    all.filter(x=>!x.members.includes(id)).map(g=>sub(g.name)+(g.members.length<8?
      B('replace:roster.'+id+'.'+g.id,'Добавить в состав','btn soft sm'):
      g.members.map(n=>B('replace:roster.'+id+'.'+g.id+'.'+n,face(n,27)+folk(n).n,'btn soft sm')).join(' '))).join(''),
    B('close','Назад','btn soft'))
  const {g,next,removing,table,old,fresh,order,reason}=pick
  const num=out?+out:-1
  const base=(n:number,j=num,o=order)=>'replace:roster.'+id+'.'+n+'.'+j+'.'+o
  const c=removing?'Оставить в резерве':p.status==='loose'?'Нанять и назначить':p.status==='away'?'Ещё не здесь':'Ввести в отряд'
  const outcome=reason?chip('Только расчёт'):
    B('roster:'+ids,c+(pick.fee?' '+cost(pick.fee,!!pick.visits):''),'btn primary')
  const lead=g.lead!==next.lead?'Теперь ведёт '+folk(next.lead).n+'.':''
  return modal('Проба состава · '+g.name,folk(id).n+(removing?' уходит в резерв':' входит в связку'),
    `${all.length>1?'<div class="row wraps">'+all.map(z=>B(base(z.id,-1),z.name,'btn sm '+(g.id===z.id?'teal':'soft'))).join('')+'</div>':''}
    ${reason?aside(reason+' Расчёт с текущими умениями и состоянием вещей.','warn','info'):''}
    ${split(label('Состав после решения'),chip('Сыгранность '+old+'% → '+fresh+'%',fresh>old?'ok':fresh<old?'risk':''))}
    <div class="row wraps test-troop">${next.members.map(k=>`<span class="row">${face(k,31)}${folk(k).n}${person(s,k).injured?I('aid',13):''}</span>`).join('')}</div>
    ${note(words([lead,pick.thin?'«'+pick.thin+'» лишатся возможности выходить.':'',next.members.some(k=>person(s,k).injured)?'Раненые пока останутся в стане.':'',next.members.length<2?'Для выхода нужен второй человек.':'']))}
    ${!removing?`${sub('Кого вывести в резерв')}
      <div class="row wraps">${g.members.length<8?B(base(g.id,-1),'Никого','btn sm '+(num===-1?'teal':'soft')):''}
      ${g.members.map(k=>B(base(g.id,k),folk(k).n,'btn sm '+(num===k?'teal':'soft'))).join('')}</div>`:''}
    ${sub('Темп для сравнения',chip('Без назначения'))}
    <div class="row wraps">${(['work','light','seek','press'] as Order[]).map(k=>B(base(g.id,num,k),modes[k].name,'btn sm '+(order===k?'teal':'soft'))).join('')}</div>
    ${note('В каждой колонке сначала успех и риск травмы или пропажи. Ниже путь, защита и вынос.')}
    <div class="trylist">
      <div><small>Участок</small><b>Сейчас</b><b>После</b></div>
      ${table.map(({route,before,after})=>`<div class="${g.route===route?'same-road':''}">
        <div><b>${siteName(route)}</b>${g.route===route?'<small>В плане</small>':''}</div>
        ${chance(before)}${chance(after,before)}
        ${after.stop||before.stop?`<small class="colwide">${after.stop?'После · '+after.stop:'Сейчас · '+before.stop}</small>`:''}</div>`).join('')}
    </div>
    ${note('Считаем по сегодняшней карте и выданным вещам. На других участках подход выберет проводник без запасного пути.')}
    ${reason?'':note('Подтверждение меняет только состав. До печати всё можно отменить одним нажатием.')}`,
    B('close','Назад','link')+outcome,'wide')
}
