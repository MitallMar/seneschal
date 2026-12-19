import {DAY,places,things,paths,cap,event,draw,milestone,count,ring,docked,bag,gearRoom} from './common.mjs'
import {options,mobility,available,reserve,homeHours} from './navigation.mjs'
import {observe,publish,hear} from './contact.mjs'
import {switchJob,resume,onReturn} from './people.mjs'
import {deposit,footprint} from './ground.mjs'
import {duty,here} from './scale.mjs'

function hours(w,a,state,h){
  if(!Number.isInteger(h)||h<1)throw Error('Unscheduled action')
  a.phase=state;a.since=w.t;a.at=w.t+h
}
function depart(w,a,plan){
  const p=cap(w,a)
  a.why=plan.reason
  resume(w,a)
  a.trip++;a.left=w.t;a.visits=[];a.route=[];a.sizeAtStart=a.members.length
  a.medical=1;w.supplies.issued++
  a.injured=null;a.saved=false;a.loss=null;a.fatigue=0;a.worked=0
  a.tripQuote=0;a.expedition=[]
  a.skills=mobility(w,a)
  a.tripGoal=plan.unknown?'Разведка':things[places[plan.i].kind].name
  if(!plan.unknown&&a.focus!==places[plan.i].kind){
    a.focus=places[plan.i].kind
    event(w,'trade',[a],p.name+' меняет промысел · '+a.tripGoal,plan.i)
  }
  event(w,'depart',[a],p.name+' · '+a.why,plan.i)
  travel(w,a,plan)
}
function travel(w,a,plan){
  a.from=a.i;a.i=plan.i;a.pad=null
  a.route.push(a.i)
  a.why=plan.reason;a.ally=null;a.yieldTo=null;a.collector=null;a.stalled=0
  hours(w,a,'march',plan.travel)
}
function hints(w,a){
  const p=cap(w,a),i=a.i,s=w.sites[i],first=p.known[i]===1
  if(first){
    p.known[i]=2;p.discoveries++
    event(w,'explore',[a],'Новый район · '+places[i].name+' · '+things[places[i].kind].name,i)
    if(p.discoveries<=5)milestone(w,p,'survey','Первый осмотр · '+places[i].name)
  }
  const adjacent=paths[i].filter(k=>!p.known[k])
  if(adjacent.length&&draw(w.seed,i,w.t,a.id,13)<(a.skills.scout?.85:.45)){
    const k=adjacent[0]
    p.known[k]=1
    event(w,'hint',[a],'Обнаружен ход · '+places[k].name+' · содержимое неизвестно',i)
  }
  const m=observe(w,a,i)
  if(s.stock>0&&w.c.renew!=null&&w.t>=w.c.renew&&w.times.discovery==null)w.times.discovery=w.t
  event(w,'see',[a],'Видно '+m.stock+' ед. · гнездо '+s.nest+
    (m.trace!=null?' · свежие следы':'')+(s.blocked>w.t?' · завал на возврате':''),i)
  footprint(w,a,s)
}
export function arrive(w,a,occupied){
  const i=a.i
  a.visits.push(i);a.worked=0
  a.pad=0
  while(occupied.has(a.pad))a.pad++
  occupied.add(a.pad)
  a.claim=cap(w,a).risk
  a.why='Осмотр · '+places[i].name
  hours(w,a,'site',1)
  hints(w,a)
  if(a.visits.length===2)count(w,'multiple')
  count(w,'tier'+places[i].tier)
}
function goHome(w,a,why){
  const s=w.sites[a.i],blocked=s.blocked>w.t
  const back=homeHours(a.i,blocked)
  if(!reserve(a.i,a.dose,w.t-a.left,0,0,a.skills.ward).ok)throw Error('No safe return at '+w.t)
  if(blocked){
    why+=' · открыт обход +'+(back-places[a.i].back)+' ч'
    event(w,'detour',[a],'Обратная дорога перекрыта · используем проверенный обход',a.i)
  }
  if(a.injured==null)deposit(w,a,s)
  a.pad=null;a.claim=0;a.why=why;a.collector=null
  a.expedition.push({i:a.i,why,t:w.t})
  hours(w,a,'back',back)
  event(w,'back',[a],why,a.i)
}
function nextGoal(w,a,reason){
  const p=cap(w,a)
  a.collector=null
  if(a.visits.length<w.c.targets){
    const choices=options(p,a,w.t,a.skills,{fixed:w.c.fixed})
    const best=choices.list[0]
    a.priorities=choices.list.slice(0,3)
    if(best){
      if(best.camp){
        a.proposal=best.i
        a.why='Стоянка перед сменой цели · '+places[best.i].name
        hours(w,a,'camp',best.camp)
        event(w,'camp',[a],a.why,a.i)
      }else{
        event(w,'redirect',[a],reason+' · следующий участок '+places[best.i].name,best.i)
        a.expedition.push({i:a.i,why:reason,t:w.t})
        deposit(w,a,w.sites[a.i])
        travel(w,a,best)
      }
      return
    }
    reason+=' · '+choices.reason
  }
  goHome(w,a,reason)
}
function injured(w,a,near){
  const id=duty(w,a,'shield',near),p=w.people[id]
  a.injured=id;a.caseId++;a.saved=false
  p.wounds++;p.fit=w.t+7*DAY
  a.why='Нужна помощь · '+p.name
  milestone(w,p,'wound','Ранение · '+places[a.i].name,a.members.filter(k=>k!==id))
  event(w,'wound',[a],a.why,a.i,{person:id})
  const wait=reserve(a.i,a.dose,w.t-a.left,4,0,a.skills.ward).ok?4:1
  hours(w,a,'distress',wait)
}
function evacuate(w,a){
  const p=w.people[a.injured]
  if(!a.saved){
    const s=w.sites[a.i]
    // A cached packet remains with the place, including between visits.
    if(s.store>0){
      s.store--;w.supplies.spent++;p.fit=w.t+3*DAY
      event(w,'storeUse',[a],'Помог чужой запас перевязок',a.i)
    }else if(a.medical){
      a.medical--;w.supplies.spent++
      p.fit=w.t+5*DAY
      event(w,'selfAid',[a],'Своими силами · отход с раненым',a.i)
    }
    if(w.c.fatal&&draw(w.seed,w.t,a.id,78)<.07){
      a.loss=p.id
      event(w,'critical',[a],'Критическое состояние · исход при возвращении',a.i)
    }
  }
  goHome(w,a,a.saved?'Раненому помог другой отряд':'Возвращение с раненым')
}
function take(w,a,near){
  const i=a.i,s=w.sites[i],g=things[places[i].kind]
  if(s.stock<1)throw Error('Exhausted')
  const owner=duty(w,a,'carrier',near)
  // Any member can use the shared pick. Its regular keeper has priority.
  a.collector=duty(w,a,'tool',near)
  s.stock--;s.taken++;s.trace={t:w.t,id:a.id,kind:'сколы'}
  const lot={i,id:'world.r'+i+'.lot'+s.taken,owner}
  a.bag.push(lot);a.worked++
  observe(w,a,i)
  if(w.c.renew!=null&&w.t>=w.c.renew&&w.times.firstTake==null)w.times.firstTake=w.t
  event(w,'take',[a],g.name+' · '+g.g+' г · несёт '+w.people[owner].name,i,{lot:lot.id,owner,grams:g.g})
}
export function atSite(w,a,list,near){
  const i=a.i,s=w.sites[i],p=cap(w,a)
  if(a.phase==='distress'){evacuate(w,a);return}
  if(a.phase==='camp'){
    a.fatigue=0
    observe(w,a,i)
    if(s.blocked>w.t)goHome(w,a,'После стоянки замечен завал')
    else nextGoal(w,a,'Отдохнули и сверили дорогу')
    return
  }
  const elapsed=w.t-a.left
  observe(w,a,i)
  if(a.order==='back'){
    a.order=null;goHome(w,a,'Приказ возвращаться');return
  }
  if(a.yieldTo!=null){nextGoal(w,a,'Спор с соседями');return}
  if(!reserve(i,a.dose,elapsed,2,0,a.skills.ward).ok){goHome(w,a,'Остался резерв на подъём');return}
  if(s.blocked>w.t&&a.bag.length){goHome(w,a,'Сохраняем груз');return}
  if(!s.stock){nextGoal(w,a,'Пусто');return}
  const g=things[places[i].kind],room=gearRoom(a,elapsed)
  const limit=Math.min(g.orders,p.aim===0?3:p.aim===1?1:2)
  if(g.g>room.g||g.ml>room.ml||a.worked>=limit){
    nextGoal(w,a,'Лимит партии или укладки');return
  }
  if(s.nest>0){
    const ally=list.find(b=>b.id===a.ally&&b.phase==='site'&&b.stalled<=w.t)
    const guard=a.skills.guard+(ally?1:0)+(s.stage>=2?1:0)
    if(guard+p.risk-1<s.nest){nextGoal(w,a,'Риск выше расчёта');return}
    const hit=draw(w.seed,i,w.t,a.id,17)<.13*s.nest/guard
    if(hit){injured(w,a,near);return}
    if(ally)event(w,'cover',[a,ally],'Соседи помогли отогнать стаю',i)
    s.nest=Math.max(0,s.nest-guard)
    if(!s.nest)s.quiet=w.t
    observe(w,a,i)
    event(w,'clear',[a],'Отогнали стаю · осталось '+s.nest,i)
    a.why='Охрана';hours(w,a,'site',1)
    return
  }
  take(w,a,near)
  if(a.worked>=limit||!s.stock)nextGoal(w,a,!s.stock?'Выработано':'Цель достигнута')
  else{a.why='Добыча';hours(w,a,'site',1)}
}

export function land(w,a){
  const load=bag(a),n=a.bag.length
  if(w.t-a.left>96||a.dose>440)throw Error('Unsafe landing')
  a.last=a.why;a.lastReturn=w.t;a.returned++;a.delivered+=n
  a.lastVisit=a.visits.slice()
  a.cargoG+=load.g;a.value+=load.quote
  a.rep=Math.max(-20,Math.min(20,a.rep+(a.injured!=null?-2:n?1:-1)))
  if(!n){a.empty++;a.misses++;count(w,'empty')}
  else{a.lastSuccess=w.t;a.misses=0}
  ring(a.recent,n?1:0,6)
  for(const lot of a.bag)w.delivered[lot.i]++
  event(w,'return',[a],'В Устье · '+load.g+' г · '+a.last,a.i,{receipts:a.bag.map(l=>l.id),grams:load.g})
  a.bag=[];w.supplies.returned+=a.medical;a.medical=0
  a.i=-1;a.sizeAtStart=0;a.why='Отдых'
  hours(w,a,'town',Math.max(24,Math.ceil((a.dose-120)/5)))
  publish(w,a)
  onReturn(w,a,load.quote)
  a.injured=null
}
export function wake(w,a){
  const p=cap(w,a)
  if(a.members.length<5){switchJob(w,a,'Ждут пополнения команды');return}
  const ready=available(w,a)
  if(ready>w.t){a.at=ready;a.why='Восстановление после ранения';return}
  hear(w,a)
  const paused=a.phase==='jobs'
  const fresh=(a.tip??-1)>=a.idle
  const survey=paused&&w.t>=a.pauseUntil&&!fresh
  if(paused&&!fresh){
    // A town job continues until news arrives or a team takes the next survey contract.
    // The local register contains only signed departures, never hidden stock.
    if(!survey||w.c.rotate&&w.t<w.surveyAfter){a.at=w.t+DAY*7;return}
  }
  const skills=mobility(w,a)
  const threshold=p.aim===0?2.45:p.aim===1?1.1:1.75
  const choice=options(p,a,w.t,skills,{fixed:w.c.fixed,threshold,survey,prefer:a.order})
  a.priorities=choice.list.slice(0,3)
  const best=choice.list[0]
  const bad=a.misses>=3||a.recent.length>=6&&a.recent.reduce((s,n)=>s+n,0)<=1
  if(!best||(!paused&&w.c.jobs&&bad&&a.order==null&&(a.tip??-1)<(a.lastReturn??0))){
    if(w.c.jobs)switchJob(w,a,best?'Серия пустых выходов':choice.reason)
    else {a.why=choice.reason;a.at=w.t+DAY;count(w,'wait')}
    return
  }
  a.order=null
  if(survey){
    a.surveys++
    if(w.c.rotate)w.surveyAfter=w.t+60*DAY
    event(w,'contract',[a],'Взяли проверочный выход · новых вестей нет',best.i)
  }
  depart(w,a,best)
}
