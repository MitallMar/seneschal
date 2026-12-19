// Stage 2. No dependencies. This module owns the physical examples.
// The map UI receives stamped strokes only. These are authored route reports,
// not a request for a shortest path or a Godot navigation graph.
const DAY=86400, YEAR=365*DAY, BASE=10*YEAR+8*3600
const copy=x=>structuredClone(x)
function need(value,message='Недоступное действие'){if(!value)throw Error(message);return value}
function clamp(x,a=0,b=1){return Math.max(a,Math.min(x,b))}
function roll(...args) {
  let n=2166136261
  const key=args.join('/')
  for(let i=0;i<key.length;i++)n=Math.imul(n^key.charCodeAt(i),16777619)
  n^=n>>>16;n=Math.imul(n,0x7feb352d);n^=n>>>15;n=Math.imul(n,0x846ca68b)
  return ((n^n>>>16)>>>0)/4294967296
}
function lengthOf(line){return line.slice(1).reduce((s,p,i)=>s+Math.hypot(p[0]-line[i][0],p[1]-line[i][1]),0)}
function heading(line){
  const [x,y]=line[0], [u,v]=line.at(-1)
  return (Math.round(Math.atan2(v-y,u-x)*180/Math.PI)+360)%360
}
const delta=(x,y)=>Math.abs((x-y+540)%360-180)
const rotate=(p,a,k=1)=>{
  const t=a*Math.PI/180
  return [Math.round(k*(p[0]*Math.cos(t)-p[1]*Math.sin(t))),Math.round(k*(p[0]*Math.sin(t)+p[1]*Math.cos(t)))]
}
const TIERS={
  top:{title:'Верх · I–II',road:365*40,threat:21,change:0},
  middle:{title:'Средние · III–V',road:120,threat:7,change:.14},
  deep:{title:'Глубина · VI–IX',road:21,threat:2,change:.42},
  limit:{title:'Предел · X+',road:2,threat:.5,change:.74}
}
const MAPS={amethyst:'Аметистовое озеро',amber:'Янтарное озеро',azure:'Лазурное озеро'}
const ROUTES={inner:'Прямой спуск',arc:'Внешняя дуга',neck:'Перешеек',west:'Западный ход',east:'Восточный ход',spur:'Боковая ниша'}
const MARKS={
 amethyst:['Кострище','Слияние','Зарубка','Аметистовый берег','Сухая ниша'],
 amber:['Кострище','Седловина','Белый зуб','Янтарный берег','Карман у осыпи'],
 azure:['Дозор','Колено','Раздвоение','Лазурный берег','Ниша дозора']
}
// Coordinates are cell indices (east,south) on Cavern14. The other traces
// approximate the bearings in tools/confluence.py. Sample geometry only.
function terrain(map){
  const names=MARKS[map]
  const defs={
    amethyst:[
      [[154,71],[155,81],[150,90],[150,102],[153,104],[159,106],[163,106]],
      [[154,71],[166,79],[177,85],[176,95],[163,106]],
      [[163,106],[165,111],[166,116],[165,119],[160,124],[158,129],[158,132]],
      [[158,132],[154,128],[150,124],[146,122],[142,122],[139,123],[135,128],[134,132],[134,138],[135,142],[137,145],[141,148],[146,148],[151,146]],
      [[158,132],[163,128],[171,124],[176,123],[180,124],[186,126],[189,129],[190,133],[189,137],[185,142],[177,147],[171,150],[166,151],[163,148],[158,146],[151,146]],
      [[163,106],[150,102],[141,110],[134,115]]],
    amber:[
      [[154,71],[138,71],[123,65],[125,56],[132,53]],
      [[154,71],[167,67],[171,56],[157,48],[145,47],[132,53]],
      [[132,53],[134,43],[131,33]],
      [[131,33],[128,18],[140,9],[153,14],[161,19],[158,28]],
      [[131,33],[143,34],[154,36],[158,28]],
      [[132,53],[125,56],[118,44],[112,35]]],
    azure:[
      [[65,134],[55,131],[44,129],[34,117]],null,
      [[34,117],[29,112],[25,106]],
      [[25,106],[10,111],[7,99],[15,88],[18,77],[21,67],[28,62]],
      [[25,106],[40,104],[36,91],[32,76],[28,62]],
      [[34,117],[38,125],[28,131]]]
  }
  const ends=[[0,1],[0,1],[1,2],[2,3],[2,3],[1,4]]
  const cues=['три медные скобы','сдвоенный выступ','насечка с полумесяцем','ободок слюды','след копоти']
  const places=names.map((name,i)=>({name,mark:cues[i],stable:[0,2,3].includes(i)}))
  const edges={}
  defs[map].forEach((raw,i)=>{
    if(!raw)return
    const [a,b]=ends[i],k=Object.keys(ROUTES)[i]
    const line=raw.map(([x,y])=>[(x-raw[0][0])*2.5,(y-raw[0][1])*2.5])
    edges[k]={k,a,b,line,metres:Math.round(lengthOf(line)),angle:heading(line)}
  })
  return {edges,places}
}
const mouths=(g,pos)=>Object.values(g.edges).filter(e=>e.a===pos||e.b===pos)
const other=(e,p)=>p===e.a?e.b:e.a
function obstacle(s,k){
  if(s.epoch===0||s.tier==='top')return 0
  if(s.epoch===1){
    if(k==='west'&&s.hidden.variant!=='B')return .36
    if(k==='east'&&s.hidden.variant==='B')return .23
    if(k==='east'&&s.hidden.variant==='C')return .83
    return 0
  }
  if(k==='inner'||k==='neck')return 0
  return roll(s.seed,s.map,s.epoch,s.hidden.variant,k,'rock')<TIERS[s.tier].change?.58:0
}
// A short observation must not encode distant cost, endpoint, or bend.
function cutLine(line,metres){
  const out=[line[0]]
  for(let i=1;i<line.length;i++){
    const [x,y]=line[i-1],[u,v]=line[i],d=Math.hypot(u-x,v-y)
    if(d>=metres){
      out.push([x+(u-x)*metres/d,y+(v-y)*metres/d]);break
    }
    out.push(line[i]);metres-=d
  }
  return out
}
function observe(s,k,pos,short=false){
  const g=terrain(s.map),e=need(g.edges[k])
  need(e.a===pos||e.b===pos,'Нет такого устья здесь')
  const reverse=pos===e.b, start=g.places[pos], dest=g.places[other(e,pos)]
  const obstruction=obstacle(s,k)
  const distance=obstruction?Math.round(e.metres*(reverse?1-obstruction:obstruction)):Infinity
  const budget=short?60:Infinity
  const metres=Math.min(e.metres,budget,distance)
  const state=obstruction&&distance<=budget?'blocked':metres<e.metres?'bend':'open'
  const path=reverse?[...e.line].reverse().map(p=>p.map((x,i)=>x-e.line.at(-1)[i])):e.line
  const line=state==='open'?path:cutLine(path,metres)
  return {k,from:start.name,startMark:start.mark,to:state==='open'?dest.name:null,
    mark:state==='open'?dest.mark:null,state,metres,angle:heading(line),line:copy(line),reverse,
    reason:state==='open'?'Пройдено от знака до знака':state==='blocked'?'На месте видны плиты поперёк хода':'За поворотом ход продолжается'}
}
const PERIODS={place:Infinity,pattern:Infinity,ore:14,trace:3,warning:1,request:2}
function condition(n,now,tier){
  const age=Math.max(0,now-n.at)/DAY
  const life=n.kind==='road'?TIERS[tier].road:n.kind==='threat'?TIERS[tier].threat:
    n.kind==='place'&&!n.stable?TIERS[tier].road:PERIODS[n.kind]??20
  return {fresh:age<=life,age:Math.floor(age),life:life===Infinity?null:life}
}
function moveTime(s,seconds,charge=0){
  need(Number.isInteger(seconds)&&seconds>=0&&s.coins>=charge)
  s.t+=seconds;s.coins-=charge
}
function noteEvent(s,text){s.events.push({t:s.t,text})}
function surroundings(s,pos){
  const g=terrain(s.map)
  return {place:copy(g.places[pos]),mouths:mouths(g,pos).map(e=>e.k)}
}
