import {DAY,YEAR,MONTH,draw,event,milestone,count,cap,docked,places,jobTitles,careers,talents} from './common.mjs'
import {sighting,record} from './knowledge.mjs'
const given=['Рада','Север','Яр','Ива','Левон','Марта','Гордей','Тея','Борис','Тихон','Злата','Лис','Веста','Демьян','Рута','Илья','Фома','Майя','Тихоня','Лада','Искра','Роман','Антон','Влад','Лев','Софья','Ульяна','Ника','Ян','Савва','Егор']
const family=['Клён','Яшма','Шип','Утёс','Косарь','Травник','Парус','Жёлудь','Ворон','Мел','Ветер','Заря','Туман','Ручей','Клин','Ключ','Иней','Ясень','Уголь','Куст','Камыш','Соль','Колодец','Сокол','Кедр']
export function person(w,{skill=null,senior=false,founder=-1}={}){
  const id=w.people.length,random=k=>draw(w.seed,id,k,44)
  const name=(founder>=0&&founder<10?given[founder]:given[(id*11+12)%given.length])+' '+family[Math.floor(id/3)%family.length]
  const p={id,uid:'world.person.'+id,name,joined:w.t,beginner:!senior,senior,
    risk:1+Math.floor(random(1)*5),aim:Math.floor(random(2)*3),gift:Math.floor(random(3)*10),
    trade:['ore','fungi','nut'][Math.floor(random(4)*3)],skill:skill??Math.floor(random(5)*6),
    onRope:random(6)>.23,book:{},known:places.map((_,i)=>i<2?2:i===2?1:0),
    team:null,state:'seeking',kit:'world.kit.'+id,fit:0,ends:null,work:null,
    voyages:0,wounds:0,saves:0,trust:0,partners:{},quote:0,led:0,discoveries:0,
    service:Math.floor((senior?4+random(7)*9:11+random(7)*11)*YEAR),
    house:Math.floor(6500+random(8)*7000),bio:[],commanded:null,medal:null}
  w.people.push(p)
  w.pool.push(id)
  milestone(w,p,'start',senior?'В Устье с опытом службы':'Первая запись у нанимателей · '+talents[p.skill].toLowerCase())
  if(w.t>0)count(w,'newcomers')
  return p
}
function join(w,a,p){
  if(p.team!==null||p.state!=='seeking'||a.members.length>=6)throw Error('Double hire')
  const k=w.pool.indexOf(p.id)
  if(k<0)throw Error('Hire without a candidate')
  w.pool.splice(k,1)
  a.members.push(p.id)
  p.team=a.id;p.state='crew'
  milestone(w,p,'hire','Вступление · '+a.name,a.members.filter(id=>id!==p.id))
  event(w,'hire',[a],p.name+' · новый договор · '+talents[p.skill])
}
function form(w,ids){
  const id=w.groups.length
  const a={id,name:'Артель '+(id+1),founded:w.t,closed:null,leader:null,members:[],leaders:[],
    phase:'town',since:w.t,at:w.t+1+Math.floor(draw(w.seed,id,7)*24),i:-1,from:-1,log:[],
    cargoG:0,value:0,trip:0,returned:0,empty:0,misses:0,disputes:0,help:0,
    nextMarket:0,job:null,idle:null,pauseUntil:0,jobHours:0,stops:0,relations:{},delivered:0,
    lastReturn:null,lastSuccess:null,firstPause:null,retired:0,bag:[],visits:[],route:[],dose:0,
    medical:0,injured:null,loss:null,caseId:0,remote:0,priorities:[],why:'Набор команды',last:'',focus:null,
    sizeAtStart:0,homeOrder:null,published:-1,rep:0,expedition:[],recent:[],surveys:0,revivals:0}
  w.groups.push(a);w.active.push(id)
  event(w,'form',[a],'Собран отряд · '+a.name)
  for(const uid of ids)join(w,a,w.people[uid])
  elect(w,a)
  return a
}
function commandScore(w,a,p){
  const friends=a.members.reduce((n,id)=>n+Math.min(p.partners[id]||0,30),0)
  return (p.senior?120:0)+p.gift*2+p.trust*2+Math.min(90,p.voyages)+friends/4-p.wounds*2
}
function elect(w,a,previous=null){
  if(a.members.length===0)return
  const first=a.leaders.length===0&&w.t===0
  const roster=a.members.map(id=>w.people[id]).sort((l,r)=>commandScore(w,a,r)-commandScore(w,a,l)||l.id-r.id)
  const p=first?w.people[a.members[0]]:roster[0]
  a.leader=p.id
  a.leaders.push({t:w.t,id:p.id})
  p.commanded??=w.t
  a.focus=p.trade
  // Only entries actually written down travel with a retiring captain's papers.
  if(previous && previous.state!=='lost'){
    for(const [i,m] of Object.entries(previous.book)){
      if(record(p.book,i,sighting(m),places[i].prior,{source:previous.uid,received:w.t}))p.known[i]=2
    }
  }
  milestone(w,p,'command','Капитан · '+a.name+(previous?' после '+previous.name:''),a.members.filter(x=>x!==p.id))
  event(w,first?'captain':'succession',[a],p.name+' принимает командование'+(previous?' · предшественник '+previous.name:''))
}
export function populate(w,n){
  for(let i=0;i<n;i++){
    const ids=[]
    for(let k=0;k<6;k++)ids.push(person(w,{skill:k,senior:k===0,founder:k===0?i:-1}).id)
    const a=form(w,ids)
    // Initial public routes and two leads. Stocks, nests and deeper opportunities are unknown.
    cap(w,a).known[2]=2
  }
  for(let i=0;i<Math.max(4,n);i++)person(w)
}
function release(w,a,p,why,loss=false){
  if(p.team!==a.id||!docked(a))throw Error('Cannot release in the field')
  a.members.splice(a.members.indexOf(p.id),1)
  const others=a.members
  p.team=null;p.state=loss?'lost':'city';p.ends=w.t;p.work=why
  milestone(w,p,loss?'loss':'leave',why+' · '+a.name,others)
  a.retired++
  event(w,loss?'lost':'leave',[a],p.name+' · '+why)
  for(const other of others){
    const q=w.people[other]
    if(loss || (q.partners[p.id]||0)>=50&&p.id===a.leader){
      milestone(w,q,'farewell',p.name+' · '+why,[p.id])
    }
  }
  if(a.leader===p.id){
    a.leader=null
    if(others.length)elect(w,a,p)
  }
}
function disband(w,a,why,into=null){
  if(!docked(a)||a.bag.length||a.medical)throw Error('Unsettled closing')
  const old=a.members.slice()
  for(const id of old){
    const p=w.people[id]
    p.team=null;p.state='seeking';w.pool.push(id)
    milestone(w,p,'close',a.name+' · '+why,old.filter(x=>x!==id))
    if(into)join(w,into,p)
  }
  a.members=[];a.leader=null
  if(a.idle!=null)a.jobHours+=w.t-a.idle
  a.phase='closed';a.closed=w.t;a.why=why;a.absorbed=into?.id??null
  w.active.splice(w.active.indexOf(a.id),1)
  event(w,into?'merge':'disband',into?[a,into]:[a],a.name+' · '+why)
}
export function switchJob(w,a,why){
  if(a.phase!=='jobs'){
    a.phase='jobs';a.since=w.t;a.idle=w.t;a.stops++
    a.firstPause??=w.t
    a.job=jobTitles[cap(w,a).aim]
    a.pauseUntil=w.t+DAY*(30+Math.min(120,a.stops*15))
    event(w,'job',[a],a.job+' · '+why)
  }
  a.why=why
  a.at=w.t+DAY*7
}
export function resume(w,a){
  if(a.idle!=null){
    a.jobHours+=w.t-a.idle;a.idle=null;a.job=null;a.revivals++
    a.recent=[];a.misses=0
    event(w,'resume',[a],'Возврат к походам · '+a.why)
  }
}
export function onReturn(w,a,worth){
  const n=a.members.length
  for(const [j,id] of a.members.entries()){
    const p=w.people[id]
    p.voyages++
    p.quote+=Math.floor(worth/n)+Number(j<worth%n)
    if(id===a.leader)p.led++
    for(const k of a.members)if(k!==id)p.partners[k]=(p.partners[k]||0)+1
    if(p.voyages===1)milestone(w,p,'first','Первое возвращение · '+a.name,a.members.filter(x=>x!==id))
    if(worth>0)p.trust=Math.min(60,p.trust+1)
    if(p.voyages===12&&!p.onRope){p.onRope=true;milestone(w,p,'rope','Освоен спуск в связке')}
    if(!p.medal&&p.voyages>=25&&p.trust>=12){
      p.medal='world.badge.'+p.id
      milestone(w,p,'badge','За 25 выходов и доверие товарищей получен знак проводника')
    }
    if(id===a.leader&&a.injured!=null)p.trust=Math.max(0,p.trust-4)
  }
  if(a.loss!=null){
    const p=w.people[a.loss]
    release(w,a,p,'Гибель в походе · опыт с необратимыми потерями',true)
    a.loss=null
  }
  if(a.members.length<5)switchJob(w,a,'Нужна замена')
}

function exitReason(w,p,a){
  const age=w.t-p.joined
  if(age>=p.service)return careers[p.aim]+' · конец службы'
  if(age>6*YEAR && p.aim===0 && p.quote>=p.house)return 'Хватит на дом по оценке долей'
  if(age>7*YEAR && p.aim===1 && p.led>=380)return 'Учит проводников'
  if(age>6*YEAR && p.aim===2 && p.saves>=8)return 'Нанимается в спасательную службу'
  if(p.wounds>=13&&age>3*YEAR)return 'Уход после ранений'
  if(a.idle!=null&&w.t-a.idle>150*DAY&&draw(w.seed,p.id,w.t,64)<.055)return 'Остаётся на городской работе'
  return null
}
function readyHire(w,a) {
  const skillSet=new Set(a.members.map(id=>w.people[id].skill))
  let best=null,high=-Infinity
  for(const id of w.pool){
    const p=w.people[id]
    if(p.fit>w.t)continue
    const score=(skillSet.has(p.skill)?0:20)+p.gift+Math.min(p.voyages/5,20)
    if(score>high){high=score;best=p}
  }
  return best
}
// Monthly local market. No reading of the labyrinth. Limited supply of people and sponsors.
export function council(w){
  if(!w.c.careers)return
  const before=w.active.map(id=>w.groups[id])
  for(const a of before){
    if(!docked(a))continue
    // At most two voluntary departures in a meeting, so the successor can hear the handover.
    const leaving=a.members.map(id=>w.people[id]).filter(p=>p.fit<=w.t&&exitReason(w,p,a))
    leaving.sort((x,y)=>Number(x.id===a.leader)-Number(y.id===a.leader))
    for(const p of leaving.slice(0,2))release(w,a,p,exitReason(w,p,a))
    if(a.members.length===0){disband(w,a,'Контракты закончились');continue}
    if(a.members.length<5)switchJob(w,a,'Не хватает людей')
  }
  // Old names can disappear. A small crew may keep its companions by joining another.
  const town=before.filter(docked)
  for(const a of town){
    if(!docked(a)||a.idle==null||w.active.length<=1)continue
    const dormant=w.t-a.idle
    const into=town.find(b=>b!==a&&docked(b)&&a.members.length+b.members.length<=6)
    if(into&&dormant>=60*DAY){disband(w,a,'Объединение с отрядом '+(into.id+1),into);continue}
    if((dormant>360*DAY&&a.members.length<5)||dormant>540*DAY){
      disband(w,a,'Долгий простой · договоры расторгнуты')
    }
  }
  for(const id of w.pool.slice()){
    const p=w.people[id]
    if(w.t-p.joined>p.service || draw(w.seed,id,w.t,61)<.035){
      p.work='Работа в городе';p.state='city';p.ends=w.t
      w.pool.splice(w.pool.indexOf(id),1)
      milestone(w,p,'leave','Поиск места закончен · работа в городе')
      count(w,'poolDepartures')
    }
  }
  const busy=w.active.map(i=>w.groups[i]).filter(a=>a.lastSuccess!=null&&w.t-a.lastSuccess<90*DAY).length
  const needed=Math.max(2,Math.round(w.c.n*.5))
  if(w.pool.length<needed+6){
    const arrivals=draw(w.seed,w.t,55)<.2+busy/(w.c.n*1.35)?Math.ceil(w.c.n/8):0
    for(let j=0;j<arrivals;j++)person(w)
  }
  // Preference for a successful captain affects order of hire, not the creation of applicants.
  town.sort((a,b)=>b.rep-a.rep||a.id-b.id)
  for(const a of town){
    if(!docked(a)||a.members.length>=6)continue
    if(a.idle!=null&&w.t-a.idle>120*DAY&&a.members.length>=5)continue
    const p=readyHire(w,a)
    if(p)join(w,a,p)
  }
  const slots=Math.min(w.c.n+2,Math.max(2,Math.ceil(w.c.n*.4+busy*.7)))
  if(w.active.length<slots&&w.pool.length>=6){
    const available=w.pool.filter(id=>w.people[id].fit<=w.t)
    if(available.length>=6)form(w,available.slice(0,6))
  }
}
