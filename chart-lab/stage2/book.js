// Notes are data, never pointers into a live area. A private entry id uses
// the writer's counter, so even a new public offer cannot count undisclosed notes.
const ROLES=[
 ['Тихон','Проводник',95,82,91,96,92,92],
 ['Рута','Передовая',82,96,72,83,74,95],
 ['Лада','Оберег',70,89,61,73,54,93],
 ['Бран','Замыкающий',62,75,47,51,59,68],
 ['Ива','Лекарь',68,86,52,55,48,76],
 ['Мир','Капитан',80,76,80,74,76,82]]
const SKILLS=['Память','Наблюдение','Картография','Направление','Расстояние','Перемены']
const PRESSURES={dark:'Мало света',rush:'Спешка',tired:'Усталость',poison:'Отравление',fight:'Стычка',ward:'Маг держит оберег'}
const MISTAKES={none:'По условиям',bearing:'Неверное направление',length:'Неверная длина',
  miss:'Пропущен ход',merge:'Разные залы приняты за один',duplicate:'Один зал нанесён дважды',
  loop:'Ложное замыкание',position:'Сбитая позиция',lost:'Потеря ориентации при отходе'}
const INKS={coal:['Уголь',0],ink:['Стойкие чернила',4],spell:['Магическая фиксация',12]}
function person(s,i){
  return i===0&&s.replaced?['Яра','Новый проводник',70,80,63,69,55,75]:ROLES[i]
}
function ability(s,i){
  const [name,role,...base]=person(s,i),p=s.conditions
  const busy=(i===2&&p.ward)?100:([1,4,10,14,18,8][i]+(p.fight?[12,8,24,34,41,20][i]:0))
  const lost=+p.dark*12 + +p.rush*9 + +p.tired*10 + +p.poison*13 + +p.fight*12
  const current=base.map((score,j)=>clamp(score-busy-lost-(j===1&&p.dark?10:0)-(j===0&&p.tired?7:0),0,100))
  return {name,role,base,current,busy}
}
function normalize(n){
  if(!n.reverse||n.state!=='open')return n
  return {...n,from:n.to,to:n.from,mark:n.startMark,startMark:n.mark,
    angle:(n.angle+180)%360,line:[...n.line].reverse().map(v=>v.map((a,j)=>a-n.line.at(-1)[j])),reverse:false}
}
function issue(s,who,paper,extra={}){
  const counter=s.writing||s
  const prefix=s.writing?'charts-party-'+s.patrolSerial+'-':'charts-'
  const code=prefix+who+'-'+(counter.counts[who]=(counter.counts[who]||0)+1)
  const n=copy({at:s.t,trip:s.trip,kind:'road',source:who,root:code,ink:s.ink,...paper,...extra,id:code})
  if(s.sheets[who])s.sheets[who].push(n)
  return n
}
function receive(s,n,via){
  if(s.book.some(x=>x.id===n.id))return
  const row=copy({...n,received:s.t,via,edition:s.trip})
  s.book.push(row)
  if(n.kind!=='road')return
  const prior=s.picks[n.k]
  if(prior?.mode==='auto')delete s.picks[n.k]
  // A new obstruction invalidates a standing choice on receipt, never when
  // a disconnected scout writes it. Keep the original opinion in history.
  if(n.state==='blocked'&&(!n.foreign||n.origin==='contract')&&
    !s.book.some(m=>m.kind==='road'&&m.k===n.k&&m.at>n.at&&!m.foreign&&m.state==='open')&&
    !s.decisions.some(d=>d.mode==='stop'&&d.root===n.root&&d.k===n.k)){
    const hold={k:n.k,mode:'stop',id:n.id,root:n.root,trip:s.trip,t:s.t}
    s.picks[n.k]=hold;s.decisions.push(copy(hold))
  }else if(n.state==='open'&&!n.foreign&&prior?.mode==='stop'&&n.at>s.book.find(r=>r.id===prior.id).at){
    delete s.picks[n.k]
  }
}
function documentPlace(s,pos,ids,deliver=true){
  const p=observedPlace(s,pos)
  for(const i of ids){
    const who=person(s,i)[0]
    if(i===2&&s.conditions.ward&&!p.stable)continue
    if(s.sheets[who].some(n=>n.trip===s.trip&&n.kind==='place'&&n.mark===p.mark&&
      (!deliver||s.book.some(m=>m.id===n.id))))continue
    const n=issue(s,who,{kind:'place',mark:p.mark,to:p.name,stable:p.stable,gate:p.gate,
      reason:p.gate?'Спуск '+p.gate.number+'. От скобы до первой ступени '+p.gate.offset+' м.':i===2&&s.conditions.ward?'Здесь оберег успокоился. Узнала знак.':'Осмотр метки на стене'})
    if(deliver)receive(s,n,'Сверка на месте')
  }
}
function writeRoad(s,i,eye,root,fault,deliver=true){
  const skill=ability(s,i),p=s.conditions
  const [memory,notice,cart,direction,range,change]=skill.current
  const sample=label=>roll(s.seed,s.trip,root,skill.name,label)
  if(i===2&&p.ward)return null
  const forced=i===0&&fault!=='none'?fault:''
  if(forced==='miss'||(!forced&&sample('omit')>clamp((memory+notice+cart)/240+.19,.08,1)))return null
  const notes=[]
  let bearing=Math.round((sample('turn')-.5)*(100-direction)*.86)
  let scale=1+(sample('length')-.5)*(100-range)/168
  if(forced==='bearing')bearing=55
  if(forced==='length')scale=1.64
  let n=copy(eye)
  const previous=s.sheets[skill.name].filter(q=>q.kind==='place')
  const seen=previous.find(q=>q.mark===n.mark)
  const confused=[...previous].reverse().find(q=>q.mark!==n.mark&&q.mark!==n.startMark)
  if(n.state==='open'){
    if(forced==='merge'||(!forced&&confused&&sample('mix')>(.86+memory/620)))n.to=confused?.to||n.from
    if(forced==='duplicate'||(!forced&&seen&&sample('twice')>(.88+cart/720)))n.to=n.to+' · дальний'
    if(forced==='loop'){n.to=previous[0]?.to||n.from;notes.push('похож на знак начала пути')}
    if(forced==='merge')notes.push('узнал похожий свод')
    if(forced==='duplicate')notes.push('принял этот зал за новый')
    if(forced==='position')n.from=previous.find(q=>q.mark!==n.startMark)?.to||'Малая полка'
    if(forced==='lost'){bearing=145;n.from='Неизвестный уступ';n.to='Незнакомый зал'}
    if(!forced&&sample('mark')>(.55+notice/155))n.mark=null
  }else if(n.state==='blocked'&&sample('change')<change/100)notes.push('свежий скол')
  if(Math.abs(bearing)>20)notes.push('компас качался')
  if(scale<.8||scale>1.2)notes.push('сбился со счёта шагов')
  n.angle=(eye.angle+bearing+360)%360
  n.metres=Math.round(eye.metres*scale)
  n.line=eye.line.map(v=>rotate(v,bearing,scale))
  n.reason+='. '+(notes.length?notes.join(', '):'Счёт шагов и приметы.')
  const record=issue(s,skill.name,n,{root,conditions:copy(p),skill:skill.current,quality:Math.round((memory+cart+range+change)/4)})
  if(deliver)receive(s,record,'Сверка в пути')
  return record
}
function perceive(s,eye,ids,deliver=true,fault='none'){
  const root=s.writing?'charts-patrol-'+s.patrolSerial+'-'+(++s.writing.pass):'charts-pass-'+s.trip+'-'+(++s.pass)
  const result=[]
  for(const i of ids){
    const n=writeRoad(s,i,eye,root,fault,deliver)
    if(n)result.push(n)
  }
  return result
}
function fadedInBook(s){return s.book.filter(n=>s.faded[n.id]).length}
function usable(s){return s.book.filter(n=>!s.faded[n.id])}
function anchors(records){
  const byMark={}
  for(const n of records)if(n.kind==='place'&&n.mark&&!n.foreign)byMark[n.mark]=n.to
  return byMark
}
function anomalies(n,refs){
  const issues=[]
  if(n.mark&&refs[n.mark]&&refs[n.mark]!==n.to)issues.push('У этого знака другое имя')
  if(n.startMark&&refs[n.startMark]&&refs[n.startMark]!==n.from)issues.push('Не совпадает отправная метка')
  if(n.from===n.to&&n.mark&&n.startMark!==n.mark)issues.push('Петля соединяет разные знаки')
  return issues
}
function signs(a,b,cart){
  const conflict=[]
  const end=a.claim==='deadend'?a:b.claim==='deadend'?b:null
  const other=end===a?b:a
  if(end&&end.startMark===other.startMark&&other.at>end.at&&other.metres>end.metres&&other.state!=='blocked')
    conflict.push('Прошли дальше отметки «тупик»')
  if(a.state!==b.state&&a.state!=='bend'&&b.state!=='bend')
    conflict.push((a.trip!==b.trip&&Math.abs(a.at-b.at)>=DAY)?'Возможна перемена между выходами':'Разные показания о проходе')
  if(a.state!=='open'||b.state!=='open')return conflict
  if(a.mark&&b.mark&&a.mark!==b.mark)conflict.push('Разные метки прибытия')
  if(a.to!==b.to||a.from!==b.from)conflict.push('Подписи расходятся')
  if(delta(a.angle,b.angle)>42-cart*.30)conflict.push('Расходятся направления')
  if(Math.abs(a.metres-b.metres)/Math.max(1,a.metres,b.metres)>.55-cart*.004)conflict.push('Расходятся длины')
  return conflict
}
// Rank by freshness, observation quality and provenance. Retellings share one
// root and cannot outvote independent passes. A picked alternative is retained.
function collate(s,records=usable(s),cart=s.cart){
  const refs=anchors(records),groups={}
  for(const n of records){
    if(n.kind!=='road')continue
    ;(groups[n.k]??=[]).push(normalize(n))
  }
  const rows={}
  for(const [k,list] of Object.entries(groups)){
    const decision=s.picks[k]||{mode:'auto'}
    const score=n=>{
      const age=Math.max(0,(s.t-n.at)/DAY)
      return (n.quality??60)+(n.foreign?0:24)+(n.state==='bend'?-10:0)
        -(condition(n,s.t,s.tier).fresh?0:90)-Math.min(age,10)-anomalies(n,refs).length*cart*.45
    }
    const best=[...list].sort((a,b)=>score(b)-score(a)||b.at-a.at)[0]
    const chosen=list.find(n=>n.id===decision.id)||best
    const reasons=new Set(list.flatMap(n=>[...anomalies(n,refs),...signs(chosen,n,cart)]))
    const sourcesWithOpening=list.filter(n=>n.state==='open')
    const visibleMark=chosen.mark&&refs[chosen.mark]
    if(visibleMark&&chosen.to!==visibleMark&&Object.values(refs).includes(chosen.to))
      reasons.add('Одинаковое имя у разных знаков')
    if(sourcesWithOpening.some(n=>n.to!==chosen.to&&n.mark&&n.mark===chosen.mark))reasons.add('Один знак нанесён дважды')
    if(list.some(n=>n.to&&n.to===records.find(q=>q.kind==='place')?.to&&n.mark!==records.find(q=>q.kind==='place')?.mark))reasons.add('Знак не замыкает путь к стоянке')
    const roots=new Set(list.map(n=>n.root))
    const actual=list.filter(n=>(!n.foreign||n.origin==='contract')&&n.state!=='bend'&&!n.original)
      .sort((a,b)=>b.at-a.at)[0]
    const stop=actual?.state==='blocked'?actual:null
    if(stop&&chosen.state==='open')reasons.add('Последний прямой осмотр обнаружил завал')
    const disputed=decision.mode==='doubt'||(!!stop&&chosen.state==='open')||(decision.mode==='auto'&&reasons.size>0)
    rows[k]={k,list,chosen,decision,stop,reasons:[...reasons],disputed,independent:roots.size,
      age:condition(chosen,s.t,s.tier),repeated:list.filter(n=>n.foreign).length-new Set(list.filter(n=>n.foreign).map(n=>n.root)).size}
  }
  return rows
}
function decide(s,k,mode,id){
  const row=need(collate(s)[k])
  need(['auto','doubt','trust','expert','correct'].includes(mode))
  let n=need(row.list.find(n=>n.id===(id||row.chosen.id)))
  if(mode==='expert'||mode==='correct'){
    const refs=anchors(usable(s))
    if(mode==='expert'){
      moveTime(s,600,6)
      const candidates=row.list.filter(x=>x.state===n.state&&Math.abs(x.at-n.at)<DAY)
      // Compare all measurements within a pass, but allow a single vote
      // for that pass, including its commercial copies and corrections.
      const roots=new Map()
      for(const x of candidates){
        if(!roots.has(x.root))roots.set(x.root,[])
        roots.get(x.root).push(x)
      }
      const distance=(x,y)=>Math.min(60,delta(y.angle,x.angle))+Math.min(60,Math.abs(y.metres-x.metres))
      const cost=x=>anomalies(x,refs).length*200+(100-(x.quality||40))+
        [...roots.values()].reduce((r,group)=>r+group.reduce((sum,y)=>sum+distance(x,y),0)/group.length,0)/roots.size
      n=candidates.sort((a,b)=>cost(a)-cost(b))[0]||n
    }
    const fixed={...n,from:refs[n.startMark]||n.from,to:refs[n.mark]||n.to,
      original:n.id,reason:'Сверены метки. Основа — '+n.source+'. '+n.reason}
    if(mode==='correct')need(anomalies(n,refs).length,'Нет опорной метки для исправления')
    const who=mode==='expert'?'Картограф':'Капитан'
    n=issue(s,who,fixed,{source:who})
    receive(s,n,mode==='expert'?'Платная сверка':'Ручная правка')
  }
  const d={k,mode,id:['doubt','auto'].includes(mode)?null:n.id,t:s.t,trip:s.trip}
  s.picks[k]=d;s.decisions.push(copy(d))
  noteEvent(s,ROUTES[k]+' · '+({auto:'свести заново',doubt:'оставлено сомнение',trust:'принят лист '+n.source,expert:'завершена сверка',correct:'подпись сверена'})[mode])
}
function archive(s){
  // Both journals are append-only. A prefix is the exact historical slice,
  // even when an older observation reaches the book in a later expedition.
  const snap=copy({trip:s.trip,at:s.t,guide:person(s,0)[0],picks:s.picks,
    decisionCount:s.decisions.length,until:s.book.length,count:usable(s).length,cart:s.cart})
  s.versions.push(snap)
}
function edition(s,index){
  const v=need(s.versions[index])
  const before=v.ids?s.book.filter(n=>v.ids.includes(n.id)):s.book.slice(0,v.until)
  const records=before.filter(n=>!s.faded[n.id])
  const decisions=v.decisions||s.decisions.slice(0,v.decisionCount)
  return {at:v.at,trip:v.trip,records,decisions,rows:collate({...s,t:v.at,picks:v.picks},records,v.cart)}
}
function restoreEdition(s,index){
  const version=need(s.versions[index])
  s.picks={}
  for(const [k,row] of Object.entries(edition(s,index).rows)){
    s.picks[k]={mode:row.disputed?'doubt':'trust',id:row.chosen.id,k,t:s.t,trip:s.trip}
    s.decisions.push(copy(s.picks[k]))
  }
  s.decisions.push({mode:'restore',trip:s.trip,t:s.t,version:index})
  noteEvent(s,'Восстановлен выбор выхода '+version.trip+'. Новые свидетельства сохранены.')
}
