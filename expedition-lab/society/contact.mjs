import {DAY,places,cap,event,draw,milestone,count,ring} from './common.mjs'
import {record,sighting} from './knowledge.mjs'
import {reserve} from './navigation.mjs'

export function observe(w,a,i){
  const s=w.sites[i],p=cap(w,a)
  const trace=s.trace&&s.trace.id!==a.id&&w.t-s.trace.t<48?s.trace.t:null
  const visit=a.id+'-'+a.trip+'-'+a.visits.length
  const previous=p.book[i]
  record(p.book,i,{t:w.t,stock:s.stock,nest:s.nest,trace},s.limit,{visit})
  const m=p.book[i]
  if(m.changed>(previous?.changed||0)){
    event(w,'revised',[a],'Поправка после пустых осмотров · видно '+s.stock+' ед.',i)
  }
  if(a.lastSighting!==w.t||a.lastI!==i){
    a.lastSighting=w.t;a.lastI=i
  }
  return m
}
function packet(p,i,at){
  const m=p.book[i]
  return {i,source:p.uid,who:p.name,observation:sighting(m),at}
}
function receive(w,a,note){
  const p=cap(w,a),{i,source,who,observation,at}=note
  if(at>w.t||observation.t>at||source===p.uid)return false
  if(record(p.book,i,observation,places[i].prior,{source,received:w.t})){
    p.known[i]=2
    event(w,'report',[a],who+' сообщает · '+observation.stock+' ед. · осмотр '+(w.t-observation.t)+' ч назад',i)
    if(observation.stock>0&&w.t-observation.t<=DAY*7)a.tip=w.t
    return true
  }
  return false
}
function fresh(p,skip=-1){
  let best=-1
  for(const k in p.book){
    const m=p.book[k]
    if(+k!==skip&&m.source==='self'&&(best<0||m.t>p.book[best].t))best=+k
  }
  return best
}
export function publish(w,a){
  if(!w.c.exchange)return
  const p=cap(w,a),i=fresh(p)
  if(i<0||p.book[i].t<=a.published)return
  if(draw(w.seed,a.id,w.t,70)>(p.aim===0?.19:.68))return
  const note=packet(p,i,w.t)
  a.published=note.observation.t
  ring(w.board,note,32)
  event(w,'post',[a],'Оставили сообщение у нанимателей',i)
}
export function hear(w,a){
  if(!w.c.exchange)return
  for(let k=w.board.length-1;k>=0;k--){
    const note=w.board[k]
    if(w.t-note.at>DAY*21)break
    if(note.at===w.t||note.at<=(a.heard??-1))continue
    if(receive(w,a,note))break
  }
  a.heard=w.t-1
}
function link(a,b,delta){
  a.relations[b.id]=Math.max(-5,Math.min(5,(a.relations[b.id]||0)+delta))
  b.relations[a.id]=a.relations[b.id]
}
function save(w,a,b,s){
  if(!w.c.mutual||b.phase!=='distress'||b.saved||a.phase!=='site'||a.stalled>w.t)return
  if(!reserve(s.i,a.dose,w.t-a.left,2,0,a.skills.ward).ok||(!a.medical&&!s.store))return
  const p=cap(w,a)
  if(p.aim!==2&&draw(w.seed,a.id,b.caseId,71,b.id)>.62+(a.relations[b.id]||0)*.05)return
  if(a.medical)a.medical--
  else {s.store--;count(w,'storeUse')}
  w.supplies.spent++
  const wounded=w.people[b.injured],helper=w.people[a.members.find(id=>w.people[id].skill===3)??a.leader]
  wounded.fit=w.t+2*DAY
  b.saved=true;a.help++;a.rep+=3
  // The rescue takes a full hour and can displace an intended extraction.
  a.stalled=w.t+1
  a.at=Math.max(a.at,w.t+1)
  helper.saves++;helper.trust++
  link(a,b,3)
  milestone(w,wounded,'rescued','Помощь пришла · '+helper.name,[helper.id])
  milestone(w,helper,'rescue','Помощь раненому · '+wounded.name,[wounded.id])
  event(w,'rescue',[a,b],helper.name+' перевязывает · '+wounded.name,s.i)
}
function meeting(w,a,b,s){
  event(w,'meet',[a,b],a.name+' и '+b.name+' · встреча',s.i)
  const x=cap(w,a),y=cap(w,b)
  const affinity=a.relations[b.id]||0
  if(a.phase==='distress'||b.phase==='distress')return
  if(w.c.mutual&&affinity>=0&&(x.aim===2||y.aim===2||affinity>=2)){
    a.ally=b.id;b.ally=a.id
    link(a,b,1)
    event(w,'ally',[a,b],'Договорились прикрывать друг друга',s.i)
  }else if(w.c.mutual&&s.stock<=1&&s.stock>0&&x.risk+y.risk>=5){
    const claimant=x.risk>y.risk?a:x.risk<y.risk?b:draw(w.seed,a.id,w.t,75,b.id)<.5?a:b
    const retreat=claimant===a?b:a
    retreat.yieldTo=claimant.id;retreat.disputes++
    link(a,b,-1)
    event(w,'clash',[a,b],claimant.name+' настаивает на своей очереди · спор за остаток',s.i)
    return
  }
  if(w.c.exchange&&affinity>=0){
    for(const [sender,target] of [[x,b],[y,a]]){
      const i=fresh(sender,s.i)
      if(i>=0&&w.t-sender.book[i].t<60*DAY)receive(w,target,packet(sender,i,w.t))
    }
  }
}
export function encounters(w,s,list){
  const now={}
  for(let j=0;j<list.length;j++){
    const a=list[j]
    for(let k=j+1;k<list.length;k++){
      const b=list[k],key=a.id+'-'+b.id
      now[key]=true
      if(!w.pairs[s.i][key])meeting(w,a,b,s)
    }
  }
  for(const a of list)if(a.phase==='distress'&&!a.saved){
    for(const b of list)save(w,b,a,s)
  }
  w.pairs[s.i]=now
}
