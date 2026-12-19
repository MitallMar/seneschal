import {people,scene} from './actors.mjs'
export {people,scene}
// World 03. Integer hours, seconds at the boundary with depth 05.
// Inputs from economy05/cargo.mjs and design.mjs at de498f11.
export const goods = {
  ore:{id:'world.ore',name:'Руда',g:5000,ml:3000,price:110,orders:6},
  fungi:{id:'world.fungi',name:'Грибы',g:1000,ml:9000,price:50,orders:5},
  nut:{id:'world.nut',name:'Кристалл',g:100,ml:150,price:240,orders:1}
}
export const routes = [
  ['Медный порог',1,3,4,'ore',12,false], ['Тёплый карман',1,5,6,'fungi',18,false],
  ['Старая трещина',1,9,12,'nut',4,true], ['Глухой рукав',1,10,14,'ore',20,false],
  ['Чёрная вода',2,14,17,'fungi',26,false], ['Ступени',2,16,20,'ore',22,true],
  ['Звонкий обрыв',2,18,23,'nut',7,true], ['Сухой лес',3,25,30,'fungi',30,false],
  ['Малый свод',3,26,32,'ore',32,true], ['Каменный сад',4,34,41,'nut',10,true]
].map(([name,tier,out,back,kind,prior,rope],i)=>({id:'world.r'+i,name,tier,out,back,kind,prior,rope}))
export const inputs = {
  routes,goods,hours:96,capacity:[[7500,20000],[13400,29000],[19300,38000],[25200,47000]],
  size:6,growth:5,nests:true,traces:true,meetings:true,whole:true,learn:true,depth:'world.trial',blocked:[],absentUntil:0
}
export function trial({dose,tier,phase,seconds}) {
  const rate=phase==='rest'?-5:[0,1,2,4,6][tier]*(phase==='back' ? .75 : 1)
  const next=Math.max(0,dose+rate*seconds/3600)
  return {dose:next,safe:next<=440,ready:next<=120}
}
export const ports={'world.trial':trial,'world.zero':()=>({dose:0,safe:true,ready:true})}
function depth(c,dose,r,phase,h=1) {
  return ports[c.depth]({dose,tier:r?.tier??0,phase,seconds:h*3600})
}
function canReturn(c,dose,r,work) {
  const after=depth(c,dose,r,'work',work)
  return after.safe && depth(c,after.dose,r,'back',r.back).safe
}
// Keyed draws prevent a skipped encounter from shifting subsequent draws.
function draw(seed,a,b=0,c=0) {
  let x=seed^Math.imul(a+1,0x9e3779b1)^Math.imul(b+1,0x85ebca77)^Math.imul(c+1,0xc2b2ae3d)
  x=Math.imul(x^(x>>>16),0x7feb352d)
  x=Math.imul(x^(x>>>15),0x846ca68b)
  return ((x^(x>>>16))>>>0)/4294967296
}
const captains=['Рада','Север','Яр','Ива','Левон','Марта','Гордей','Тея','Борис','Тихон']
export const trades={ore:'Рудокопы',fungi:'Сборщики',nut:'Гранильщики'}
function team(seed,i) {
  return {id:i,uid:'world.t'+i,name:captains[i%10]+(i>=10?' '+(1+Math.floor(i/10)):''),
    trade:['ore','fungi','nut'][i%3],rope:i%4!==1,risk:1+Math.floor(draw(seed,i,1)*5),
    guard:1+i%3,goal:[2,3,1][i%3],curiosity:draw(seed,i,4),memory:{},contacts:{},journal:[],
    phase:'rest',route:-1,until:i===0?0:Math.floor(draw(seed,i,2)*16),dose:0,
    injury:0,injured:-1,trip:0,elapsed:0,bag:[],delivered:0,value:0,returns:0,empty:0,
    reason:'Сборы',plan:'',last:'',visited:{},first:null,repeat:0,hurt:0,
    active:0,wait:0,finds:0,findHours:0,levels:{},meetingCount:0,causes:{}}
}
export function create(seed=1847,n=10,options={}) {
  const c=structuredClone({...inputs,...options})
  if (!ports[c.depth]||c.size<3||c.size>6)throw Error('Invalid inputs')
  return {schema:'world.3',seed,c,t:0,seq:0,events:[],counts:{},pairs:{},teams:Array.from({length:n},(_,i)=>team(seed,i)),
    sites:c.routes.map((r,i)=>{
      const cap=r.prior,initial=Math.ceil(cap*(.35+.65*draw(seed,i,9)))
      return {id:r.id,cap,initial,stock:initial,grown:0,taken:0,rem:0,
        species:'world.scavenger',nest:c.nests&&draw(seed,i,10)<.33?2:0,cleared:-1,trace:null}
    })}
}
function log(w,kind,ids,route,msg,extra={}) {
  const e={id:++w.seq,t:w.t,kind,ids,route,msg,...extra}
  w.counts[kind]=(w.counts[kind]||0)+1
  for(const id of ids){
    const journal=w.teams[id].journal
    journal.push({seconds:w.t*3600,route:w.c.routes[route]?.id??null,kind,msg})
    if(journal.length>32)journal.shift()
  }
  w.events.push(e)
  if(w.events.length>512)w.events.splice(0,128)
  return e.id
}
function daily(w) {
  w.sites.forEach((s,i)=>{
    const budget=s.rem+s.cap*w.c.growth
    const gain=Math.min(s.cap-s.stock,Math.floor(budget/100))
    s.rem=budget%100
    if(gain){
      s.stock+=gain;s.grown+=gain
      log(w,'grow',[],i,'Восстановилось '+gain+' ед.',{units:gain})
    }
    if(!w.c.nests)return
    const chance=draw(w.seed,i,w.t,7),old=s.nest
    if(!old && w.t-s.cleared>=48 && chance<(s.trace?.t>=w.t-48 ? .28 : .12))s.nest=1
    else if(old && chance<.3)s.nest=Math.min(4,old+1)
    else if(old && chance>.88)s.nest--
    if(old!==s.nest)log(w,'nest',[],i,'Гнездо падальщиков · '+old+' → '+s.nest)
  })
}
// Only public data, clock and this captain. No world reference.
export function plan(c,a,t,estimate=null) {
  let best=null,reason='Нет доступной дороги'
  for(const [i,r] of c.routes.entries()){
    if(c.blocked.includes(i)||(!a.rope&&r.rope)||r.out+r.back+2>c.hours)continue
    const there=depth(c,a.dose,r,'out',r.out)
    if(!there.safe||!canReturn(c,there.dose,r,2)){reason='Нет запаса на подъём';continue}
    const m=a.memory[i],age=m?t-m.t:Infinity,g=c.goods[r.kind]
    if(c.learn&&m?.misses>=2&&age<Math.min(720,24*2**Math.min(m.misses-2,5))){
      reason='Дать участку отдохнуть';continue
    }
    const danger=m&&age<96?m.nest:1
    if(danger>a.guard+a.risk-1){reason='Помнит опасность';continue}
    const expected=estimate?estimate(a.id,i,t,r.prior):m?Math.min(r.prior,m.stock+age*r.prior/480):r.prior*.55
    if(m&&c.whole&&expected<1){reason='Ждёт целую партию';continue}
    const trail=m?.trace!=null&&t-m.trace<48
    const [grams,ml]=c.capacity[Math.min(Math.floor(r.out/24),c.capacity.length-1)]
    const target=Math.min(g.orders,a.goal,Math.floor(grams/g.g),Math.floor(ml/g.ml))
    if(!target||!g.price)continue
    const worth=g.price*Math.min(expected,target)*(a.trade===r.kind?2.4:1)
    const score=worth/(12+r.out+r.back)+(m?0:a.curiosity*6)+r.tier*(a.risk-2)*.55
      -danger*1.6/a.risk-(trail?3:0)
    if(score<1){reason='Выждать пополнение';continue}
    if(!best||score>best.score)best={i,score,target,reason:(m?'Повторная проверка':'Разведка')+
      ' · '+g.name.toLowerCase()+' × '+target+(trail?' · видели следы':'')}
  }
  return best||{i:-1,reason}
}
function wake(w,a,estimate) {
  const p=plan(w.c,a,w.t,estimate)
  a.reason=p.reason
  if(p.i<0){a.until=w.t+12;a.wait++;log(w,'wait',[a.id],-1,p.reason);return}
  const r=w.c.routes[p.i]
  a.trip++;a.route=p.i;a.phase='out';a.until=w.t+r.out;a.elapsed=0
  a.target=p.target;a.plan=p.reason;a.first=null
  log(w,'depart',[a.id],p.i,p.reason)
}
function home(w,a,why){
  a.phase='back';a.claim=0;a.reason=why;a.until=w.t+w.c.routes[a.route].back
  a.causes[why]=(a.causes[why]||0)+1
  log(w,'back',[a.id],a.route,why)
}
function unload(w,a) {
  const g=w.c.goods[w.c.routes[a.route].kind],n=a.bag.length
  a.delivered+=g.g*n;a.value+=g.price*n;a.returns++;if(!n)a.empty++
  log(w,'return',[a.id],a.route,'Доставлено '+n*g.g+' г · '+a.reason,{units:n,grams:g.g*n,receipts:a.bag.map(x=>x.id)})
  a.last=a.reason;a.reason='Отдых';a.phase='rest';a.route=-1;a.until=w.t+24;a.bag=[]
}
export function load(c,a) {
  const n=a.bag.length,g=c.goods[c.routes[a.route]?.kind]
  const [capG,capMl]=c.capacity[Math.min(Math.floor(a.elapsed/24),c.capacity.length-1)]
  return {grams:(g?.g||0)*n,ml:(g?.ml||0)*n,capG,capMl}
}
function observe(w,a,s) {
  const previous=a.memory[a.route]
  // Count one empty arrival per trip, not one per observation or after our own take.
  const misses=!s.stock ? (previous?.misses||0)+Number(previous?.trip!==a.trip) : 0
  a.memory[a.route]={misses,trip:a.trip,t:w.t,stock:s.stock,nest:s.nest,trace:w.c.traces&&s.trace&&s.trace.owner!==a.id&&
    w.t-s.trace.t<48?s.trace.t:null}
}
function visit(w,a) {
  a.phase='site';a.claim=a.risk;a.reason='Осмотр';a.until=w.t+1
  if(a.visited[a.route])a.repeat++
  a.visited[a.route]=(a.visited[a.route]||0)+1
  const r=w.c.routes[a.route]
  a.levels[r.tier]=(a.levels[r.tier]||0)+1
  const s=w.sites[a.route]
  observe(w,a,s)
  log(w,'see',[a.id],a.route,'Осмотр · '+s.stock+' ед. · гнездо '+s.nest+
    (a.memory[a.route].trace!=null?' · свежие следы':''),{stock:s.stock})
}
function tick(w,a,estimate) {
  const c=w.c,r=c.routes[a.route]
  if(a.phase==='rest'){
    if(a.id===0&&w.t<=c.absentUntil)return
    const v=depth(c,a.dose,null,'rest')
    a.dose=v.dose
    if(w.t>=a.injury)a.injured=-1
    if(w.t>=a.until&&v.ready&&a.injured<0)wake(w,a,estimate)
    return
  }
  a.elapsed++;a.active++
  a.dose=depth(c,a.dose,r,a.phase==='site'?'work':a.phase).dose
  if(a.phase==='back'&&w.t>=a.until)unload(w,a)
  else if(a.phase==='out'&&w.t>=a.until)visit(w,a)
}

function meet(w,groups) {
  const pairs={}
  for(const [i,list] of groups){
    for(let j=0;j<list.length;j++)for(let k=j+1;k<list.length;k++){
      const a=list[j],b=list[k],key=i+'-'+a.id+'-'+b.id
      pairs[key]=true
      if(w.pairs[key])continue
      a.meetingCount++;b.meetingCount++
      a.contacts[b.id]=w.t;b.contacts[a.id]=w.t
      log(w,'meet',[a.id,b.id],i,'Встреча · '+a.name+' и '+b.name+' · напор '+a.claim+' / '+b.claim)
    }
  }
  w.pairs=pairs
}
function work(w,a,list,actors,command) {
  const i=a.route,s=w.sites[i],c=w.c,r=c.routes[i],g=c.goods[r.kind]
  observe(w,a,s)
  if(command?.id===a.id)return home(w,a,'Уступили жилу')
  if(!s.stock)return home(w,a,'Жила пуста')
  if(a.elapsed+r.back>=c.hours)return home(w,a,'Припасы на обратный путь')
  if(!canReturn(c,a.dose,r,1))return home(w,a,'Запас на подъём')
  const loadout=load(c,a)
  if(loadout.grams+g.g>loadout.capG||loadout.ml+g.ml>loadout.capMl)return home(w,a,'Нет места')
  // Only actual co-presence can change the decision.
  const rival=c.meetings&&list.find(b=>b!==a&&b.phase==='site'&&b.claim>a.risk+1)
  if(rival&&s.stock<=1)return home(w,a,'Уступили более смелым')
  if(s.nest){
    if(s.nest>a.guard+a.risk-1)return home(w,a,'Слишком опасно')
    const hit=draw(w.seed,i,w.t,a.id+100)<.13*s.nest/a.guard
    if(hit){
      const slot=actors?actors.find(p=>p.item.guard&&!p.hurt).slot:2
      a.injured=slot;a.injury=w.t+72;a.hurt++
      log(w,'hurt',[a.id],i,'Ранен страж',{person:a.uid+'.p'+slot})
      return home(w,a,'Ранение')
    }
    s.nest=Math.max(0,s.nest-a.guard)
    if(!s.nest)s.cleared=w.t
    a.reason='Охрана'
    log(w,'clear',[a.id],i,'Отогнали стаю · осталось '+s.nest)
  }else{
    const slot=(c.size-1-a.bag.length%c.size)
    if(actors&&!actors.some(p=>p.item.extract&&!p.hurt))throw Error('Missing tool')
    const carrier=actors?actors.find(p=>p.slot===slot&&!p.hurt)?.id:a.uid+'.p'+slot
    if(!carrier)throw Error('Missing carrier')
    s.stock--;s.taken++;s.trace={owner:a.id,t:w.t}
    const id=s.id+'.lot'+s.taken
    a.bag.push({id,slot,kind:g.id})
    a.reason='Добыча'
    log(w,'take',[a.id],i,'Взяли '+g.g+' г · осталось '+s.stock,{receipt:id,carrier,grams:g.g})
    if(a.first===null){a.first=a.elapsed;a.findHours+=a.first;a.finds++}
  }
  observe(w,a,s)
  if(a.bag.length>=a.target)home(w,a,'Цель выполнена')
  else if(!s.stock)home(w,a,'Выработано')
}
// An hour is atomic. Previous work settles before the next hour is planned.
// A new arrival spends the first interval observing. A command binds to the
// current physical meeting only. It cannot affect another trip.
export function step(w,near=-1,command=null,estimate=null) {
  if(command){
    const a=w.teams[command.id]
    if(command.type!=='yield'||command.t!==w.t||a?.phase!=='site'||near!==a.route||
      !w.teams.some(b=>b!==a&&b.phase==='site'&&b.route===near))throw Error('No current encounter')
  }
  w.t++
  if(w.t%24===0)daily(w)
  const groups=new Map()
  for(const a of w.teams){
    tick(w,a,estimate)
    if(a.phase==='site'){
      if(!groups.has(a.route))groups.set(a.route,[])
      groups.get(a.route).push(a)
    }
  }
  meet(w,groups)
  for(const [i,list] of groups){
    // Keyed priority, independent of display order, names, observation or resource amount.
    const order=list.filter(a=>a.until<=w.t)
    order.sort((a,b)=>draw(w.seed,i,w.t,a.id+50)-draw(w.seed,i,w.t,b.id+50)||a.id-b.id)
    if(command)order.sort((a,b)=>Number(b.id===command.id)-Number(a.id===command.id))
    const bodies=i===near||near==='all'?list.map((a,k)=>people(w,a,k)):null
    for(const a of order)work(w,a,list,bodies?.[list.indexOf(a)],command)
  }
  return w
}
export function advance(w,h,near=-1) {
  if(!Number.isSafeInteger(h)||h<0)throw Error('Invalid duration')
  for(let n=0;n<h;n++)step(w,near)
  return w
}
// Provisional meeting, deterministic rewind and branching without persistent side effects.
export class Session {
  constructor(w) {this.base=structuredClone(w);this.w=w;this.commands=[];this.pending=null}
  preview(id){
    const cmd={id,type:'yield',t:this.w.t}
    const next=step(structuredClone(this.w),this.w.teams[id].route,cmd)
    this.pending={cmd,next}
    return next
  }
  cancel(){this.pending=null}
  commit(){
    if(!this.pending||this.pending.cmd.t!==this.w.t)throw Error('No preview')
    this.w=this.pending.next;this.commands.push(this.pending.cmd);this.cancel()
  }
  run(h,near=-1){this.cancel();advance(this.w,h,near)}
  rewind(t){
    if(!Number.isSafeInteger(t)||t<this.base.t||t>this.w.t)throw Error('Invalid rewind')
    this.cancel()
    this.commands=this.commands.filter(x=>x.t<t)
    const w=structuredClone(this.base)
    for(const cmd of this.commands){advance(w,cmd.t-w.t);step(w,w.teams[cmd.id].route,cmd)}
    this.w=advance(w,t-w.t)
  }
  save(){return JSON.stringify({base:this.base,commands:this.commands,w:this.w})}
  static open(raw){
    const {base,commands,w}=JSON.parse(raw)
    if(w.schema!=='world.3'||!ports[w.c.depth])throw Error('Unsupported world')
    const s=new Session(base);s.commands=commands;s.w=w
    const before=JSON.stringify(w)
    s.rewind(w.t)
    if(JSON.stringify(s.w)!==before)throw Error('Replay mismatch')
    return s
  }
}
export function duel(seed=1847) {
  const w=create(seed,2,{routes:[{...routes[0],prior:1}],nests:false,growth:0,size:3,
    capacity:[[5000,3000]],hours:12})
  for(const a of w.teams){a.until=0;a.risk=3}
  return w
}


// Whitelist for 06. No references into the world or other captains' plans.
export function notebook(w,id) {
  const a=w.teams[id]
  return structuredClone({id:a.uid,seconds:w.t*3600,phase:a.phase,reason:a.reason,
    route:w.c.routes[a.route]?.id??null,
    records:Object.entries(a.memory).map(([i,m])=>({route:w.c.routes[i].id,seconds:m.t*3600,
      units:m.stock,nest:m.nest,traceSeconds:m.trace==null?null:m.trace*3600})),
    contacts:Object.entries(a.contacts).map(([j,t])=>({team:w.teams[j].uid,seconds:t*3600})),
    events:a.journal})
}
