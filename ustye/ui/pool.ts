import type { Good, PooledOrder, Team } from '../sim/types'
import { act } from '../sim/game'
import { idle, gear, shortDate, team } from '../sim/core'
import { levels, parts, tenure } from '../sim/data'
import { places, wares } from '../sim/shops'
import { bonusFor, vacancy } from '../sim/town'
import { preview } from '../sim/forecast'
import { poolAt, poolOptions, quotePool, sharedKit, walletFloor } from '../sim/pool'
import { s } from './state'
import { B, C, I, aside, bonus, chip, face, h, item, modal, more, note, pct, rnk,
  small, split, sub, words } from './common'

export function purchaseLink(g:Team){
  const pool=poolAt(s,g)
  if(!pool&&(s.end||!g.gross))return ''
  const x=sharedKit(s,g)
  return B('open:pool.'+g.id,I('coin',17)+' '+(pool?
    words(['Складчина',wares[pool.good].n,pool.paused?'пауза':x?'ещё '+x.left+' вых.':'ждут замены']):
    'Купить вскладчину · за деньги отряда')+I('chevron',14),'btn soft sm full')
}
function contributions(fees:PooledOrder['history'][number]['fees']){
  return fees.map(x=>B('open:hero.'+x.id,`${face(x.id,32)}<b class="grow">${s.names[x.id]}</b>
      <span>${x.left+x.paid} − ${x.paid} = <b>${x.left}</b> мон.</span>${I('chevron',15)}`,'rowbtn')).join('')
}
function counter(g:Team,good:Good){
  const {site,price,quality,max,fees,issue,home}=quotePool(s,g,good)
  const show=home?words([levels[quality],bonus(bonusFor({quality,good})),max+' вых.',price+' мон. от отряда']):'На переправе складчин не принимают'
  const maker=small('open:site.'+site,places[site].n+(home?' · свободно '+vacancy(s,site):' · открыть'))
  let effect=''
  if(!issue&&!['rest','train'].includes(g.order)){
    const after=act(s,'pool.'+g.id+'.'+good),a=preview(s,g),b=preview(after,team(after,g.id))
    const chance=(p:typeof a)=>p.stop?'отказ':pct(p.clear)+' / '+pct(p.injured)
    effect=split('Успех / срыв на текущем выходе','<b>'+chance(a)+' → '+chance(b)+'</b>')
  }
  return `<div class="row shop-product">${item(good,70)}<div class="grow"><h3>${wares[good].n}</h3>
    <p>${show}</p>${maker}</div></div>
    ${note(wares[good].detail)}
    ${issue?aside(issue,'warn','caution'):aside(effect+note('Касса двора не меняется. Заказ займёт одно место у мастера.'),'teal')}
    ${fees.length&&home?sub('Доли',chip(price+' мон.'))+contributions(fees):''}`
}
const rules=()=>more('Как делят расходы',note('Платят здоровые участники с опытом выхода, настроением от 30 и без расписки. Должно согласиться хотя бы двое. Делят поровну, остаток берут с самых богатых. После уплаты у каждого остаётся не меньше '+walletFloor+' мон. Эти деньги могут понадобиться для жилья, починки или собственного вклада в стан.')+
  note('Сначала обслуживают отряд, договорившийся раньше. Если мест у мастера, денег у людей или места в связке нет, мастер повторит попытку в следующей декаде. Занятую смену нельзя использовать для доводки и других заказов. Вещи за взносы уходят вместе с отрядом.'))
function running(g:Team,p:PooledOrder){
  const site=parts[p.good],x=sharedKit(s,g)
  const total=p.history.reduce((a,b)=>a+b.price,0)
  const ahead=s.pools.filter(a=>parts[a.good]===site&&!a.paused&&!team(s,a.team).gone)
  const place=ahead.indexOf(p)+1
  const next=quotePool(s,g,p.good,true)
  const info=g.gone?'Отряд ушёл. Гильдия не забирает вещи, оплаченные людьми.':s.end?'Осенний счёт закрыт.':
    p.paused?'Новые заказы приостановлены.':x?'Мастер сам примет новый заказ утром после износа.':
    next.issue?'Замена отложена. '+next.issue:'Замену смогут заказать в начале следующей декады.'
  return `<div class="row shop-product">${item(p.good,72)}<div class="grow"><h3>${wares[p.good].n} ${x?rnk(x.quality):''}</h3>
    <p>${x?bonus(bonusFor(x))+' · ещё '+x.left+' из '+x.max+' вых.':'Сейчас нет на руках'}</p>
    ${small('open:site.'+site,places[site].n+(place?' · очередь '+place+' из '+ahead.length:''))}</div></div>
    ${aside(info+(s.end||g.gone||p.paused?'':' Учитывают текущий класс мастерской и цену.'),x?'teal':'','bag')}
    ${h('Внесли сами',chip(total+' мон.'))}
    ${p.history.slice().reverse().map((row,i)=>{
      const title=shortDate(row.turn)+' · '+levels[row.quality]+' · '+row.life+' вых. · '+row.price+' мон.'
      return i?more(title,contributions(row.fees)):sub(title)+contributions(row.fees)
    }).join('')}
    ${rules()}`
}
export function sharedOrders(id:number,choice?:string){
  const g=team(s,id),p=poolAt(s,g),picks=poolOptions(g)
  const title=tenure[g.type]+' · '+g.name
  if(p)return modal(title,'Складчина',running(g,p),
    !s.end&&!g.gone?C('pause.'+id,p.paused?'Возобновить со следующей декады':'Приостановить замену','btn soft')+B('close','Закрыть','btn primary'):
      B('close','Закрыть','btn soft'),'medium')
  const good=picks.find(x=>x===choice)||picks.find(x=>!quotePool(s,g,x).issue)||
    picks.find(x=>!gear(s,g).some(k=>k.good===x)&&s.street[parts[x]].level)||picks[0]
  const bid=quotePool(s,g,good)
  const who=g.type==='house'?'Выбираете вы.':g.type==='guest'?'Старший предлагает на выбор две вещи.':'Вольные сами выбрали, что им нужно.'
  return modal(title,'Вещь на весь отряд',
    `<p>${who} Один вид оснастки до зимы. Заказ сейчас, замена за счёт людей утром после износа. Вещь останется у отряда.</p>
    ${picks.length>1?`<div class="row wraps">${picks.map(a=>B('replace:pool.'+id+'.'+a,wares[a].n,'btn sm '+(good===a?'teal':'soft'))).join('')}</div>`:''}
    ${counter(g,good)}
    ${rules()}`,
    (idle(g)&&g.type!=='free'?small('stock:'+id,'В кладовую'):small('team:'+id,'К отряду'))+
    (s.end?'':C('pool.'+id+'.'+good,I('quill',16)+' Договориться · 1 встреча','btn primary','Один постоянный заказ на отряд.',bid.issue)),'medium')
}
