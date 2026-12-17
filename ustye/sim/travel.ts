import { wear } from './keepsake'
import type { Journey, Person, Preview, State, Tale, Team, Trial } from './types'
import { searchLight, activity } from './homes'
import { pocket } from './wallets'
import { fieldDelay, riskOfCall, strain } from './strain'
import { axes, folk, risks, turns } from './data'
import { add3, book, cash, crews, d10, dice, did, effect, freeCash, has, lit, meeting, merit,
  mood, peak, person, pressure, remember, rep, requireThat, spec, spend, stamp, sum, teamLink, party } from './core'
import { batchFees, receipt } from './receipt'
import { actual, completed, demandAt, direction, harmful, leakRisk, preview } from './forecast'
import { annotate, atlas, nextPlaces, reveal, siteName, weather } from './maze'
import { land, leave, memberLink, train } from './people'
import { landRank, bellFree } from './plots'
import { teamwork } from './links'
import { improveCrew, lesson } from './crews'
import { leaveTrace } from './traces'
import { craftLesson, delivered, ferryman, finds } from './finds'
import { explain } from './reasons'
import { batch, itemName, work } from './town'

export function signal(s:State,g:Team,index:number){
  const j=g?.active
  requireThat(j&&j.due===s.t,'Помощь можно послать к выходу дальней группы.')
  const special=j.find&&index>=4?finds[j.find].offers[index-4]:undefined
  requireThat(([0,1,2,3].includes(index)||special)&&!j.aid,'На обратном пути можно послать только одного гонца.')
  const prior=special&&g.type!=='house'?preview(s,g):null
  if(bellFree(s))stamp(s,'firstBell')
  else {
    meeting(s)
    spend(s,special?.price??(index===3?10:6),'help','Навстречу · '+g.name)
  }
  s.stamps['aids'+s.t]=(s.stamps['aids'+s.t]||0)+1
  const value=special?.change||direction(index,index===2&&s.master.ink>=3?4:2)
  const action=special?.label||['Лист обхода','Новая печать','Вторая верёвка','Чистильщики у развилки'][index]
  j.aid=index+1
  j.forecast=add3(j.forecast,value)
  j.bonus.push({why:action,add:value,aid:true})
  if(prior){
    const changed=preview(s,g)
    if(g.type==='free')requireThat(changed.injured<=prior.injured&&changed.risk<=prior.risk,'Вольные не станут повышать риск травмы или пропажи ради просьбы двора.')
    else requireThat(changed.risk<=Math.max(prior.risk,10)&&changed.injured<=Math.max(prior.injured,20),'По договору могут принять риск травмы до 20%, пропажи до 10%.')
  }
  work(s,'office',2)
  merit(s,1,'help')
  book(s,'road','up','Помощь доставят на обратном пути',g.name+' · '+action+'.',teamLink(g))
}
export function rescuePower(s:State,g:Team){
  const r=g.missing
  if(!r)return {base:0,need:0,value:0,deficit:0}
  const a=atlas[r.route]
  const need=4+a.tier+pressure(s).loss
  const helper=person(s,2),squad=party(s,2)
  const lantern=helper.stake&&['hired','camp'].includes(helper.status)&&!helper.injured&&!squad?.active&&!squad?.missing?1:0
  const base=2+searchLight(s)+lantern+ferryman(s)+(has(s,'bert')==='watch'?3:0)+(landRank(s,'tower')?2:0)+Math.floor(lit(s,'office')/2)+2*Number(spec(s,'office',2))+Number(s.routes[r.route].permanent)+
    Number(s.master.ink>=3)*2+Number(lit(s,'clinic')>=1)+effect(s,'search')
  const value=base+r.extra
  return {base,need,value,deficit:need-value}
}
export function rescue(s:State,g:Team,n:number){
  requireThat(g?.missing,'Просрочки нет.')
  requireThat(g.missing.extra===0&&[1,2].includes(n),'Поисковики уже вышли.')
  if(n===2)meeting(s)
  const price=n===1?8:18
  spend(s,price,'help','Дальний поиск · '+g.name)
  s.stamps['aids'+s.t]=(s.stamps['aids'+s.t]||0)+1
  g.missing.extra=n===1?4:10
  book(s,'road','up','На вынос · '+g.name,'Посланы '+(n===1?'местные проводники':'старшие чистильщики с лекарем')+'.',teamLink(g))
}
function hurt(s:State,p:Person,j:Journey,severe=0){
  const help=Number(j.members.includes(11))+Number(spec(s,'clinic'))+Number(j.aid===4)
  p.injured=Math.max(1,2+Number(atlas[j.route].tier>=5)+severe+fieldDelay(s,p.id)-help)
  p.hurt++
  s.wounded++
  stamp(s,'hurt'+p.id)
  remember(s,p,'Травма на выходе из «'+atlas[j.route].name+'». Нужен отдых на '+p.injured+' дек.')
  mood(p,-9)
  work(s,'clinic',2,3)
}
export function bringBack(s:State,g:Team,x=rescuePower(s,g)){
  const r=g.missing
  if(!r)return
  const p=person(s,r.patient)
  const names=g.name+' · '+s.names[p.id]
  if(searchLight(s))activity(s,'lantern',names+' · поиск +2.')
  const route=s.routes[r.route]
  route.rescue=Math.max(0,route.rescue-1)
  g.missing=null
  g.order='rest'
  g.repeat=false
  if(x.deficit>=3&&!peak(s,'clinic')){
    leave(s,p,'Поиск у '+siteName(r.route)+' запоздал. Подняли только пустые носилки.','dead')
    book(s,'road','down',names+' не вернётся','Остальные поднялись вместе с поисковиками. Сил выноса было '+x.value+' из '+x.need+'.','people')
    rep(s,'guild',-6)
  }else{
    p.injured=x.deficit>0?4:1
    p.hurt++
    stamp(s,'hurt'+p.id)
    s.wounded++
    mood(p,x.deficit>0?-15:10)
    const msg=x.deficit>0?'Подняли поздно. Долгое лечение, можно ускорить.':'Нашли вовремя. Одну декаду не пойдёт вниз.'
    remember(s,p,msg)
    book(s,'road',x.deficit>0?'down':'up',names+' на крыльце',msg,teamLink(g))
    rep(s,'free',x.deficit>0?-3:5)
    merit(s,x.deficit>0?1:3,'help')
    work(s,'clinic',3,2)
  }
}

type Refinement = ReturnType<typeof batch>
function totalLoot(s:State,g:Team,j:Journey,result:Trial,risk:number,offer:Refinement){
  const a=atlas[j.route]
  const lost=result.harvest>50&&dice(s,'receipt.'+j.route+'.'+j.team,100)<risk
  const insured=lost&&peak(s,'market')&&!did(s,'insured')
  const missed=lost&&!insured?50:0
  if(insured)stamp(s,'insured')
  const raw=result.harvest-missed
  if(a.tier<=3)s.grain+=raw
  let extra=0,refining=''
  if(offer&&completed(result)&&raw>0){
    extra=offer.value
    refining=offer.label+' · товар +'+extra+' за '+offer.cost+' мон.'
    s.street[offer.site].used++
    work(s,offer.site,2,offer.cost)
    cash(s,-offer.cost,'service','Доводка · '+g.name)
  }
  const gross=raw+extra
  const kept=gross*70/100
  const receipt=gross*4/100
  const toll=gross*20/100
  cash(s,gross*6/100,'take','«'+g.name+'» · '+siteName(j.route),gross)
  const pay=batchFees(s)
  if(gross){
    work(s,'market',1,Math.floor(gross/100))
    if(pay.cart)cash(s,pay.cart,'service','Караван · '+g.name)
    if(pay.master)cash(s,pay.master,'service','Право торга · '+g.name)
    if(pay.lease)cash(s,pay.lease,'service','Аренда места у весов')
  }
  g.gross+=gross
  s.collected+=receipt
  s.toll+=toll
  s.lost+=missed
  const clue=missed?'У весов на 50 меньше ожидаемого. Спросите у переправы. Это след, а не доказательство кражи.':
    insured?'Купец возместил недобор в 50 из своего склада.':''
  if(missed)book(s,'money','down','«'+g.name+'» · недобор',clue,'money')
  if(s.policy==='now'&&gross>0){
    cash(s,-pay.changer,'service','Меняла · '+g.name)
    if(!did(s,'firstPaid'))rep(s,'free',1)
    stamp(s,'firstPaid')
  }
  const split=Math.floor((kept+j.paid+g.pay)/j.members.length)
  g.pay=(kept+j.paid+g.pay)%j.members.length
  for(const id of j.members){
    const p=person(s,id)
    pocket(s,p,split,'loot',s.tales.length)
    if(p.debt&&split>0){
      p.debt--
      if(p.debt===0){
        remember(s,p,'Третья выплата. Расписка у печи сгорела при свидетелях.')
        p.grace=s.t
        book(s,'people','story','Хардек отдал последнюю долю','Впервые он волен решать сам, идти ли с вами дальше.',memberLink(id))
      }
    }
  }
  return {gross,kept,missed,clue,receipt,refining,extra}
}
function worn(s:State,j:Journey,result:Trial){
  const lines:string[]=[]
  for(const id of j.ids){
    const x=s.kit.find(x=>x.id===id)
    if(!x)continue
    const stress=result.danger.code==='rope'&&['case','rope'].includes(x.good)?1:0
    x.left=Math.max(0,x.left-1-stress)
    const title=itemName(x)
    lines.push(title+' · '+(x.left?x.left+' из '+x.max:'израсходовано'))
    if(!x.left)book(s,'town','note',title+' · замена',x.shared?'Израсходована общая вещь отряда «'+s.teams[j.team].name+'». Проверьте складчину.':
      'Вещь израсходована. Отряду «'+s.teams[j.team].name+'» может понадобиться новая.',x.shared?'pool.'+j.team:'stock')
  }
  s.kit=s.kit.filter(x=>x.left>0)
  return lines
}

function fieldwork(s:State,g:Team,j:Journey,result:Trial,patient:number){
  const a=atlas[j.route],ok=completed(result)
  const success=ok?Math.floor(a.tier/2)+2:1
  const scene:string[]=wear(s,j,result)
  const returning=result.kind!=='lost'
  const alarm=riskOfCall(result.danger.code),loads:Tale['strain']=[]
  const rough=result.kind==='wound'||result.kind==='lost'
  const hard=j.order==='press'
  for(const id of j.members){
    const p=person(s,id)
    p.tours++
    if(ok)p.highest=Math.max(p.highest,a.tier)
    const load=strain(s,j,p,a.tier,alarm)
    loads.push(load)
    p.pull=load.pull
    p.fatigue=load.fatigue
    p.condition=Math.max(0,p.condition-1-Number(rough||hard&&a.tier>4))
    if(!returning)continue
    const teacher=j.lead===0&&id===result.trainee&&id!==0
    const extra=lesson(j,id,result.trainee)
    const xp=success+extra+Math.max(0,folk(id).grow-1)+Number(peak(s,'yard',2))+2*Number(teacher)
    const prev=p.level
    train(s,p,xp,'После выхода · '+a.name)
    if(extra)scene.push(s.names[id]+' · ещё '+extra+' оп. с отрядом.')
    if(prev!==p.level)scene.push(s.names[id]+' ↑ '+p.level)
    mood(p,(ok?3:-4)-(hard?2:0))
    if(id===patient&&result.kind==='wound')hurt(s,p,j)
    if(id===result.trainee||ok&&p.highest===a.tier||rough){
      remember(s,p,siteName(j.route)+' · '+result.danger.name+'. '+risks[result.kind]+' · +'+xp+' опыта'+(teacher?' с помощью Радко.':'.'))
    }
  }
  if(returning){
    const tutorial=j.art?.type==='mentor'&&j.art.rank>=3
    teamwork(s,j.members,tutorial?2:1)
    improveCrew(s,g,j.members,ok?a.tier:1)
  }
  if(ok){
    g.progress=Math.max(g.progress,a.tier)
    if(!g.visits.includes(j.route))g.visits.push(j.route)
    rep(s,'free',a.tier>=4?2:1)
    merit(s,a.tier>=4?3:2,'success')
  }else{
    g.failures++
    if(rough)rep(s,'free',-3)
  }
  return {scene,loads}
}

function chart(s:State,g:Team,j:Journey,result:Trial){
  const p=s.routes[j.route],ok=completed(result)
  p.runs++
  p.traced=s.t
  if(result.harvest>0)p.richness=Math.max(0,p.richness-(j.order==='press'?2:1))
  const before=p.permanent
  let message=''
  if(result.kind==='lost'){
    p.rescue++
    return 'На стол не поступило ни груза, ни карты. Нужен поиск.'
  }
  if(ok||j.order==='seek'&&result.kind!=='wound'){
    const trained=j.order==='seek'||result.danger.code==='track'
    annotate(s,j.route,g.name,trained)
    for(const n of nextPlaces(j.route))if(!s.routes[n.id].reveal){
      reveal(s,n.id,'«'+g.name+'» показали проход.')
      message+='Виден путь к месту «'+n.name+'». '
    }
    if(j.order==='seek'){
      for(const n of nextPlaces(j.route))if(!s.routes[n.id].permanent){
        s.routes[n.id].seen=s.t
        s.routes[n.id].witness=g.name
      }
      if(nextPlaces(j.route).length)message+='Проверены подходы ниже. '
    }
    if(!before&&p.permanent)message+='Ориентир вписан чернилами. '
    else message+='Обновили угольные метки. '
  }else if(['fold','hollow','bell'].includes(result.danger.code)){
    p.seen=-1
    message='Запись о повороте зачеркнули. '
  }
  if(j.route>=5)work(s,'lab',2,j.members.length)
  if(weather[result.climate].wet||result.danger.code==='soak')work(s,'loom',2,2)
  work(s,'office',j.order==='seek'?3:1)
  return message.trim()
}

function choosePatient(s:State,j:Journey,result:Trial){
  const n=dice(s,'hurt.'+j.route+'.'+j.team,j.members.length)
  if(result.weak===2&&j.members.includes(3))return 3
  return j.members[n]
}
function describe(s:State,g:Team,j:Journey,r:Trial,patient:number){
  const nn=s.names[patient]
  if(r.kind==='lost')return 'К вечеру у заставы стало тихо. На условный знак никто не ответил.'
  if(r.kind==='wound')return nn+' · травма. Пришлось оставить тяжёлые тюки, освободить руки и идти с носилками.'
  if(r.kind==='loss')return 'Старший свернул к запасной полке. Дорогу вниз не подтвердили. Голову поднять можно, показать почти нечего.'
  if(r.kind==='empty')return 'Выбрались вовремя. На весы класть нечего.'
  if(r.kind==='touch')return r.guarded?'Помощь пришла вовремя. Взяли столько, сколько можно донести без второй ходки.':
    'На двоих остался один тюк. Лишнее сбросили у последней зарубки.'
  if(r.danger.code==='hollow')return 'Яркий свет под вторым порогом ни разу не дрогнул. Искатели выбрали тот, у которого тени качались от дыхания.'
  if(j.route===7)return g.visits.includes(7)?
    'На знакомой двери снова нашли скол. За дверью плещется вода, хотя кто-то вчера клялся, что слышал лес.':
    'На косяке вырезан знак прежней гильдии. Принесли оттиск на мокрой глине. Этот путь теперь можно повторить.'
  if(j.order==='seek')return 'Первым на стол лёг не мешок, а лист со свежей развилкой. Кто пойдёт следом, найдёт дорогу.'
  const lead=s.names[j.lead]
  const lines=[
    '«У входа в сухой нише два огнива. Запиши. Пригодятся ещё». Так и вписали на поле книги.',
    '«Сегодня наши вернулись первыми. У тебя каша хоть готова?» Стукнули по прилавку. Весовщик проснулся.',
    'На полях карты появилась новая засечка. '+lead+' просит оставить здесь место для ещё одной.',
    '«За тюки не ручаюсь. За людей ручаюсь». На лавке у весов расставили пустые кружки.',
    'На последней ступени немного посидели вместе. Слышно было, как кузнец на дворе пробует молотом обод.'
  ]
  return lines[dice(s,'say.'+j.team,lines.length)]
}
function settle(s:State,g:Team,j:Journey,result:Trial,leak:number,offer:Refinement){
  const p=choosePatient(s,j,result)
  const late=result.kind==='lost'
  const narrative=describe(s,g,j,result,p)
  const reasons=explain(s,j,result)
  const given=worn(s,j,result)
  const pay=totalLoot(s,g,j,result,leak,offer)
  const {scene:progress,loads}=fieldwork(s,g,j,result,p)
  const found=delivered(s,j,result)
  if(found?.success){
    merit(s,3,'gear')
    const shop=finds[found.find].workshop
    if(shop&&found.reply===5)work(s,shop,craftLesson)
  }
  const message=chart(s,g,j,result)
  g.active=null
  g.agency=0
  if(!g.repeat)g.order='work'
  if(late){
    g.missing={turn:s.t,route:j.route,trouble:result.danger.name,patient:p,extra:0}
    cash(s,-4,'help','Первый поиск · '+g.name)
    book(s,'road','down',g.name+' · вышел срок','Чистильщики уже у входа. Нужно решить, кого послать следом.',teamLink(g))
  }
  const tone=harmful(result)?'down':completed(result)?'up':'note'
  const shifted=j.savedWeather!==result.climate
  const swap=shifted?weather[j.savedWeather].name+' → '+weather[result.climate].name:''
  if(shifted||result.danger.mod.some(n=>n<0))s.surprises++
  const deficit=result.gap<0?axes[result.weak]+' · не хватило '+(-result.gap)+'.':'Все три условия выполнены.'
  const dest=weather[result.climate]
  const tale:Tale={emblems:j.emblems,quote:j.quote,bounty:j.paid,strain:loads,found,find:j.find,art:j.art,lead:j.lead,via:j.via,trails:j.trails,echo:j.echo,left:leaveTrace(j,result),reasons,team:j.team,turn:s.t,route:j.route,begun:j.turn,result,people:j.members.slice(),
    tools:j.supply,gear:given,weather:dest.name,base:j.forecast,need:demandAt(j,result.climate),bonus:j.bonus,
    demand:[...j.demand,{why:dest.name,add:dest.mod}],...pay,turnBack:deficit,narrative,
    reward:[message,...progress].filter(Boolean).join(' '),swap,approach:j.approach,order:j.order}
  s.tales.push(tale)
  const brief=late?'Опоздали. Ждём известий от поисковиков.':result.danger.name+' · '+deficit+' В план +'+pay.receipt+'.'
  book(s,'road',tone,'«'+g.name+'» · '+siteName(j.route),brief,'tale.'+(s.tales.length-1))
}

export type Dispatch = {g:Team; view:Preview; leak:number; due:boolean; money:number; offer?:Refinement}
export function lineUp(s:State):Dispatch[]{
  let vacant=true
  const offers=(['forge','lab','loom'] as const).map(x=>batch(s,x))
    .filter(x=>x?.active).sort((a,b)=>b!.value-a!.value)
  const rows=crews(s).map(g=>{
    const view=preview(s,g)
    const due=!view.stop&&!view.hold&&view.job.due===s.t
    const offer=vacant&&due&&view.clear?offers.find(x=>x&&x.free>0&&x.at.includes(view.job.route)):undefined
    if(offer)vacant=false
    return {g,view,due,leak:leakRisk(s,view.job),money:0,offer}
  })
  const calc=receipt(s,rows)
  for(const r of rows)r.money=calc.byGroup.get(r.g.id)||0
  return rows
}
export function ledger(s:State,list=lineUp(s)){
  const outgoing=list.filter(r=>!r.g.active&&!r.view.hold&&!r.view.stop)
  const fees=sum(outgoing.map(r=>r.view.job.fee))
  const due=list.filter(r=>r.due)
  const dist=receipt(s,due)
  const {low,high,amount:likely}=dist
  const free=freeCash(s)-fees
  const refused=list.filter(r=>r.view.stop)
  const detained=list.filter(r=>r.g.missing)
  const refund=sum(refused.map(r=>r.g.agency))
  return {outgoing,fees,due,low,high,likely,free,refused,detained,refund,dist}
}
// Every venture departs against the same snapshot. Knowledge earned, promotions and
// purchases at the end of the period must not retroactively change somebody else's risk.
export function runTrips(s:State){
  const list=lineUp(s)
  const {fees}=ledger(s,list)
  requireThat(freeCash(s)>=fees,'Запас на дальние выходы · '+fees+' м. Поменяйте распоряжения или освободите залог.')
  const search=list.map(r=>r.g.missing?rescuePower(s,r.g):undefined)
  const returns=list.map(r=>r.due?actual(s,r.view.job):null)
  for(const [i,row] of list.entries()){
    const {g,view}=row
    const j=view.job
    if(g.missing){bringBack(s,g,search[i]);continue}
    if(view.hold){land(s,g,g.order);continue}
    if(view.stop){
      if(g.agency)cash(s,g.agency,'contract','Возврат премии · '+g.name)
      g.agency=0
      book(s,'road','down',g.name+' · без выхода',view.stop+' Люди остались отдыхать.',teamLink(g))
      land(s,g,'rest')
      continue
    }
    if(!g.active){
      if(j.fee)cash(s,-j.fee,'kit','Дорожные припасы · '+g.name)
      if(j.due>s.t){
        g.active=j
        book(s,'road','story','«'+g.name+'» спустились',siteName(j.route)+'. Ждём '+d10(j.due)+'. '+j.danger,teamLink(g))
        continue
      }
    }
    const result=returns[i]
    if(result)settle(s,g,j,result,row.leak,row.offer)
  }
  // The closing caravan hires a last emergency rescue before settling the season.
  if(s.t===turns-1)for(const g of crews(s))if(g.missing){
    g.missing.extra=10
    cash(s,-18,'help','Зимний вынос · '+g.name)
    bringBack(s,g)
  }
}
