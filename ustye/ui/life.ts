import type { State } from '../sim/types'
import { caveStream } from './cavern'
import { lineUp } from '../sim/travel'

type Pen=CanvasRenderingContext2D
type Point=[number,number]
type Leg={x:number;y:number;vx:number;vy:number;to:number}
const W=1672,H=940,pi=Math.PI
const {sin,cos}=Math
const frac=(x:number)=>x-Math.floor(x)
const rand=(i:number)=>frac(sin(i*42.917+41.3)*72176.334)
const tile=(x:number,size:number)=>x-Math.floor(x/size)*size
const range=(n:number)=>Array.from({length:n},(_,i)=>i)
const road=(pts:Point[])=>{
  let length=0
  const legs:Leg[]=pts.slice(1).map(([x,y],i)=>{
    const [a,b]=pts[i],l=Math.hypot(x-a,y-b)
    length+=l
    return {x,y,vx:(x-a)/l,vy:(y-b)/l,to:length}
  })
  return {length,point:(d:number)=>{
    const p=legs.find(a=>a.to>=d)||legs.at(-1)!
    return [p.x+(d-p.to)*p.vx,p.y+(d-p.to)*p.vy,p.vx,p.vy]
  }}
}
const bridge=road([[65,519],[120,499],[200,484],[269,481],[394,509],[506,517],[616,518],[713,511],[751,501],[725,480]])
const fork:Point[]=[[892,532],[914,519],[966,491],[986,466],[1008,406],[1040,375],[1110,339],[1199,317]]
const south:Point[]=[[835,953],[829,898],[813,868],[762,799],[752,767],[767,721],[808,673],[854,614],[880,568]]
const hall=road([...south,...fork,[1221,296],[1200,269],[1155,246]])
const mine=road([[1155,246],[1201,268],[1225,293],[1217,315],[1301,298],[1376,278],[1421,255],[1451,228],[1516,136]])
const tavern=road([[516,519],[636,518],[755,511],[825,520],[872,536],[881,545],[854,606],[818,660],[764,719],[749,762],[769,800],[791,817],[914,795]])
const ford=road([[172,703],[269,675],[319,644],[345,612],[380,576],[419,539],[445,520],[484,517],[584,518],[714,512],[770,505]])
const village=road([[586,110],[635,143],[693,132],[734,116],[766,161],[808,181],[841,222],[833,245],[788,267],[721,273],[681,257]])
const river=road([[210,-15],[236,26],[300,90],[342,127],[325,199],[233,265],[178,289],[136,369],[138,455],[171,556],[155,642],[120,699],[168,759],[253,799],[325,837],[413,910],[416,962]])
const colours=[
  ['#ac5825','#673220','#ffcb6a'],['#435832','#1c3028','#e3ad53'],
  ['#893825','#451b19','#e9ae67'],['#304853','#1c2838','#79a9b5'],
  ['#584567','#312237','#dab992'],['#c98e29','#864a29','#ffe6a5'],
  ['#7b6952','#41342d','#e4c782'],['#27645b','#143733','#b5bd77']
]

export function walkers(s:State,ice:boolean){
  const paths=s.end?[]:lineUp(s).filter(({g,view:v})=>!g.active&&!g.missing&&!v.hold&&!v.stop).map(x=>x.view.job.members)
  const lit=['forge','homes','lab','loom','bath'].map(k=>Number(s.street[k as keyof State['street']].level>(k==='homes'?1:0))).join('')
  return `<canvas width="${W}" height="${H}" class="life" aria-hidden="true" data-pier="${s.deed?.plot==='pier'&&s.deed.opening>=0?1:0}" data-inhabitants="${paths.map(a=>a.join(',')).join('|')}" data-fires="${lit}" data-month="${ice?2:s.t>=3?1:0}"></canvas>`
}
const round=(p:Pen,x:number,y:number,r:number,c:string,h=r)=>{
  p.beginPath()
  p.ellipse(x,y,r,h,0,0,pi*2);p.fillStyle=c;p.fill()
}
const shape=(p:Pen,c:string,pts:number[])=>{
  p.beginPath();p.moveTo(pts[0],pts[1])
  for(let i=2;i<pts.length;i+=2)p.lineTo(pts[i],pts[i+1])
  p.closePath();p.fillStyle=c;p.fill()
}
const line=(p:Pen,c:string,n:number,a:number,b:number,x:number,y:number)=>{
  p.beginPath();p.moveTo(a,b);p.lineTo(x,y);p.lineWidth=n;p.strokeStyle=c;p.stroke()
}
function glow(col:string,fade:string){
  const lamp=document.createElement('canvas')
  lamp.width=lamp.height=84
  const p=lamp.getContext('2d')!
  const g=p.createRadialGradient(42,42,0,42,42,42)
  g.addColorStop(0,col);g.addColorStop(1,fade)
  p.fillStyle=g;p.fillRect(0,0,84,84)
  return lamp
}
let puff:HTMLCanvasElement|undefined,warm:HTMLCanvasElement|undefined
function traveller(p:Pen,roadway:typeof hall,d:number,pace:number,id:number,back:boolean,side:number,lantern:boolean){
  if(d<0||d>roadway.length)return
  const [x,y,a,b]=roadway.point(back?roadway.length-d:d)
  const direction=back?-1:1,dx=a*direction,dy=b*direction
  const phase=pace/20*2*pi,step=sin(phase),turn=Math.abs(dx)
  const [coat,shade,light]=colours[id%colours.length]
  const height=(.72+y*.00033)*([14,27].includes(id)?.87:id===3||id===12||id===25?1.09:1)
  p.save()
  p.globalAlpha=Math.min(1,d/18,(roadway.length-d)/18)
  p.translate(x-b*side,y+a*side);p.scale(dx<0?-height:height,height)
  p.lineCap='round'
  round(p,-3,0,10,'#170c0780',3.3)
  round(p,-2,0,7,'#29170b6e',2.4)
  // Two moving knees. Each planted boot travels backwards relative to the coat.
  for(const sign of [-1,1]){
    const f=sign*step,up=Math.max(0,sign*cos(phase))*2.7
    const leg=f*5.2*turn+sign*(1.9-turn),base=f*3*dy-up
    const foot=sign===1?'#392515':'#271d1a'
    line(p,foot,3.8,sign*1.6,-10,leg*.58+1.6,-5.7+base*.45)
    line(p,foot,3.3,leg*.58+1.6,-5.7+base*.45,leg,base-1.6)
    line(p,foot,2.4,leg-.7,base-1,leg+1.9,base-1)
  }
  p.translate(0,Math.abs(step)*.95-.4)
  const sway=-2.2-step*.8
  shape(p,'#321d17',[-6,-18,-2,-23,4,-21,6,-14,6,-6,-3,-5,-9,-6])
  shape(p,shade,[-5,-19,1,-22,4,-18,5,-7,-4,-6,-8,-7])
  shape(p,coat,[-4,-19,2,-22,4,-16,4,-8,sway,-7,sway-3,-9])
  line(p,light,1.3,-4,-18,3,-20)
  line(p,'#dfba78',.9,sway-2,-7,4,-8)
  const hand=3-step*2.9
  if(lantern){
    line(p,'#3b2b1f',1.8,hand+4,-13,hand+6,-1)
    p.drawImage(warm!,hand-10,-25,34,32)
    round(p,hand+5,-10,2.4,'#ffb32a',3);round(p,hand+5,-10,1.2,'#ffffcd',2)
  }
  line(p,shade,4,0,-18,hand,-12)
  line(p,coat,3,0,-18,hand,-12)
  round(p,hand+.7,-11,1.6,'#efbf87')
  // Frame pack, strap, hood, eye line and head.
  if(id%3!==2){
    round(p,-4.5,-15,3.9,'#432b21',5.7)
    round(p,-5,-16,3.4,'#90603a',4.2)
    line(p,'#c89b5d',1.4,-7.2,-17,-3.3,-17)
  }
  round(p,.3,-23,4.1,'#291c13',4.9)
  if(dy>-.68){
    round(p,1.5+turn,-22.3,2.55,'#d59a68',3.25)
    line(p,'#59301d',1,1.8,-23,3.6,-23)
  }
  shape(p,shade,[-4,-20,-4.5,-24,-1,-28.3,2.3,-27,4.6,-24,0,-23])
  shape(p,id%4===0?'#ab8664':coat,[-4.5,-22,-3.5,-25,-1.3,-27.5,2,-26,3,-24,-1,-24])
  line(p,light,1,-3.7,-25,-1,-27)
  p.restore()
}

function hearth(p:Pen,x:number,y:number,t:number,scale:number){
  for(let n=0;n<6;n++){
    const u=frac(n/6+t*.216)
    const w=scale*(12+u*51)
    const a=sin(u*8.6+t+x*.4)*u*7+u*23
    const px=x+a*scale,py=y-u*scale*53
    p.globalAlpha=.36*sin(pi*u)
    p.drawImage(puff!,px-w/2,py-w/2,w,w)
  }
  p.globalAlpha=1
}
function light(p:Pen,x:number,y:number,t:number,r:number){
  const f=1+sin(t*4.3+x)*.1+sin(t*12.5+y)*.08
  p.globalCompositeOperation='screen';p.globalAlpha=.55+.19*sin(t*7+x)
  p.drawImage(warm!,x-r*f,y-r*f,2*r*f,2*r*f)
  p.globalCompositeOperation='source-over';p.globalAlpha=.9
  shape(p,'#ffb128',[x-r*.14,y+3,x+sin(7*t)*5,y-f*r*.51,x+r*.1,y+1])
  round(p,x,y,r*.06,'#fffee2',r*f*.17);p.globalAlpha=1
}
function current(p:Pen,t:number,ice:boolean,pier:boolean){
  p.globalCompositeOperation='screen'
  for(let i=0;i<137;i++){
    const r=rand(i+8),d=tile(rand(i)*river.length+t*(18+22*r),river.length)
    const [x,y,a,b]=river.point(d)
    if(y>460&&y<560||pier&&y>=303&&y<=464)continue
    const span=y>553?108:45,offset=span*(rand(i+29)-.5)
    const cx=x+b*offset,cy=y-a*offset
    const glint=(sin(1.7*t+r*18+i)+1)/2
    p.globalAlpha=(ice?.38:.62)*glint*glint
    line(p,r<.68?'#c9e6d9':'#ffd691',.9+1.6*glint,cx,cy,cx+3+r*5,cy+sin(i)+2*a)
  }
  p.globalAlpha=1;p.globalCompositeOperation='source-over'
}
function sky(p:Pen,t:number,autumn:number){
  const ice=autumn===2
  const breeze=sin(t*.72)*12+cos(t*.32)*7
  const count=ice?138:autumn===1?52:24
  for(let i=0;i<count;i++){
    const r=rand(i+11),phase=t*(r+.55)+i*4.5
    const y=tile(rand(200+i)*H+t*((ice?25:38)+25*r),H+38)-18
    const x=tile(rand(i+6)*W+t*(17+22*r)+breeze*r+sin(phase)*17,W+50)-25
    const h=(.65+r*.88)*(ice?1.38:2.4)
    if(!ice&&y<180&&x>655&&x<1555)continue
    p.globalAlpha=(.28+.47*r)*Math.min(1,(y+18)/110)
    if(ice)round(p,x,y,h,'#fff9ee')
    else{
      p.save();p.translate(x,y);p.rotate(cos(phase)*1.5)
      const w=h*(.12+Math.abs(sin(phase*2.7))*.54)
      shape(p,i%4===0?'#b1521c':i%3===0?'#863d19':i%2===0?'#fac53f':'#e89717',[0,-h*1.6,-w,0,0,h,w,0])
      p.restore()
    }
  }
  p.globalAlpha=1
  const x=tile(t*64+260,3200)-90
  if(x>W+95)return
  for(let i=0;i<4;i++){
    const cx=x-i*44,cy=251-23*i+76*sin(cx*.003)+i*i*11
    const ang=sin(t*8.4+i*.52)*(sin(t*.59)>.2?1:.13)
    const lift=2+ang*5.2
    p.save()
    p.translate(cx,cy);p.rotate(-.16+sin(x*.004)*.26)
    p.globalAlpha=.58
    shape(p,'#170f11',[-6,0,-13,-lift-3,-5,-lift,-1,-1,1,-1,6,-lift,11,-lift-3,6,0,0,2])
    line(p,'#140c0a',2.4,1,-2,-1,5)
    p.restore()
  }
}
function stream(map:HTMLCanvasElement){
  const p=map.getContext('2d',{alpha:true})
  if(!p)return
  warm??=glow('rgba(255,157,53,.81)','rgba(251,127,33,0)')
  puff??=glow('rgba(255,238,216,.79)','rgba(230,216,190,0)')
  const data=map.dataset,month=Number(data.month),ice=month===2
  const lights=data.fires!.split('').map(v=>v==='1')
  const parties=(data.inhabitants||'').split('|').filter(Boolean).map(part=>part.split(',').map(Number))
  const smoke:Point[]=[[585,47],[703,180],[888,78],[1189,165],[879,687]]
  if(lights[0])smoke.push([1361,362],[1392,368])
  if(lights[1])smoke.push([496,109],[975,121])
  if(lights[2])smoke.push([1256,643])
  if(lights[3])smoke.push([475,395])
  if(lights[4])smoke.push([382,667])
  const fires:Point[]=[[1465,97],[1583,121],[1452,178],[1538,145],[920,769],[175,455],[258,452]]
  if(lights[0])fires.push([1346,427])
  const walks=[bridge,village,tavern,hall,...(lights[4]?[ford]:[])]
  const people=range(walks.length)
  return (t:number)=>{
    p.clearRect(0,0,W,H)
    current(p,t,ice,data.pier==='1')
    smoke.forEach(([x,y],i)=>hearth(p,x,y,t+x,ice?1.19:i<2?.83:.97))
    fires.forEach(([x,y],i)=>light(p,x,y,t+x,i<3||i===7?29:19))
    const cycle=(n:number,speed:number,trail:typeof mine,len:number,extra=0)=>tile(t*speed+n,trail.length+len+extra)
    for(const i of people){
      const road=walks[i],speed=10.4+i*1.28
      const step=cycle(263+i*537,speed,road,25,40)
      traveller(p,road,step,t*speed,i+5,!!(i%2),i%2?7:-4,ice&&i<3)
    }
    const actors:{d:number;way:typeof mine;id:number;pace:number;side:number;y:number}[]=[]
    for(const [n,group] of parties.entries()){
      const way=n%2===0?mine:hall
      const speed=17+(n%3)*1.5
      const start=cycle(264+n*222,speed,way,group.length*24,way===hall?150:115)
      for(const [i,id] of group.entries()){
        const d=start-i*23
        if(d>0&&d<way.length)actors.push({d,way,id,pace:t*speed+i*7,side:i%2?3:-3,y:way.point(d)[1]})
      }
    }
    actors.sort((a,b)=>a.y-b.y)
    for(const a of actors)traveller(p,a.way,a.d,a.pace,a.id,false,a.side,a.id%3===0||ice)
    sky(p,t,month)
  }
}

const limited=window.matchMedia('(prefers-reduced-motion: reduce)')
let frame=0,last=0,canvas:HTMLCanvasElement|undefined
let paint:((t:number)=>void)|undefined
function draw(t:number){
  if(!canvas||!paint||!canvas.isConnected||document.hidden||limited.matches)return
  if(t-last>=40){
    paint(t/1000);last=t
  }
  frame=requestAnimationFrame(draw)
}
export function attachLife(){
  cancelAnimationFrame(frame)
  const open=document.querySelector('dialog[open]')
  const el=(open||document).querySelector<HTMLCanvasElement>('.painting .life,.weather-surface')||undefined
  if(el!==canvas){
    canvas=el
    paint=canvas?canvas.classList.contains('weather-surface')?caveStream(canvas):stream(canvas):undefined
    last=0
  }
  if(canvas&&paint&&!limited.matches&&!document.hidden)frame=requestAnimationFrame(draw)
}
document.addEventListener('visibilitychange',attachLife)
limited.addEventListener('change',attachLife)

// Keep the same centre across visits to different dates. The panorama is a view,
// and never mutates the selected team, the season or a saved game.
let panX=.54,panY=.54,zoom=0
export function mountPan(){
  const view=document.querySelector<HTMLElement>('.pan-view')
  const map=view?.querySelector<HTMLElement>('.painting')
  const button=document.querySelector<HTMLButtonElement>('.panorama-zoom')
  if(!view||!map||!button){zoom=0;panX=.54;panY=.54;return}
  const sizes=[1,1.65,2.4]
  function update(){
    const z=sizes[zoom],px=panX*z-.5,py=panY*z-.5,keep=(k:number)=>Math.max(0,Math.min(z-1,k))
    view!.classList.toggle('zoomed',!!zoom)
    map!.style.transform=`translate(${-100*keep(px)}%,${-100*keep(py)}%) scale(${z})`
    button!.dataset.tip=button!.ariaLabel=zoom===2?'Вернуть общий вид':'Увеличить до '+Math.round(sizes[zoom+1]*100)+'%. Перемещайте вид мышью или пальцем.'
    button!.classList.toggle('restore',zoom===2)
  }
  function offset(dx:number,dy:number){
    const z=sizes[zoom],border=.5/z
    panX=Math.min(1-border,Math.max(border,panX+dx/z/view!.clientWidth))
    panY=Math.min(1-border,Math.max(border,panY+dy/z/view!.clientHeight))
    update()
  }
  button.addEventListener('click',()=>{
    zoom=(zoom+1)%sizes.length
    if(!zoom){panX=.54;panY=.54}
    update()
  })
  let x=0,y=0,id=-1
  view.addEventListener('pointerdown',e=>{
    if(!zoom||!e.isPrimary||e.button!==0)return
    x=e.clientX;y=e.clientY;id=e.pointerId
    view.setPointerCapture(id)
    view.classList.add('panning')
  })
  view.addEventListener('pointermove',e=>{
    if(!zoom||id!==e.pointerId||!view.hasPointerCapture(e.pointerId))return
    offset(x-e.clientX,y-e.clientY)
    x=e.clientX;y=e.clientY
  })
  view.addEventListener('lostpointercapture',()=>{id=-1;view.classList.remove('panning')})
  view.addEventListener('keydown',e=>{
    const deltas:Record<string,Point>={ArrowLeft:[-48,0],ArrowRight:[48,0],ArrowUp:[0,-48],ArrowDown:[0,48]}
    if(zoom&&Object.hasOwn(deltas,e.key)){
      e.preventDefault();offset(...deltas[e.key])
    }
  })
  update()
}
