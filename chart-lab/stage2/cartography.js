// The renderer accepts one public sheet. Layout uses the relative vectors and
// landmark signatures on that sheet. There is deliberately no terrain lookup.
const VIOLET='#c9a9fc',MINT='#86e4ca',GOLD='#f1c47e',PALE='#f1ead6',CORAL='#ff9882'
function layout(sheet){
  const {roads,places}=sheet
  const positions=new Map(),edges=[],isolated=[]
  const startOf=n=>n.startMark||n.from
  const endOf=n=>n.state==='open'?(n.mark||n.to):null
  const pending=roads.filter(n=>n.line?.length)
  let island=0
  while(pending.length){
    let idx=pending.findIndex(n=>positions.has(startOf(n))||positions.has(endOf(n)))
    if(idx<0)idx=0
    const n=pending.splice(idx,1)[0],a=startOf(n),b=endOf(n)
    const vec=n.line.at(-1)
    if(!positions.has(a)){
      const dest=positions.get(b)
      if(!dest&&island>0)isolated.push(a)
      positions.set(a,dest?[dest[0]-vec[0],dest[1]-vec[1]]:[45*island,130*island++])
    }
    const [x,y]=positions.get(a)
    const line=n.line.map(([u,v])=>[x+u,y+v])
    if(b&&!positions.has(b))positions.set(b,line.at(-1))
    edges.push({n,line})
  }
  for(const n of places){
    if(positions.has(n.mark))continue
    isolated.push(n.mark)
    positions.set(n.mark,[island%2*45,110*island++])
  }
  if(sheet.pin?.mark&&!positions.has(sheet.pin.mark)){
    isolated.push(sheet.pin.mark)
    positions.set(sheet.pin.mark,[0,100*island++])
  }
  return {edges,positions,isolated}
}
function pageOf(b,kind,key){
  const rows=Object.values(b.rows)
  if(kind==='eyes'){
    const front=b.away?.eyes
    const roads=front||b.sight.glimpses||[]
    return {roads,places:[],pin:front?null:b.sight.place,overview:true,trip:b.trip}
  }
  const places=[...new Map(b.records.filter(n=>n.kind==='place').map(n=>[n.mark,n])).values()]
  const roads=rows.map(r=>r.chosen)
  const focus=b.rows[key]
  const compare=focus?.list.filter(n=>n.id!==focus.chosen.id&&
    (n.foreign||n.state==='blocked'||n.state==='bend'||Math.abs(n.metres-focus.chosen.metres)>focus.chosen.metres*.25||
    delta(n.angle,focus.chosen.angle)>24)).slice(-3)||[]
  const pin=kind==='captain'&&!b.lost?b.sight.place:null
  return {roads,places,compare,pin,trip:kind==='archive'?b.archiveTrip:b.trip}
}
function drawSheet(canvas,sheet,key,{small=false,zoom=1,pan=[0,0]}={}){
  const W=960,H=small?470:558
  const ratio=small?1:1.75,ctx=canvas.getContext('2d')
  canvas.width=W*ratio;canvas.height=H*ratio
  ctx.scale(ratio,ratio)
  const {edges,positions,isolated}=layout(sheet)
  let seed=414
  function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
  const rotateP=([x,y])=>[y,-x]
  const points=[...edges.flatMap(q=>q.line),...positions.values()].map(rotateP)
  if(!points.length)points.push([0,0])
  const ranges=[0,1].map(k=>[Math.min(...points.map(p=>p[k])),Math.max(...points.map(p=>p[k]))])
  const [dx,dy]=ranges.map(([a,b])=>b-a)
  const unit=Math.min(small?6:5.1,(W-(small?168:280))/Math.max(dx,1),(H-(small?148:190))/Math.max(dy,1))
  const offset=ranges.map(([a,b],i)=>(i?H:W)/2-(b+a)/2*unit)
  const pixels=p=>rotateP(p).map((a,i)=>a*unit+offset[i])
  const stroke=(path,color,width=1,dash=[])=>{
    ctx.beginPath();for(const [x,y] of path)ctx.lineTo(x,y)
    ctx.lineWidth=width;ctx.strokeStyle=color;ctx.setLineDash(dash);ctx.stroke();ctx.setLineDash([])
  }
  const dot=(x,y,r,fill,line=null,w=1)=>{
    ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2)
    if(fill){ctx.fillStyle=fill;ctx.fill()}
    if(line){ctx.lineWidth=w;ctx.strokeStyle=line;ctx.stroke()}
  }
  function textAt(x,y,str,color=PALE,size=16,align='center',serif=false){
    ctx.save();ctx.lineJoin='round'
    ctx.font=serif?'italic '+size+'px Georgia':'600 '+size+'px Segoe UI'
    ctx.textAlign=align;ctx.textBaseline='middle'
    ctx.strokeStyle='#09181eee';ctx.lineWidth=5;ctx.strokeText(str,x,y)
    ctx.fillStyle=color;ctx.fillText(str,x,y)
    ctx.restore()
  }
  const color=n=>n.state==='blocked'?CORAL:n.foreign?VIOLET:n.trip!==sheet.trip&&n.trip!==undefined?GOLD:MINT
  const bg=ctx.createRadialGradient(W/2,H/2,80,W/2,H/2,610)
  bg.addColorStop(0,'#1b3034');bg.addColorStop(1,'#0b181e')
  ctx.fillStyle=bg;ctx.fillRect(0,0,W,H)
  ctx.save()
  ctx.translate(W/2+pan[0],H/2+pan[1]);ctx.scale(zoom,zoom);ctx.translate(-W/2,-H/2)
  ctx.lineJoin=ctx.lineCap='round'
  const known=edges.filter(q=>!q.n.foreign&&q.n.state!=='entry')
  const locations=new Map()
  for(const {n} of edges){
    if(!n.foreign)locations.set(n.startMark||n.from,n.from)
    if(!n.foreign&&n.mark&&n.state==='open')locations.set(n.mark,n.to)
  }
  for(const p of sheet.places)locations.set(p.mark,p.to)
  if(sheet.pin)locations.set(sheet.pin.mark,sheet.pin.name)
  function rim(col,w,ribbon){
    for(const {line} of known)stroke(line.map(pixels),col,ribbon+w*2)
    for(const [mark] of locations){
      const p=positions.get(mark)
      if(!p)continue
      const [x,y]=pixels(p)
      const radius=mark==='ободок слюды'?60:mark==='три медные скобы'?48:24
      const border=[]
      for(let j=0;j<=96;j++){
        const a=2*Math.PI*j/96
        const n=radius*(1+Math.cos(a*3+1)*.09+Math.sin(a*7)*.055+Math.sin(a*17)*.032)+w
        border.push([x+n*Math.cos(a),y+n*Math.sin(a)*.95])
      }
      ctx.fillStyle=col;ctx.beginPath()
      for(const [u,v] of border)ctx.lineTo(u,v)
      ctx.fill()
    }
  }
  const ribbon=small?33:clamp(unit*8,18,30)
  if(!small){
    for(let i=7;i>=1;i--){
      rim('#476055',i*9,ribbon)
      rim('#15292e',i*9-.9,ribbon)
    }
  }
  rim('#2a4343',6,ribbon);rim('#8b957c',2,ribbon);rim('#395454',.6,ribbon)
  for(const [mark] of locations)if(mark==='ободок слюды'&&positions.has(mark)){
    const [x,y]=pixels(positions.get(mark))
    ctx.save();ctx.translate(x+15,y+2)
    ctx.beginPath();ctx.ellipse(0,0,29,39,.33,0,Math.PI*2)
    ctx.fillStyle='#534d78';ctx.fill();ctx.clip()
    for(let i=-40;i<42;i+=5)for(let j=-38;j<36;j+=16)stroke([[j+random()*5,i],[j+8,i-1],[j+13,i]],'#c5b6ec6f',.75)
    ctx.restore()
  }
  if(!small){
    for(let j=0;j<11000;j++){ctx.fillStyle=j%2?'#e4d7ab0e':'#07141c25';ctx.fillRect(random()*W,random()*H,1.4,1.6)}
    for(let x=28;x<W;x+=56)stroke([[x,0],[x,H]],'#b8c5ac16',1)
    for(let y=16;y<H;y+=56)stroke([[0,y],[W,y]],'#b8c5ac16',1)
    for(let x=28;x<W;x+=112)for(let y=16;y<H;y+=112){
      stroke([[x-3,y],[x+3,y]],'#bfcab145');stroke([[x,y-3],[x,y+3]],'#bfcab145')
    }
  }
  for(const n of sheet.compare||[]){
    const q=positions.get(n.startMark||n.from)
    if(!q)continue
    const path=n.line.map(([x,y])=>pixels([x+q[0],y+q[1]]))
    stroke(path,n.foreign?VIOLET:'#e8ab85b0',2,[1,7])
    const [x,y]=path.at(-1)
    dot(x,y,6,'#16242b',n.foreign?VIOLET:GOLD,1.3)
    if(n.state==='blocked'){dot(x,y,11,'#3f2725',CORAL,1.5);textAt(x,y,'×',CORAL,19)}
  }
  const hits=[],labels=[],flags=[]
  for(const {n,line} of edges){
    const path=line.map(pixels),tone=color(n),active=n.k===key
    const dash=n.foreign?[2,8]:(!sheet.overview&&n.trip!==sheet.trip)?[10,7]:[]
    if(sheet.guide?.includes(n.k)){
      stroke(path,'#e69a2460',23)
      stroke(path,'#ffde87',11)
    }else if(active)stroke(path,tone+'33',16)
    stroke(path,'#08151cd9',small?13:6,dash);stroke(path,tone,small?7:active?4:3,dash)
    hits.push({k:n.k,path})
    if(sheet.alerts?.[n.k]){
      const [x,y]=path[Math.max(1,Math.floor((path.length-1)/3))]
      dot(x,y,15,'#452821',CORAL,2)
      textAt(x,y,'!',CORAL,22)
      // Treat the flag as a label obstacle even on tiny polylines.
      flags.push({x,y,w:36,h:36})
    }
    if(['blocked','bend'].includes(n.state)){
      const [x,y]=path.at(-1);dot(x,y,13,'#1c2028',tone,2);textAt(x,y,n.state==='blocked'?'×':'?',tone,20)
    }
    if(!small&&n.state!=='entry'){
      const m=path[Math.floor(path.length/2)]
      labels.push({k:n.k,x:m[0],y:m[1],text:ROUTES[n.k],tone,sub:(n.claim==='deadend'?'тупик? · ':n.state==='blocked'?'завал · ':n.state==='bend'?'до изгиба · ':'≈ ')+n.metres+' м'})
    }
  }
  const taken=[...flags]
  const fits=(x,y,w,h)=>x-w/2>5&&x+w/2<W-5&&y-h/2>6&&y+h/2<H-6&&
    !(x<155&&y<158)&&!(y>H-69&&(x<315||x>790))&&
    !taken.some(r=>Math.abs(x-r.x)<(r.w+w)/2&&Math.abs(y-r.y)<(r.h+h)/2)
  for(const [mark] of locations){
    if(!positions.has(mark))continue
    const [x,y]=pixels(positions.get(mark))
    taken.push({x,y,w:42,h:42})
  }
  const place=(x,y,w,h,candidates)=>{
    for(const [dx,dy] of candidates)if(fits(x+dx,y+dy,w,h)){
      taken.push({x:x+dx,y:y+dy,w,h});return [x+dx,y+dy]
    }
    return [x,y+35]
  }
  for(const [mark,name] of locations){
    const p=positions.get(mark);if(!p)continue
    const [x,y]=pixels(p),here=sheet.pin?.mark===mark
    const col=here?MINT:mark==='ободок слюды'?VIOLET:GOLD
    if(here)dot(x,y,26,'#78e6cd14',MINT+'70')
    dot(x,y,small?20:14,'#102029',col,small?4:1.6)
    if(here)stroke([[x-7,y+6],[x,y-9],[x+7,y+6],[x,y+3],[x-7,y+6]],MINT,2)
    else if(mark==='три медные скобы'){
      stroke([[x-8,y+6],[x+3,y-9]],GOLD,1.8);stroke([[x+8,y+6],[x-3,y-9]],GOLD,1.8);stroke([[x-8,y+6],[x+8,y+6]],GOLD,1.8)
    }else stroke([[x,y-8],[x+6,y],[x,y+8],[x-6,y],[x,y-8]],col,1.6)
    if(!small){
      const pool=mark==='ободок слюды'?[[103,40],[-103,40],[100,-40],[-100,-40],[0,65],[0,-65]]:[[0,42],[0,-42],[-92,14],[92,-14],[0,73],[0,-73]]
      const [lx,ly]=place(x,y,Math.max(108,name.length*10),28,pool)
      textAt(lx,ly,name,here?MINT:PALE,19,'center',true)
    }
  }
  for(const q of labels.sort((a,b)=>Number(b.k===key)-Number(a.k===key))){
    const {x,y}=q
    const [u,v]=place(x,y,143,50,[[0,-59],[0,59],[-92,-40],[92,40],[100,-64],[-97,71],[-158,0],[158,0],[0,-104],[0,104]])
    stroke([[x,y],[u,v+(v>y?-20:24)]],q.tone+'aa',1)
    dot(x,y,3,q.tone)
    textAt(u,v-5,q.text,q.k===key?GOLD:'#eee8d8',16)
    textAt(u,v+15,q.sub,q.tone,14)
    hits.push({k:q.k,label:[u,v]})
  }
  ctx.restore()
  if(!small){
    ctx.save();ctx.translate(88,83)
    for(const r of [30,34,46])dot(0,0,r,null,'#d7c18955',.9)
    for(let i=0;i<32;i++){ctx.rotate(Math.PI/16);stroke([[0,35],[0,i%4?37:42]],'#d6c38b80',1)}
    for(let i=0;i<8;i++){
      const len=i%2?25:43
      ctx.beginPath();ctx.moveTo(0,-len);ctx.lineTo(6,0);ctx.lineTo(-6,0);ctx.closePath()
      ctx.fillStyle=i%2?'#8f9375':'#d7c291';ctx.fill()
      ctx.beginPath();ctx.moveTo(0,-len);ctx.lineTo(5,0);ctx.lineTo(0,0);ctx.closePath();ctx.fillStyle='#324444';ctx.fill()
      ctx.rotate(Math.PI/4)
    }
    dot(0,0,5,'#10252a','#e1bf85',1.5)
    for(const [x,y,s] of [[0,-57,'В'],[57,0,'Ю'],[0,57,'З'],[-57,0,'С']])textAt(x,y,s,'#e3cf9d',13)
    ctx.restore()
    if(edges.length){
      const m=unit*zoom>5?20:50,w=m*unit*zoom
      stroke([[30,H-30],[30,H-24],[30+w,H-24],[30+w,H-30]],'#d8ccab',1.5)
      stroke([[30+w/2,H-30],[30+w/2,H-24]],'#d8ccab',1.5)
      textAt(30,H-44,'0',PALE,14);textAt(30+w,H-44,m+' м',PALE,14)
    }
    if(isolated.length>0&&positions.size>1)textAt(W/2,H-23,'Отдельные точки без привязки',GOLD,15)
    if(!edges.length&&!positions.size)textAt(W/2,H/2,'Лист пуст',PALE,25,'center',true)
  }
  return (mx,my)=>{
    const x=(mx-W/2-pan[0])/zoom+W/2,y=(my-H/2-pan[1])/zoom+H/2
    for(const q of hits)if(q.label&&Math.abs(x-q.label[0])<78&&Math.abs(y-q.label[1])<24)return q.k
    for(const q of hits)if(q.path){
      const p=new Path2D()
      for(const [a,b] of q.path)p.lineTo(a,b)
      ctx.lineWidth=25
      if(ctx.isPointInStroke(p,x*ratio,y*ratio))return q.k
    }
    return null
  }
}
