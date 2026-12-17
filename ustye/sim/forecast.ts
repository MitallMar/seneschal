import type { Axis, Danger, Journey, Line, Order, Person, Preview, PriceNote, State, Team, Three, Trial } from './types'
import { folk, levels, modes, turns } from './data'
import { activeFolk, add3, crews, dice, diff3, effect, gear, harmony, has,
  peak, person, sum } from './core'
import { carried, personalHelp } from './keepsake'
import { rewarded, refusing } from './vows'
import { crowdedPair } from './strain'
import { roots } from './heritage'
import { findOption } from './finds'
import { landRank, wagonValue } from './plots'
import { atlas, drawWeather, canMove, deckFor, fresh, junction, tide, waitTime, weather } from './maze'
import { threadLines } from './links'
import { addLoad, method, protect } from './crews'
import { lureLimit } from './people'
import { bonusFor } from './town'
import { echoOf, recovered, traceFor, traceLabel, trailBenefit } from './traces'
import { craftBoost, craftSign, wares } from './shops'

export const direction = (index:number,n:number):Three=>[index===0?n:0,index===1?n:0,index===2?n:0]
const adj=(n:number)=>Math.round(n/50)*50
export const quality = (p:Person)=>p.condition===0?0:Math.max(1,p.craft-(p.condition===1?1:0))
export function numbers(s:State,g:Team,ids:number[],route:number,order:Order){
  const crew=ids.map(id=>person(s,id)),size=crew.length
  const lines:Line[]=[]
  const total:Three=[0,0,0]
  const give=(why:string,x:number,y:number,z:number)=>{
    if(!x&&!y&&!z)return
    lines.push({why,add:[x,y,z]})
    total[0]+=x;total[1]+=y;total[2]+=z
  }
  const scores = (fn:(p:Person)=>number)=>crew.map(p=>({p,n:fn(p)})).sort((a,b)=>b.n-a.n)
  const way=scores(p=>p.skill[0]),keep=scores(p=>p.skill[1]),out=scores(p=>Math.floor((p.power+p.skill[2]+1)/2))
  for(const [i,group] of [way,keep,out].entries()){
    const top=group[0],partner=group[1]
    if(top)give(s.names[top.p.id]+' · '+['ведёт','защищает','поднимает'][i],...direction(i,top.n))
    if(partner)give(s.names[partner.p.id]+' · помощь',...direction(i,Math.floor(partner.n/3)))
  }
  const lead=ids.includes(g.lead)?g.lead:ids[0]
  const skill=person(s,lead)?.level||1
  const average=size?sum(crew.map(quality))/size:0
  const kit=Math.floor((average+.25)/2)
  give('Личное снаряжение',0,kit,0)
  give('Сила связки',0,size>=6?1:0,size>=5?1:0)
  if(size>6)give('Длинная колонна',-1,0,0)
  const h=harmony(s,ids)
  if(h>=75)give('Сработались · '+h+'%',1,1,1)
  else if(h>=35)give('Общие сигналы · '+h+'%',0,0,1)
  else if(size>1)give('Мало общих выходов',0,0,-1)
  if(size&&kit===0&&crew.some(p=>p.condition===0))give('Изношенные доспехи',0,-1,0)
  const tired=size?Math.floor(sum(crew.map(p=>p.fatigue))/(2.5*size)):0
  give('Накопленная усталость',-tired,-tired,-tired)
  if(crew.some(p=>p.mood<26))give('Разлад в отряде',-1,0,-1)
  const a=atlas[route],p=s.routes[route]
  if(roots[lead]?.kind==='issar'&&s.t>0&&p.since===s.t)give(s.names[lead]+' · чует сдвиг',1,0,0)
  if(a.tier<=4&&p.weather==='mist'&&ids.some(id=>roots[id].kind==='gnome'))give('Гномы · сухая смена',0,1,0)
  if(order==='seek'&&[2,6].includes(route)&&ids.some(id=>roots[id].kind==='forest'))give('Сайвэ · след в зарослях',1,0,0)
  const [stone,leaf]=crowdedPair(s,ids)
  if(leaf!=null&&!gear(s,g).some(x=>x.good==='cloak'))give(s.names[stone]+' и '+s.names[leaf]+' · слишком близко',0,-1,0)
  if(lead===4&&a.tier>=4)give('Дирр выбирает ход',1,0,0)
  if(skill>=4)give('Опыт старшего',0,1,0)
  for(const x of threadLines(s,ids,order,a.tier,p.weather,!!weather[p.weather].wet))give(x.why,...x.add)
  for(const x of rewarded(s,ids))give(s.names[x.who]+' · держит слово',...direction(x.axis,1))
  if(ids.includes(1)&&g.visits.includes(route))give('Кирра узнаёт место',1,0,0)
  if(ids.includes(2)&&has(s,'milen')==='school')give('Урок столичной школы',0,1,0)
  if(ids.includes(10)&&weather[p.weather].wet)give(s.names[10]+' знает воду',0,0,1)
  if(ids.includes(12)&&p.weather==='crack')give('Ормак держит осыпь',0,1,1)
  if(ids.includes(17)&&p.permanent)give(s.names[17]+' читает свод',1,0,0)
  if(ids.includes(19)&&p.weather==='mist')give(s.names[19]+' знает спору',0,1,0)
  if(ids.includes(24)&&a.parent.length>=2)give(s.names[24]+' проверяет узлы',0,0,1)
  if(ids.includes(25)&&order==='press')give(s.names[25]+' · тяжёлый панцирь',0,1,0)
  if(ids.includes(27)&&p.permanent)give(s.names[27]+' читает надписи',1,0,0)
  if(weather[p.weather].wet){
    if(ids.includes(28))give(s.names[28]+' следит за уровнем воды',1,0,0)
    if(ids.includes(29))give(s.names[29]+' идёт по дну',0,0,1)
    if(ids.includes(30))give(s.names[30]+' проверяет воздух',0,1,0)
  }
  if(peak(s,'lab',2)&&p.weather==='mist')give('Книга составов',0,1,0)
  if(landRank(s,'tower')===3&&a.tier>=4)give('Перила дозорных',0,0,1)
  if(peak(s,'office')&&p.permanent)give('Школа проводников',1,0,0)
  if(s.master.talent==='pilot'&&a.tier>=4&&g.type!=='free')give('Нижний ход',0,1,1)
  for(const item of gear(s,g)){
    give(wares[item.good].n+' '+levels[item.quality],...bonusFor(item))
    lines.at(-1)!.item=item.good
  }
  give(modes[order].name,...modes[order].mod)
  return {lines,total,lead}
}

export const capacity=(s:State)=>3200+(landRank(s,'pier')?1800:0)
export const outsideDemand = (s:State)=>Math.max(0,capacity(s)-s.grain)
export function quote(s:State,route:number,order:Order,ids:number[],others:number):PriceNote{
  const a=atlas[route],path=s.routes[route]
  const stretch=[.40,.60,.80,1][path.richness]
  const crowd=1/(1+others*.44)
  const plain=a.tier<=3&&outsideDemand(s)<=0
  const size=ids.length>=6?1.12:ids.length<=2&&a.tier>3?.8:1
  const mooring=a.tier<=3?Math.max(0,landRank(s,'pier')-1)*50:0
  const scout=ids.includes(13)&&order==='seek'?50:0
  const bonus=effect(s,'buyer')&&a.tier>=4?50:0
  const ore=effect(s,'ironprice')&&[3,5].includes(route)?100:0
  const tempo=modes[order].loot,demand=plain?.5:1
  const basic=(rich=stretch,shared=crowd,market=demand)=>adj(a.price*rich*shared*size*tempo/100*market)
  const total=(n:number)=>Math.max(50,n+scout+bonus+ore+mooring)
  const base=basic(),claim=total(base)
  return {starting:a.price,richness:stretch,others,size,demand,tempo,scout,bonus,ore,mooring,basic:base,claim,
    alone:others?total(basic(stretch,1)):claim,
    full:stretch===1?claim:total(basic(1)),
    unsold:plain?total(basic(stretch,crowd,1)):claim}
}
export function price(s:State,route:number,order:Order,ids:number[],others:number){
  return quote(s,route,order,ids,others).claim
}
export function supplyCost(s:State,g:Team){
  if(g.active||g.missing||g.type==='free'||['rest','train'].includes(g.order))return 0
  const n=atlas[g.route].tier
  return (n<4?0:n===4?1:n===5?3:5)+(g.backup&&n>=5&&landRank(s,'tower')<2?3:0)
}
export function makeJob(s:State,g:Team,others=0):Journey{
  const path=s.routes[g.route],a=atlas[g.route]
  const people=activeFolk(s,g).map(p=>p.id)
  const stats=numbers(s,g,people,g.route,g.order)
  const n=g.route,cart=gear(s,g)
  const ready=fresh(s,path)
  const demand:Line[]=[{why:'Сам ярус',add:[...a.need]}]
  const bonus=[...stats.lines]
  const give=(why:string,x:number,y:number,z:number)=>{
    if(!x&&!y&&!z)return
    bonus.push({why,add:[x,y,z]})
    stats.total=add3(stats.total,[x,y,z])
  }
  if(ready)give('Свежий лист',1+Number(s.master.ink>0)+Number(s.master.ink>3),0,0)
  else if(path.permanent)give('Чернильный ориентир',1,0,0)
  else if(a.tier>=3)demand.push({why:'Непроверенный поворот',add:[1,0,0]})
  if(path.rescue>0)demand.push({why:'Брошенный груз в лазе',add:[0,0,1]})
  if(effect(s,'lines')&&a.tier>=3)give('Перила у воды',0,0,1)
  if(effect(s,'blessing')&&a.tier>=4)give('Серебряная печать',0,1,0)
  if(effect(s,'ferry')&&a.tier<=4)give('Дежурный у подъёма',0,0,1)
  if(effect(s,'quiet')&&path.permanent)give('Сигналы хранителя',1,0,0)
  if(people.some(id=>person(s,id).pull>=5))demand.push({why:'Голоса внизу',add:[0,1,0]})
  const ways=junction(s,n,people.length).filter(x=>!x.closed).sort((a,b)=>b.safety-a.safety)
  const via=ways.find(x=>x.id===g.via)||ways[0]
  if(via){
    demand.push({why:via.label,add:via.extra})
    give('Известный проход · '+atlas[via.id].name,Math.min(via.bonus,1),0,Number(via.bonus>=2))
    if(via.turns&&!g.backup)demand.push({why:'Перемычка закроется на выходе',add:[1,0,2]})
  }
  if(g.backup&&a.tier>=5&&g.type!=='free'){
    give('Запасной путь',0,0,1)
    if(has(s,'bert')==='watch')give('Бертил готовит отход',0,1,0)
  }
  const due=s.t+waitTime(n)-1
  const changing=due>s.t&&canMove(s,path,due)
  const tower=landRank(s,'tower')
  const signs=changing?tower?[drawWeather(s,path,due)]:a.weather.filter(w=>w!==path.weather):[path.weather]
  const base=demand.reduce((acc,x)=>add3(acc,x.add),[0,0,0] as Three)
  const trails=traceFor(s,n,via?.id??-1)
  const echo=echoOf(s,n,stats.lead??g.lead,via?.id??-1)
  const value=quote(s,n,g.order,people,others)
  return {emblems:carried(s,people),quote:value,art:method(g,people),trails,echo,team:g.id,members:people,lead:stats.lead??g.lead,ids:cart.map(x=>x.id),turn:s.t,due,route:n,order:g.order,
    paid:g.agency,forecast:stats.total,bonus,need:base,demand,claim:value.claim,caution:others,
    detail:ready?'fresh':path.permanent?'ink':'rumour',supply:cart.map(x=>x.good),materials:Object.fromEntries(cart.map(x=>[x.good,x.quality])),method:g.type,aid:0,savedWeather:path.weather,
    via:via?.id??-1,approach:via?via.label+' · '+via.state+(g.backup&&a.tier>=5?' · оставлен запасной путь':''):'',
    signs,danger:changing?tower?'По удару колокола · '+weather[signs[0]].name:'В пути ожидается сдвиг':'',base:a.price,fee:supplyCost(s,g)}
}
export const demandAt = (j:Journey,climate:string)=>add3(j.need,weather[climate].mod)
export const seasonSigns = (s:State,j:Journey)=>s.t>=j.due&&j.turn!==s.t?[s.routes[j.route].weather]:j.signs
export function deck(s:State,j:Journey,climate:string){
  const cards=deckFor(j.route,climate,j.detail!=='rumour',tide(s,j.due)==='rush')
  if(j.echo)cards[1]=cards[9]=j.echo.card
  return cards
}

export function trial(s:State,j:Journey,danger:Danger,climate:string):Trial{
  const boosts:Line[]=[]
  let ready=add3(j.forecast,danger.mod)
  for(const good of j.supply){
    const level=j.materials[good]||1
    if(level<3||!craftSign[good].match.includes(danger.code))continue
    const add=craftBoost(good,level)
    boosts.push({why:craftSign[good].label,add,item:good})
    ready=add3(ready,add)
  }
  for(const fitted of personalHelp(s,j,danger,climate)){
    boosts.push(fitted)
    ready=add3(ready,fitted.add)
  }
  for(const trail of j.trails){
    const help=trailBenefit(j,trail,danger)
    if(!help)continue
    const add=direction(help.axis,help.n)
    boosts.push({why:traceLabel[trail.code]+' · '+atlas[trail.route].name,add,trace:trail.route})
    ready=add3(ready,add)
  }
  const before=diff3(ready,demandAt(j,climate))
  const bonus=protect(j.art,Math.min(...before))
  if(bonus){
    const add=direction(before.indexOf(Math.min(...before)),bonus)
    ready=add3(ready,add)
    boosts.push({why:'Перехват',add,tactic:true})
  }
  const diff=diff3(ready,demandAt(j,climate))
  const gap=Math.min(...diff)
  const weak=diff.indexOf(gap) as Axis
  let harvest=j.claim+danger.loot
  const wetCase=j.supply.includes('case')&&(weather[climate].wet||['surge','flood','soak'].includes(danger.code))
  if(wetCase)harvest+=50
  const burden=j.order==='press'?1:0
  const guarded=gap<0&&(j.aid===4||j.members.includes(11)&&gap===-3||weak===2&&j.supply.includes('rope')&&gap===-3)
  const margin=gap+Number(guarded)
  let kind:Trial['kind']='safe'
  if(gap<0){
    if(margin>=-1){kind='touch';harvest=Math.max(50,adj(harvest*.72))}
    else if(margin===-2&&burden===0){kind='loss';harvest=Math.max(0,adj(harvest*.36))}
    else if(margin-burden>=-3||j.route<=1||j.aid===4){kind='wound';harvest=Math.max(0,adj(harvest*.24))}
    else {kind='lost';harvest=0}
  }
  if(harvest<=0&&kind==='safe')kind='empty'
  const salvage=kind==='safe'||kind==='touch'?recovered(j):0
  const extraLoad=kind==='safe'?addLoad(j):0
  const recovery=kind==='safe'||kind==='touch'?findOption(j)?.cargo||0:0
  const wagons=kind==='safe'?wagonValue(s,j.route):0
  harvest+=salvage+extraLoad+recovery+wagons
  const trainee=j.members.reduce((a,id)=>a<0||person(s,a).level>person(s,id).level?id:a,-1)
  return {boosts,salvage,extraLoad,recovery,wagons,kind,danger,climate,diff,gap,weak,harvest:Math.max(0,harvest),trainee,guarded,gain:wetCase?50:0}
}
export const completed = (o:Trial)=>['safe','touch'].includes(o.kind)
export const harmful = (o:Trial)=>['lost','wound'].includes(o.kind)
export function allTrials(s:State,job:Journey):Trial[]{
  return seasonSigns(s,job).flatMap(w=>deck(s,job,w).map(d=>trial(s,job,d,w)))
}
export function actual(s:State,j:Journey){
  const w=s.routes[j.route].weather,arr=deck(s,j,w)
  return trial(s,j,arr[dice(s,'road.'+j.route+'.'+j.team,arr.length,j.due)],w)
}
export function shortfall(s:State,g:Team,j:Journey){
  const required=demandAt(j,s.routes[j.route].weather)
  const diff=diff3(j.forecast,required)
  const points=['Путь','Защита','Вынос']
  const worst=Math.min(...diff),ix=diff.indexOf(worst)
  const note=points[ix]+' '+j.forecast[ix]+' из '+required[ix]
  const leader=s.names[j.lead]||'Старший'
  if(g.active||g.missing)return ''
  if(g.via!==-1&&g.via!==j.via&&g.type!=='free')return 'Прежний переход закрылся. Смените подход или оставьте выбор проводнику.'
  if(j.due>=turns)return 'Не вернутся к последней барке. Выберите I–IV ярус.'
  if(j.members.length<2)return 'Нужно двое здоровых. Подберите замену или дайте передышку.'
  if(j.members.some(id=>person(s,id).fatigue>=6))return 'Сил нет. Нужна декада отдыха, лекарь или замена.'
  if(j.members.some(id=>person(s,id).pull>=lureLimit(s)))return 'Тяга глубины стала опасной. Нужен отдых или лекарь.'
  const refusal=refusing(s,j)
  if(refusal)return refusal
  if(g.type==='guest'&&j.order==='press')return leader+' не рискует сверх договора.'
  if(g.type!=='house'&&worst<0)return leader+' не пойдёт. '+note+'.'
  if(worst<-(j.lead===0?1:2))return leader+' требует лучшей подготовки. '+note+'.'
  return ''
}
export const running = (g:Team)=>!g.gone&&!g.missing&&!g.active&&!['rest','train'].includes(g.order)
function competitors(s:State,g:Team){
  return crews(s).filter(a=>a.id!==g.id&&a.route===g.route&&running(a)&&!shortfall(s,a,makeJob(s,a))).map(a=>a.name)
}
export function preview(s:State,g:Team):Preview{
  const underground=!!g.active
  const rivals=underground?[]:competitors(s,g)
  const job=g.active||makeJob(s,g,rivals.length)
  const trials=allTrials(s,job)
  const pct=(f:(t:Trial)=>boolean)=>Math.round(trials.filter(f).length*100/trials.length)
  const hold=g.missing?'Не вернулись':!underground&&['rest','train'].includes(g.order)?modes[g.order].name:''
  const danger=pct(o=>o.kind==='lost')
  const stop=hold||underground?'':shortfall(s,g,job)
  const pressure=trials.filter(t=>harmful(t)).length
  const caution=danger?'Можно потерять связь с отрядом.':pressure?'Есть риск травмы.':
    pct(completed)<100?'Могут повернуть назад.':rivals.length?'Одна жила на несколько отрядов.':''
  const volume=trials.map(q=>q.harvest)
  return {job,trials,stop,hold,caution,clear:pct(completed),injured:pct(harmful),risk:danger,worst:Math.min(...volume),best:Math.max(...volume),pressure,rivals}
}

export function freePlans(s:State,only?:number){
  for(const g of crews(s)){
    if(only!==undefined&&g.id!==only)continue
    if(g.type!=='free'||g.active||g.missing||g.agency)continue
    let best=-1,route=0,mode:Order='rest'
    const list=activeFolk(s,g)
    if(list.length>=2&&list.every(p=>p.pull<6&&p.fatigue<4)){
      for(const path of s.routes){
        if(!path.reveal)continue
        for(const order of ['work','light','seek'] as const){
          const test:Team={...g,route:path.id,order}
          const job=makeJob(s,test)
          if(shortfall(s,test,job))continue
          const v=allTrials(s,job)
          const value=sum(v.map(t=>t.harvest-(harmful(t)?2000:t.kind==='loss'?240:0)))/v.length
          const edge=value+(order==='seek'&&!path.permanent?20:0)+dice(s,'offer'+path.id+g.id,30)
          if(edge>best){best=edge;route=path.id;mode=order}
        }
      }
    }
    g.order=mode
    g.route=route
  }
}
export function leakFactors(s:State,j:Journey){
  const trouble=j.members.length?Math.max(0,...j.members.map(id=>folk(id).bend-(person(s,id).stake?6:0))):0
  const anxious=j.members.some(id=>person(s,id).mood<45||person(s,id).money<2)
  return [
    {why:j.method==='free'?'Вольный промысел':'На службе',amount:j.method==='free'?9:2},
    {why:'Склонность в отряде',amount:trouble},
    {why:'Нехватка денег или недовольство',amount:anxious?7:0},
    {why:'Ценная партия',amount:j.claim>=700?12:j.claim>=350?6:0},
    {why:'Нагрузка до отказа',amount:j.order==='press'?4:0},
    {why:'Скупщик у моста',amount:effect(s,'broker')},
    {why:'Проверка бумаг',amount:effect(s,'rumors')},
    {why:'Доверие искателей',amount:s.trust.free>=65?-5:0},
    {why:'Ступень торга',amount:-2*s.street.market.level},
    {why:'Сменные весы',amount:s.street.market.path==='one'?-8:0},
    {why:'Способ расчёта',amount:s.policy==='now'?-24:s.policy==='audit'?-35:0}
  ].filter(x=>x.amount)
}
export function leakRisk(s:State,j:Journey){
  return Math.max(0,Math.min(50,sum(leakFactors(s,j).map(x=>x.amount))))
}
export function chance(s:State,j:Journey){
  const lost=leakRisk(s,j), outcomes=allTrials(s,j)
  return sum(outcomes.map(o=>o.harvest>50?o.harvest-.5*lost:o.harvest))/outcomes.length
}
