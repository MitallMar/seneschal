import type { Good, Relic, Team } from '../sim/types'
import { gear, idle, team } from '../sim/core'
import { spendNote } from './insight'
import { purchaseLink } from './pool'
import { siteName } from '../sim/maze'
import { parts } from '../sim/data'
import { craftBoost, craftSign, sell, places, wares, qualityName } from '../sim/shops'
import { bonusFor, fits, supply, vacancy } from '../sim/town'
import { preview } from '../sim/forecast'
import { B, C, I, IB, aside, bar, bonus, chip, cost, empty, h, item, more, note, optionsOf,
  rnk, small, split, sub, tip, words } from './common'
import { chooseTeam, chancePanel, draftPending, proposed } from './route'
import { s, ui, selected } from './state'
import { siteList, streetStatus } from './town'

const target=(g?:Team)=>g&&g.type!=='free'&&idle(g)?g:undefined
const kitTitle=(x:Relic)=>`<span class="relic-title"><b>${wares[x.good].n}</b> ${rnk(x.quality)}
  <small>${bonus(bonusFor(x))} · ${x.left} из ${x.max} вых.</small></span>`
const edge=(good:Good,quality:number)=>quality>=3?craftSign[good].label+' · '+bonus(craftBoost(good,quality))+'. '+craftSign[good].why:''
const itemTip=(x:Relic)=>words([x.shared&&'Куплено вскладчину',x.source,qualityName[x.quality]+' качество',wares[x.good].detail,edge(x.good,x.quality)])

export function kitPanel(g:Team){
  const k=gear(s,g)
  if(g.type==='free')return (k.length?`<div class="row shop-product">${item(k[0].good,44)}${kitTitle(k[0])}</div>`:
    aside('Вольные ходят со своими вещами. Для снабжения от имени гильдии нужен сезонный договор.','teal','bag'))+purchaseLink(g)
  return `${sub('Оснастка · '+k.length+' / 3',ui.screen==='store'?small('open:fit.'+g.id,'Сравнить '+I('arrow',14)):small('stock:'+g.id,'Все вещи '+I('arrow',14)))}
    <div class="pack-slots">${[0,1,2].map(n=>{
      const x=k[n]
      return x?`<div class="packed"${tip(itemTip(x))}>${item(x.good,42)}${kitTitle(x)}
        ${idle(g)&&!s.end&&!x.shared?IB('do:equip.'+x.id+'.store','close','Вернуть в кладовую','',16):''}</div>`:
        B('stock:'+g.id,I('plus',18)+' Свободно','slot-empty')
    }).join('')}</div>${purchaseLink(g)}`
}
function storageLine(x:Relic,g?:Team){
  const user=target(g),owner=x.owner==null?null:team(s,x.owner)
  const issue=user?fits(s,user,x.good,x.id):'Выберите свой отряд или группу на договоре во дворе.'
  const busy=owner&&!idle(owner)
  return `<div class="stored row">
    <span${tip(itemTip(x))}>${item(x.good,46)}</span>
    <div class="grow">${kitTitle(x)}
      ${bar(x.left,x.max,x.left===1?'danger-bar':'')}
      <small>${words([owner?.name,busy&&'внизу',x.source])}</small></div>
    ${x.shared?small('open:pool.'+x.owner,'Складчина'):''}
    ${!x.shared&&!s.end&&!busy&&user&&user.id!==x.owner?C('equip.'+x.id+'.'+user.id,owner?'Передать':'Выдать','btn sm soft','Отряд «'+user.name+'» · '+bonus(bonusFor(x)),issue):''}
    ${owner&&!busy&&!s.end&&!x.shared?IB('do:equip.'+x.id+'.store','box','Вернуть в кладовую'):''}</div>`
}
function goodCard(k:Good,g?:Team){
  const user=target(g),p=wares[k],x=supply(s,k),place=places[parts[k]]
  const issue=user?fits(s,user,k):''
  const stock=s.kit.filter(a=>a.owner===null&&a.good===k&&a.left>0&&!a.shared)
  const issued=s.kit.find(a=>a.owner===g?.id&&a.good===k&&a.left>0)
  const value=bonusFor({...x,good:k})
  return `<article class="paper product">
    <div class="row">${item(k,66)}<div class="grow"><h4>${p.n}</h4>
    <div class="row wraps">${rnk(x.quality)} <b>${bonus(value)}</b> <small>${x.max} вых.</small></div>
    ${small('open:site.'+x.site,x.home?place.n+' · '+vacancy(s,x.site)+' своб.':'Привоз · открыть местную '+(x.site==='lab'?'лавку':'портняжную'))}</div></div>
    ${x.lesson?chip(x.lesson,'ok'):''}${note(p.detail)}${x.quality>=3?aside(edge(k,x.quality),'teal','spark'):''}
    ${issued?note('Уже выдано · '+qualityName[issued.quality]+' · осталось '+issued.left+' из '+issued.max):''}
    ${stock.length?`<div class="stock-offer"><b>В кладовой · ${stock.length} шт.</b>
      ${stock.map(a=>`<div><small>${qualityName[a.quality]} ${rnk(a.quality)} · ${a.left} из ${a.max} вых. · ${bonus(bonusFor(a))}</small>
      ${user&&!s.end?C('equip.'+a.id+'.'+user.id,'Выдать бесплатно · '+user.name,'btn teal sm full','',fits(s,user,k,a.id)):''}</div>`).join('')}
      <small>Новый заказ · ${qualityName[x.quality]} · ${x.max} вых. · ${x.price} мон.</small></div>`:''}
    ${!s.end?(x.reason?note(x.reason+(stock.length?' Запас можно выдать без заказа.':'')):spendNote(x.price)):''}
    <div class="row wrap-actions">
      ${user&&!s.end?C('buy.'+k+'.'+user.id,'Купить '+cost(x.price),'btn teal sm grow','Сразу выдать · '+user.name,x.reason||issue):''}
      ${s.end?note('Цена · '+x.price+' мон.'):C('buy.'+k+'.store','На склад '+cost(x.price),'btn soft sm grow','Купить в кладовую',x.reason)}
    </div></article>`
}
function supplyScreen(){
  const g=selected()
  const stock=s.kit.filter(x=>x.owner===null),others=s.kit.filter(x=>x.owner!=null&&x.owner!==g?.id)
  const user=target(g)
  const current=g&&idle(g)&&g.type!=='free'?preview(s,proposed(g)):null
  return `<div class="supply-grid">
    <div>
      ${chooseTeam()}
      <div class="paper current-kit">
      ${g?kitPanel(g):note('Сначала наберите отряд.')}
      ${g&&current&&!current.hold?`<div class="kit-preview">
      ${split('<b>'+(draftPending()?'Черновик · ':'На выходе · ')+siteName(current.job.route)+'</b>',small('plan:'+g.id,'К маршруту '+I('arrow',14)))}
        ${chancePanel(current,'odds.try',true)}</div>`:''}</div>
      ${h('Заказать у мастеров',small('shelf:sites','Все заведения'))}
      <div class="goods-grid">${sell.map(k=>goodCard(k,g)).join('')}</div>
      ${note('За местные заказы растёт опыт. Привоз дороже и служит меньше. Из-за реки привозят одну вещь за декаду.')}
    </div>
    <aside class="paper stockroom">
      ${h('Кладовая',chip(stock.length+' шт.'))}
      ${user?note('Бесплатная выдача · '+user.name):note('Выберите отряд на договоре, чтобы выдавать вещи.')}
      ${stock.map(x=>storageLine(x,g)).join('')||empty('На полках пусто.')}
      ${others.length?more('У других отрядов · '+others.length,others.map(x=>storageLine(x,g)).join('')):''}
      ${more('Как работает качество',note('Чётные ступени усиливают основной бонус. На III и V вещи служат дольше и получают особое свойство на случай определённых помех. Улучшение влияет на новые вещи. Срок уменьшается за каждый выход, два одинаковых предмета взять нельзя.')+
        note('Крючья дополнительно смягчают опасный срыв выноса. Чехлы защищают от воды. Печать и настой помогают снять тягу.'))}
      ${aside('Личные доспехи заказывают в карточке искателя.','teal','shield')}
      ${B('go:teams','Открыть отряды '+I('arrow',16),'btn soft full')}
    </aside>
    </div>`
}
export function supplyPage(){
  const sites=ui.shelf==='sites'
  return `<div class="split page-title"><h2>Снабжение</h2>${optionsOf([['shelf:goods','Оснастка'],['shelf:sites','Заведения']],'shelf:'+ui.shelf)}</div>
  ${sites?streetStatus()+siteList():supplyScreen()}`
}
