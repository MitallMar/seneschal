import type { Address, Person, State } from '../sim/types'
import { lit, numberWord, person, shortDate } from '../sim/core'
import { addresses, buyers, byOwner, doors, openHouse, owner, reserveMoney, saleIssue } from '../sim/homes'
import { levels } from '../sim/data'
import { places } from '../sim/shops'
import { s } from './state'
import { aside, B, C, chip, empty, face, h, I, modal, more, note, small, sub, words } from './common'

const ready=(k:Address)=>buyers(s,k).filter(p=>!saleIssue(s,k,p))
const count=(q:State)=>addresses.filter(k=>openHouse(q,k)).length
export const rooftops=(q:State)=>q.homes.length?numberWord(count(q),'обжитой дом','обжитых дома','обжитых домов'):''
export function houseNotice(){
  if(s.end||s.t<3||s.homes.length===4)return ''
  const list=addresses.filter(k=>ready(k).length)
  if(!list.length)return ''
  return B('open:houses',I('home',19)+`<span class="grow"><b>Ключи от своего дома</b>
    <small>Готовы купить · ${list.map(k=>doors[k].name).join(', ')}</small></span>${I('chevron',15)}`,'rowbtn bulletin')
}
export function homeButton(){
  return B('open:houses',I('home',17)+' Частные дома · '+count(s)+' / 4 '+I('arrow',15),'btn soft full')
}
function imageOf(k:Address){
  const n=addresses.indexOf(k)
  return `<span class="cottage-art" role="img" aria-label="${doors[k].name}"><i style="background-position:${n%2*100}% ${Math.floor(n/2)*100}%"></i></span>`
}
function details(k:Address,id?:number){
  const who=owner(s,k),p=who?person(s,who.who):undefined
  const alive=!!openHouse(s,k)
  const possible=ready(k)
  const config=doors[k]
  const line=p?(alive?s.names[p.id]:'Дом пуст · '+s.names[p.id]):s.end?'Не куплен':s.t<3?'Продажа с октября':
    lit(s,'homes')<config.level?'Нужны дворы '+levels[config.level]:s.homes.some(x=>x.turn===s.t)?'Писарь занят':possible.length?'Покупателей · '+possible.length:'Пока нет покупателей'
  return B('open:house.'+k+(id==null?'':'.'+id),`${imageOf(k)}<span class="cottage-copy">
    <strong>${config.name}</strong>
    <span class="row">${p?face(p.id,27):chip(config.price+' мон.')}<b>${line}</b></span>
    <small>${config.benefit}</small></span>`,'cottage-card'+(alive?' settled':''))
}
export function houses(id?:number){
  const p=id!=null&&Number.isInteger(id)?person(s,id):undefined
  return modal('Жилые дворы · '+levels[lit(s,'homes')]+' ступень','Четыре дома на склоне',
    (p?aside('<b>'+s.names[p.id]+' · '+p.money+' мон.</b> После покупки нужно оставить на зиму ещё '+reserveMoney+' мон.','teal','coin'):'')+
    note('Эти дома можно купить у застройщика из личных сбережений. С октября писарь оформляет один дом за декаду. Участок под общую стройку считают отдельно.')+
    `<div class="homes-grid">${addresses.map(k=>details(k,p?.id)).join('')}</div>`+
    more('Как меняется жизнь во дворе',note('Покупатели уже вложились в одно из заведений. Нужна встреча с каждым и настроение от 35. Освобождается койка, за постой на семейном дворе хозяин больше не платит. При отъезде или смерти хозяина помощь соседям прекратится. Дом до зимы остаётся за его семьёй.')+
      note('Свой дом добавляет ещё декаду терпения сверх обычного предела. Если искателя уже зовут на восток, покупка до расчёта удержит его в Устье. Дом не спасёт от тяги к глубине.')),
    small('open:neighbors','Все вкладчики')+B('open:site.homes','Развитие жилья','btn primary'),'wide home-register')
}
const signed=(p:Person)=>s.bid&&!s.bid.result&&s.bid.id===p.id
function choice(k:Address,p:Person){
  const issue=saleIssue(s,k,p),h=doors[k],n=p.money-h.price
  const result=issue||'Останется '+n+' мон. в кошельке.'
  return `<div class="row home-row">
    ${B('open:hero.'+p.id,face(p.id,44),'','О человеке')}
    <div class="grow">${small('open:pocket.'+p.id,s.names[p.id]+' · '+p.money+' мон.')}
     <small>${k==='shutters'?places[p.stake!.site].n+'. ':''}${result}${signed(p)?' Есть предложение с востока.':''}</small></div>
    ${!issue?C('home.'+k+'.'+p.id,I('quill',15)+' Оформить','btn teal sm','Одна встреча. Человек заплатит '+h.price+' мон. из личных средств.') :''}</div>`
}
export function house(k:Address,preferred?:number){
  const d=doors[k],entry=owner(s,k)
  const alive=!!openHouse(s,k),p=entry&&person(s,entry.who)
  const people=buyers(s,k).sort((a,b)=>Number(b.id===preferred)-Number(a.id===preferred))
  const blocked=!p&&(s.t<3||s.end||lit(s,'homes')<d.level||s.homes.some(a=>a.turn===s.t))
  const voice=p?(alive?'«'+d.voice+'»':'Ставни закрыты. Соседи перестали топить печь. До весны у дома не будет другого хозяина.'):
    'За дом платит сам покупатель. Писарь заверит сделку за одну встречу. Жилые дворы получат до 4 опыта.'
  return modal('Частный двор · '+(entry?'Ключи отданы · '+shortDate(entry.turn):'Жильё от '+levels[d.level]+' ступени'),d.name,
    `<div class="home-detail">${imageOf(k)}<div>
      ${p?B('open:hero.'+p.id,face(p.id,42)+'<strong>'+s.names[p.id]+'</strong>'+I('chevron',14),'row'):'<h3>'+d.price+' личных монет</h3>'}
      <p>${voice}</p></div></div>
    ${aside(d.benefit+(p&&k==='shutters'?' '+small('open:site.'+p.stake!.site,places[p.stake!.site].n):''),p&&!alive?'warn':'teal','home')}
    ${p&&entry?
      note('За дом уплачено '+small('open:pocket.'+p.id,d.price+' мон.')+'. '+(alive?'Свой кров даёт ещё десять дней на исполнение запросов. Плата за постой больше не списывается.':'Помощь соседям прекратилась.'))+
      (entry.help.length?sub('Что изменил этот дом')+entry.help.map(q=>note(shortDate(q.turn)+' · '+q.text)).join(''):
        note(alive?'У порога пока только следы хозяев.':'Дом молчит.')):
      blocked?aside(saleIssue(s,k),'','scroll'):h('Претенденты',chip('Нужно '+(d.price+reserveMoney)+' мон.'))+
      note('Пригласите одного вкладчика. После покупки нужно сохранить на зиму '+reserveMoney+' мон. Собственный дом даёт ещё десять дней на исполнение запросов.')+
      (people.map(x=>choice(k,x)).join('')||empty('Пока нет свободных вкладчиков.',small('open:neighbors','Узнать о целях искателей')))}
    ${!p?more('Что даёт собственность',note('Владелец освобождает койку и больше не платит семье за постой. Пришлёт отказ на восточное предложение, если позвали именно его. Согласен лишнюю декаду ждать улучшений. +6 к настроению, жители +3 доверия, старшине 3 опыта.')):''}`,
    small('open:houses','Все четыре дома')+B('open:site.homes','Жилые дворы','btn soft'),'medium')
}
export function ownKey(p:Person){
  const site=byOwner(s,p.id)
  return site?B('open:house.'+site.key,I('home',15)+' '+doors[site.key].name,'btn sm teal'):
    p.stake&&!s.end?small('open:houses.'+p.id,'Купить дом '+I('arrow',15)):''
}
export function housesEnd(){
  if(!s.homes.length)return ''
  const active=count(s)
  return h('Окна на склоне',small('open:houses','Книга покупок'))+
    note(active?words([rooftops(s),'Имена на ключах'])+'. '+addresses.filter(k=>openHouse(s,k)).map(k=>s.names[owner(s,k)!.who]).join(', ')+'.':
      'Ключи разошлись по семьям. На склоне ни одного огня.')+
    note(s.end==='lost'?'Писарь откупщика пересчитал частные дома и прошёл мимо. Они куплены на свои деньги.':'Соседи будут сами следить за дорогой к своим дверям.')
}
