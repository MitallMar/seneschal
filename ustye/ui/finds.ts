import type { Discovery, Journey, Preview, Team, Tale } from '../sim/types'
import { act } from '../sim/game'
import { finds, knowHow, technique } from '../sim/finds'
import { folk } from '../sim/data'
import { preview } from '../sim/forecast'
import { bellFree } from '../sim/plots'
import { siteName, weather } from '../sim/maze'
import { freeCash, meetLeft, shortDate, team } from '../sim/core'
import { s } from './state'
import { B, C, I, aside, bonus, chip, cost, face, label, modal, more, note, pct, small, split, sub } from './common'

export function watchArt(id:Discovery,cls=''){
  const x=finds[id],i=x.plate
  return `<span class="watch-art ${cls}" role="img" aria-label="${x.title}" style="background-position:${i%2*100}% ${Math.floor(i/2)*100}%"></span>`
}
export function messenger(g:Team,board=false){
  const j=g.active
  if(!j?.find||s.end||board&&j.aid)return ''
  const x=finds[j.find]
  const shifted=j.savedWeather!==s.routes[j.route].weather
  const cause=shifted?weather[j.savedWeather].name+' → '+s.routes[j.route].sign:'Донесение · '+g.name
  return B('open:finding.'+g.id,watchArt(j.find,'thumb')+
    `<span class="grow"><b>${x.title}</b><small>${j.aid?'Гонец отправлен':cause+' · сегодня'}</small></span>${I('chevron',14)}`,
    'rowbtn bulletin watch-mail'+(shifted&&!j.aid?' urgent':''))
}
const rating=(p:Preview)=>`<span class="watch-score"><b>Успех ${pct(p.clear)}</b> <span class="${p.injured?'negative':''}">Срыв ${pct(p.injured)}</span> <span${p.risk?' class="negative"':''}>Пропажа ${pct(p.risk)}</span> <span>Груз ${p.worst}–${p.best}</span></span>`
function alternative(g:Team,j:Journey,n:number){
  const k=j.find!
  const a=finds[k],p=a.offers[n]
  const cmd='signal.'+g.id+'.'+(4+n)
  let ratingLine='',blocked=''
  try{
    const next=act(s,cmd)
    ratingLine=rating(preview(next,team(next,g.id)))
  }catch(e){blocked=(e as Error).message}
  const known=n===1&&a.workshop&&technique(s,a.workshop)
  const explain=known?'Приём уже известен. Дополнительный образец даёт только опыт заведению.':
    p.detail+(n===1&&a.workshop?' '+knowHow:'')
  return `<article class="watch-choice">
      ${split('<b>'+p.action+'</b>',chip(bonus(p.change),p.change.some(x=>x<0)?'amber':'ok'))}
      ${note(explain)}
      ${ratingLine||note(blocked)}
      ${C(cmd,p.label+' '+(bellFree(s)?'· бесплатно':cost(p.price,true)),'btn teal sm','Передать единственный ответ на эту декаду',blocked)}
    </article>`
}
export function finding(group:number){
  const g=team(s,group),j=g.active
  if(!j||!j.find)return modal('Донесения','Срок ответа прошёл',note('Ищите рассказ группы в летописи.'),B('go:history','Летопись','btn soft'))
  const a=finds[j.find],before=preview(s,g)
  const shift=j.savedWeather!==s.routes[j.route].weather
  const answer=j.aid?j.bonus.find(x=>x.aid)?.why||'Помощь отправлена':''
  return modal('«'+g.name+'» · '+siteName(j.route)+' · '+shortDate(j.due),a.title,
    `<div class="watch-intro">${watchArt(j.find)}
      <div>${split(face(j.lead,38),label('Подпись · '+folk(j.lead).n))}
        <p>${a.message}</p>
        ${shift?note('Сдвиг · '+weather[j.savedWeather].name+' → '+s.routes[j.route].sign):''}
      </div></div>
      ${sub(answer?'Уже передали · '+answer:'Если не менять поручение',small('open:odds.'+g.id,'Расчёт исходов'))}
      ${rating(before)}
      ${j.aid?aside('Один гонец на отряд. Ответ уже учтён в прогнозе.','teal','check'):
        `${note(a.pass+' Вместо ответа можно послать обычную помощь. В срыв входят травмы и пропажи.')}
         ${split(label('Один гонец на отряд'),chip(bellFree(s)?'Сегодня за счёт дозора':freeCash(s)+' мон. · встреч '+meetLeft(s)))}
         <div class="watch-grid">${alternative(g,j,0)}${alternative(g,j,1)}</div>`}
      ${a.workshop?small('open:site.'+a.workshop,'Мастерская · '+a.technique+' '+I('arrow',14)):''}
      ${j.find==='islet'?note('Другая поисковая группа идёт с восточного склона. При неудаче они продолжат путь.'):''}`,
    B('close',j.aid?'Закрыть':'Оставить пока','link')+
      B('plan:'+g.id,j.aid?'К отряду':'Обычная помощь '+I('arrow',15),'btn soft'),'wide')
}
export function artifact(t:Tale){
  if(!t.find)return ''
  const a=finds[t.find]
  const result=t.found
  const body=`<div class="watch-intro">${watchArt(t.find)}
    <div>${label(a.title)}
      <p>${result?result.text:a.pass}</p>
      ${result?.success&&result.reply===5&&a.workshop?small('open:site.'+a.workshop,a.technique+' '+I('arrow',15)):''}
    </div></div>`
  return result?body:more('Что осталось внизу · '+a.title,body)
}
