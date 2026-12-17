import { atlas } from '../sim/maze'
import { s, ui } from './state'

type P=CanvasRenderingContext2D
const {sin,cos,PI}=Math
const tau=2*PI
const frac=(x:number)=>x-Math.floor(x)
const rand=(i:number)=>frac(sin(213.17*i+156.112)*72176.91)
const pool=new Map<string,HTMLCanvasElement>()
// Procedurally shaded particles. No canvas reads or modifications of the paintings.
function dust(color:string){
  const found=pool.get(color)
  if(found)return found
  const tile=document.createElement('canvas')
  tile.width=tile.height=120
  const q=tile.getContext('2d')!
  const g=q.createRadialGradient(60,60,0,60,60,60)
  g.addColorStop(0,color)
  g.addColorStop(.44,color+'8a')
  g.addColorStop(1,color+'00')
  q.fillStyle=g;q.fillRect(0,0,120,120)
  pool.set(color,tile)
  return tile
}
function haze(p:P,x:number,y:number,w:number,h:number,tint:string,a:number){
  p.globalAlpha=a
  p.drawImage(dust(tint),x-w,y-h,w*2,h*2)
}
function wet(p:P,t:number,k:string){
  const rising=k==='rise',flood=k==='lost'||rising
  const width=flood?151:113
  p.globalCompositeOperation='screen'
  if(flood){
    haze(p,0,34,205,64,'#319d9a',.32)
    haze(p,38,48,128,26,'#86dadb',.21)
  }
  if(rising){
    haze(p,66,-16,48,180,'#35bfd0',.38)
    haze(p,76,-16,18,149,'#89e9f1',.3)
  }
  for(let i=0;i<32;i++){
    const a=rand(8*i+2),c=rand(i*2+9)
    const cycle=frac(t*(.14+.26*c)+a)
    const x=(rising&&i<21?69+(a-.5)*37:(a-.5)*2*width)+3*sin(6*cycle+i)
    const y=rising?55-cycle*169:-118+cycle*cycle*176
    const l=2+7*c
    p.globalAlpha=.72*sin(cycle*PI)
    p.strokeStyle=c>.6?'#e1fff6':'#b0e7e8'
    p.lineWidth=.8+.8*c;p.beginPath()
    p.moveTo(x,y);p.lineTo(x+.45,y+(rising?l:-l));p.stroke()
    if(flood&&i<16){
      const offset=frac(a+t*.51),radius=4+31*offset
      p.beginPath()
      p.globalAlpha=.56*(1-offset)
      p.ellipse((c-.5)*253,40+29*a,radius,radius*.14,0,.1,PI*1.72)
      p.stroke()
    }
  }
}
function scree(p:P,t:number){
  for(let i=0;i<24;i++){
    const z=rand(i*3+13),phase=frac(t*(.12+.26*z)+z*3)
    const d=rand(40-i),size=1.6+d*3.2
    const y=phase<.66?-108+163*(phase/.66)**2:55-16*sin((phase-.66)*PI/.34)
    const x=(z-.5)*260+phase*18
    p.save()
    p.translate(x,y)
    p.rotate(phase*8+i)
    p.globalAlpha=.89*sin(PI*phase)
    p.fillStyle='#422c22'
    p.strokeStyle='#e2bc84';p.lineWidth=.9
    p.beginPath();p.moveTo(-size,-size);p.lineTo(size*.5,-size)
    p.lineTo(size,.5);p.lineTo(0,size);p.lineTo(-size,0)
    p.fill();p.stroke();p.restore()
    if(phase>.66)haze(p,x,52,16+55*(phase-.66),12,'#dfba8a',.44*(1-phase))
  }
}
function atmosphere(p:P,t:number,k:string){
  p.save()
  const hot=k==='fire',dark=k==='night',mist=k==='mist',hum=k==='ring'||k==='turn'
  const color=hot?'#ff8b38':mist?'#d8c8f9':dark?'#82b2e3':'#ffce77'
  if(['rise','dew','lost'].includes(k))wet(p,t,k)
  else if(k==='crack')scree(p,t)
  else{
    if(dark)haze(p,0,0,250,169,'#071024',.94)
    if(mist){
      for(let i=0;i<6;i++)haze(p,(i%3-1)*77+41*sin(t*.4+i*8),28*sin(.55*i*t)-15+32*(i%2),107,49,color,.27)
    }
    p.globalCompositeOperation='screen'
    if(hot){
      haze(p,0,10,195,119,'#f64012',.35+.06*sin(t*4.2))
      for(let i=0;i<9;i++)haze(p,(i-4)*15,18+sin(i+5*t)*8,29,60+18*sin(t*3+i),color,.21)
    }
    if(hum){
      for(let i=0;i<3;i++){
        const w=frac(t*.16+i/3),r=24+w*108
        p.globalAlpha=.7*(1-w)**2
        p.strokeStyle=k==='turn'?'#ffdf8d':'#fff0c1'
        p.lineWidth=1.55
        p.beginPath()
        p.ellipse(0,0,r,r*(k==='turn'?.78:1),-.29,k==='turn'?t*.45+w:0,k==='turn'?t*.45+4+w:tau)
        p.stroke()
      }
    }
    for(let i=0;i<(hot?54:24);i++){
      const n=rand(i*17),cycle=frac(t*(hot?.19+n*.23:.068+n*.09)+rand(i))
      const x=251*(rand(39-i)-.5)+15*sin(5*cycle+i)
      const y=sin(i*4)*33+(hot?63-163*cycle:54-107*cycle)
      const a=sin(PI*cycle)*(.59+.27*cos(7*t+i))
      if(n>.45)haze(p,x,y,n*8,n*7,color,.32*a)
      p.globalAlpha=a;p.fillStyle=color
      p.beginPath();p.ellipse(x,y,.9+n,.9+(hot?2.3:1.2)*n,.4,0,tau);p.fill()
    }
  }
  p.restore()
}
export function localAir(k:string,id:number){
  return `<canvas class="weather-surface" aria-hidden="true" width="700" height="340" data-place="${id}" data-sky="${k}" data-moving="${Number(ui.motion)}"></canvas>`
}
export function air(){
  return `<canvas class="weather-surface" aria-hidden="true" width="1200" height="900" data-sky="${s.routes.map(p=>p.reveal?p.weather:'').join(',')}" data-moving="${Number(ui.motion)}"></canvas>`
}
export function caveStream(canvas:HTMLCanvasElement){
  const p=canvas.getContext('2d')
  if(!p)return
  const markers=canvas.dataset.sky!.split(',')
  const once=markers.length===1,n=Number(canvas.dataset.place)
  const draw=(t:number)=>{
    p.clearRect(0,0,canvas.width,canvas.height)
    for(const [id,k] of markers.entries()){
      if(!k)continue
      const [x,y]=atlas[id].at
      p.save()
      if(once){
        p.translate(350,179)
        p.scale(2.5,2)
      }else p.translate(x*12,y*9)
      atmosphere(p,t+(once?n:id)*14.1,k)
      p.restore()
    }
  }
  draw(0)
  return canvas.dataset.moving==='1'?draw:undefined
}
