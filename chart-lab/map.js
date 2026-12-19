// The only geographical inputs are strokes and cell stamps in this view.
// Rotated field book: east up. Cell centres, 2.5 m per cell.
function drawChart(canvas,v,active,zoom=1,pan=[0,0]) {
  const W=960,H=570, unit=7.25
  const xy=([x,y])=>[(y-55)*unit+20,(197-x)*unit+11]
  const c=canvas.getContext('2d')
  canvas.width=W*2; canvas.height=H*2
  c.scale(2,2)
  const gold='#efbf77', jade='#79e0ca', rose='#ff937d', lilac='#c6adff', cream='#ede8d5'
  let r=873019
  function rand(){ r=(Math.imul(r,1664525)+1013904223)>>>0;return r/4294967296 }
  const stroke=(path,color,width=1,dash=[])=>{
    if(!path.length)return
    c.beginPath()
    for(const [x,y] of path)c.lineTo(x,y)
    c.strokeStyle=color;c.lineWidth=width;c.setLineDash(dash);c.stroke();c.setLineDash([])
  }
  function disk(x,y,r,fill,line,w=1){
    c.beginPath();c.arc(x,y,r,0,Math.PI*2)
    if(fill){c.fillStyle=fill;c.fill()}
    if(line){c.lineWidth=w;c.strokeStyle=line;c.stroke()}
  }
  function label(x,y,s,color=cream,size=16,align='center',serif=false){
    c.save()
    c.font=serif?'italic '+size+'px Georgia':'600 '+size+'px "Segoe UI",sans-serif'
    c.textAlign=align;c.textBaseline='middle'
    c.lineJoin='round';c.lineWidth=5;c.strokeStyle='#0c191ef5';c.strokeText(s,x,y)
    c.fillStyle=color;c.fillText(s,x,y)
    c.restore()
  }
  const gradient=c.createRadialGradient(510,290,70,475,285,600)
  gradient.addColorStop(0,'#192e33');gradient.addColorStop(1,'#0a161c')
  c.fillStyle=gradient;c.fillRect(0,0,W,H)
  c.save()
  c.translate(480+pan[0],285+pan[1]);c.scale(zoom,zoom);c.translate(-480,-285)
  const rec=v.records
  const cells=Object.assign({},...rec.map(n=>n.cells||{}),v.vision?.cells||{})
  const paths=rec.filter(n=>n.line)
  const isBook=v.lens==='book'
  // Distance contours with a small deterministic ripple for ink hatching.
  const scale=3, w=W/scale,h=H/scale, field=new Float32Array(w*h).fill(200)
  const kind=new Uint8Array(w*h)
  for(const [id,value] of Object.entries(cells)){
    const [x,y]=xy([id%200,Math.floor(id/200)])
    for(let a=Math.round(x/scale)-1;a<=Math.round(x/scale)+1;a++)
      for(let b=Math.round(y/scale)-1;b<=Math.round(y/scale)+1;b++) if(a>=0&&a<w&&b>=0&&b<h){
        field[a+w*b]=0
        kind[a+w*b]=value
      }
  }
  for(const dir of [1,-1])for(let i=dir===1?w+1:field.length-w-2;i>w&&i<field.length-w-1;i+=dir) {
    if(i%w===0||i%w===w-1)continue
    field[i]=Math.min(field[i],field[i-dir]+1,field[i-w*dir]+1,field[i-(w+1)*dir]+1.414,field[i-(w-1)*dir]+1.414)
  }
  // Raster washes underneath vector strokes.
  const wash=document.createElement('canvas')
  wash.width=W;wash.height=H
  const ctx=wash.getContext('2d'), pixels=ctx.createImageData(W,H)
  for(let y=0;y<H;y++) for(let x=0;x<W;x++){
    const u=x/scale,vv=y/scale, i=Math.floor(u)+Math.floor(vv)*w
    if(i>=field.length-w-1 || i%w===w-1)continue
    const a=u%1,b=vv%1
    const dd=(1-b)*(field[i]*(1-a)+field[i+1]*a)+b*(field[i+w]*(1-a)+field[i+w+1]*a)
    const noise=Math.sin(x*.11+y*.08)+Math.sin(y*.19-x*.12)*.38+Math.sin(y*.034-x*.057)*1.25
    const d=dd*scale+noise*(.5+dd*.15)
    const grain=(rand()-.5)*16
    let rgb=[0,0,0],opacity=0
    const mat=kind[Math.round(u)+Math.round(vv)*w]
    if(d<2.8){
      opacity=248
      rgb=mat===2?[83,73,125]:mat===3?[8,17,20]:mat===5?[162,76,53]:v.vision?[54,110,110]:[66,85,83]
      if(mat===2&&Math.sin(y*1.1+Math.sin(x*.18))>.91 && Math.sin(x*.3+y)>.24)rgb=[151,141,196]
      if(d>1.45)rgb=[164,163,130]
    }else if(d<14){
      rgb=[32,49,50];opacity=233
      if((x+y*1.4+noise*5)%6<1.6)rgb=[79,92,81]
    }else if(d<90){
      rgb=[129,145,123];opacity=d%10<1?72-d*.72:0
    }
    const idx=4*(x+y*W)
    for(let l=0;l<3;l++)pixels.data[idx+l]=rgb[l]+grain
    pixels.data[idx+3]=opacity
  }
  ctx.putImageData(pixels,0,0)
  c.drawImage(wash,0,0)
  for(let x=20;x<W;x+=58) stroke([[x,0],[x,H]],'#bad7ba15',.9)
  for(let y=11;y<H;y+=58) stroke([[0,y],[W,y]],'#bad7ba15',.9)
  for(let x=20;x<W;x+=116)for(let y=11;y<H;y+=116){
    stroke([[x-3,y],[x+3,y]],'#bed1b345');stroke([[x,y-3],[x,y+3]],'#bed1b345')
  }
  for(let i=0;i<13000;i++){
    c.fillStyle=i%2?'#fff5ce10':'#06131926'
    c.fillRect(rand()*W,rand()*H,rand()*1.7,rand()*1.6)
  }
  c.lineCap=c.lineJoin='round'
  for(const n of paths){
    const sel=v.picks[n.k]===n.id, line=n.line.map(xy)
    const old=n.trip<v.trip
    const rumor=n.foreign||n.state==='doubt'
    const color=rumor||n.state==='dead'?lilac:old?gold:jade
    const dash=rumor||n.state==='dead'?[2,8]:old?[10,8]:[]
    if(n.k===active&&(sel||!isBook))stroke(line,color+'25',14)
    stroke(line,'#07131bc0',5.5,dash)
    stroke(line,color,sel||!isBook?3:2,dash)
    if(n.state==='dead'||n.state==='blocked'){
      const rocks=Object.keys(n.cells||{}).filter(i=>n.cells[i]===5).map(i=>xy([i%200,Math.floor(i/200)]))
      const [x,y]=rocks.length?[0,1].map(k=>rocks.reduce((s,p)=>s+p[k],0)/rocks.length):line.at(-1)
      if(n.state==='dead'&&paths.some(q=>q.k===n.k&&q.trip===3&&!q.foreign&&q.line.length>=4))continue
      if(n.state==='dead'){
        disk(x,y,12,'#201e2a',lilac,1.7)
        label(x,y,'?',lilac,18)
        continue
      }
      disk(x,y,10,'#301e1f',rose,1.3)
      stroke([[x-4,y+4],[x+4,y-4]],rose,2);stroke([[x-4,y-4],[x+4,y+4]],rose,2)
    }
  }
  function pin(x,y,shape,color){
    c.save();c.translate(x,y)
    disk(0,0,16,'#0c191e',color,1.5)
    if(shape==='camp') {
      stroke([[-9,6],[3,-9]],color,2);stroke([[9,6],[-3,-9]],color,2)
      stroke([[-8,6],[8,6]],color,2);stroke([[0,1],[0,6]],color,1.5)
    }else if(shape==='ore'){
      stroke([[0,-10],[6,-4],[4,5],[0,10],[-5,4],[-7,-4],[0,-10],[1,1],[6,-4]],color,1.6)
      stroke([[-6,-4],[1,1],[0,9]],color,1.5)
    }else{
      c.beginPath();c.moveTo(0,-10);c.lineTo(8,8);c.lineTo(0,4);c.lineTo(-8,8);c.closePath()
      c.fillStyle=color;c.fill()
    }
    c.restore()
  }
  const point=k=>rec.find(n=>n.k===k&&n.p)?.p
  if(point('camp')){
    const [x,y]=xy(point('camp'));pin(x,y,'camp',gold)
    label(x,y+43,'Стоянка',cream,21,'center',true)
  }
  if(point('lake')){
    const [x,y]=xy(point('lake'));pin(x,y,'ore',lilac)
    label(x+28,y-7,'Жила',cream,17,'left')
    label(788,433,'Аметистовое озеро',lilac,20,'center',true)
  }
  const neck=rec.find(n=>n.k==='neck')
  if(neck){
    const [x,y]=xy(neck.line[0])
    disk(x,y,5,'#132b32',jade,2)
    label(x-7,y+28,'Слияние',cream,17)
    label(465,208,'73 м',jade,15)
  }
  if(v.vision||neck){
    const [x,y]=xy(v.vision?.p||neck.line.at(-1))
    if(isBook&&v.trip===3||v.vision){
      disk(x,y,25,'#78e6cd14',jade+'70');pin(x,y,'party',jade)
    }else disk(x,y,6,'#162126',gold,2)
    label(x-6,y+42,v.vision?'Сейчас':'Зарубка',cream,17)
  }
  if(!rec.length&&!v.vision)label(480,275,'В этом выходе записей нет',cream,23,'center',true)
  const east=paths.some(n=>n.k==='east'),west=paths.some(n=>n.k==='west')
  for(const [k,show,x,y,str] of [['west',west,393,445,'Западный ход'],['east',east,387,116,'Восточный ход']]){
    if(!show) continue
    const tone=active===k?gold:'#b4bfb9'
    const n=paths.filter(n=>n.k===k).at(-1)
    const p=n.line[Math.min(n.line.length-1,3)]
    const [u,q]=xy(p)
    stroke([[x+75,y],[x+94,y],[u-7,q]],tone+'90',1.25)
    label(x,y-2,str,tone,19,'center',true)
    const picked=rec.find(n=>n.id===v.picks[k])
    const detail=picked?.metres?'≈ '+picked.metres+' м':n?.foreign?'чужая схема':null
    if(detail)label(x,y+20,detail,tone,14)
  }
  c.restore()
  // Fixed margin furniture does not move with the ink.
  c.save();c.translate(92,94)
  for(const radius of [34,38,53])disk(0,0,radius,null,'#d7c18955',.8)
  for(let i=0;i<32;i++){
    c.rotate(Math.PI/16)
    stroke([[0,39],[0,i%4?42:48]],'#d6c38b80',1)
  }
  for(let i=0;i<8;i++){
    const len=i%2?25:47
    c.beginPath();c.moveTo(0,-len);c.lineTo(6,0);c.lineTo(-6,0);c.closePath();c.fillStyle=i%2?'#8f9375':'#d7c291';c.fill()
    c.beginPath();c.moveTo(0,-len);c.lineTo(5,0);c.lineTo(0,0);c.closePath();c.fillStyle='#324444';c.fill()
    c.rotate(Math.PI/4)
  }
  disk(0,0,5,'#10252a','#e1bf85',1.5)
  for(const [x,y,s] of [[0,-65,'В'],[65,0,'Ю'],[0,65,'З'],[-65,0,'С']])label(x,y,s,'#e3cf9d',14)
  c.restore()
  const l=50/2.5*unit*zoom
  stroke([[35,529],[35,535],[35+l,535],[35+l,529]],'#d8ccab',1.6)
  stroke([[35+l/2,529],[35+l/2,535]],'#d8ccab',1.5)
  label(35,516,'0',cream,13);label(35+l/2,516,'25',cream,13);label(35+l,516,'50 м',cream,13)
}
