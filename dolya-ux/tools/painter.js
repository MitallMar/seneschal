'use strict'
// A painter's-order illustration in projected ground coordinates. No external bitmaps or fonts.
let state = 0, ctx, W, H
function r() {
  state = (Math.imul(state,1664525) + 1013904223) >>> 0
  return state / 4294967296
}
const rand = (a,b) => a+(b-a)*r()
const jitter = mag => rand(-mag,mag)
const pick = arr => arr[Math.floor(r()*arr.length)]
const seq = (n,f) => Array.from({length:Math.max(0,Math.floor(n))},(_,i)=>f(i))
const mix = (a,b,t) => a.map((v,i)=>v*(1-t)+b[i]*t)
const shift = (p,x,y) => [p[0]+x,p[1]+y]
const bumped = (p,d=.5) => shift(p,jitter(d),jitter(d))
const tau = Math.PI*2
const dist = (a,b) => Math.hypot(a[1]-b[1],a[0]-b[0])
const clamp = (x,lo=0,hi=1)=>Math.min(hi,Math.max(lo,x))
const rgb = col=>[1,3,5].map(i=>parseInt(col.slice(i,i+2),16))
function lit(col,t) {
  return '#'+rgb(col).map(z=>Math.min(255,Math.max(0,Math.round(z*t))).toString(16).padStart(2,'0')).join('')
}
function shape(points,fill,ink,width=1,opacity=1,close=true) {
  if(points.length<2)return
  ctx.globalAlpha=opacity
  ctx.beginPath()
  ctx.moveTo(...points[0])
  for(let i=1;i<points.length;i++) ctx.lineTo(...points[i])
  if(close)ctx.closePath()
  if(fill) {ctx.fillStyle=fill;ctx.fill()}
  if(ink) {ctx.lineWidth=width;ctx.strokeStyle=ink;ctx.stroke()}
  ctx.globalAlpha=1
}
function line(points,col,width=.8,opacity=1){shape(points,null,col,width,opacity,false)}
function stroke(a,b,col,w=.7,opacity=1){line([a,b],col,w,opacity)}
function oval(p,rx,ry,col,op=1,angle=0) {
  if(rx<=0||ry<=0)return
  ctx.globalAlpha=op
  ctx.beginPath()
  ctx.ellipse(...p,rx,ry,angle,0,tau)
  ctx.fillStyle=col
  ctx.fill()
  ctx.globalAlpha=1
}
function glow(p,w,col,op=1,sy=1) {
  ctx.save()
  ctx.translate(...p)
  ctx.scale(1,sy)
  const g=ctx.createRadialGradient(0,0,0,0,0,w)
  g.addColorStop(0,col);g.addColorStop(1,col.slice(0,7)+'00')
  oval([0,0],w,w,g,op)
  ctx.restore()
}
function cloud(p,rx,ry,col,op,angle=0) {
  ctx.save()
  ctx.translate(...p)
  ctx.rotate(angle)
  const ns=10
  shape(seq(ns,j=>{
    const a=tau*j/ns
    return [Math.cos(a)*rx*rand(.55,1.3),Math.sin(a)*ry*rand(.5,1.2)]
  }),col,null,0,op)
  ctx.restore()
}
function curve(a,b,c,d,steps=80) {
  return seq(steps+1,i=>{let u=i/steps;return mix(mix(mix(a,b,u),mix(b,c,u),u),mix(mix(b,c,u),mix(c,d,u),u),u)})
}
function jag(path,amount=1,step=5,rounds=1) {
  let prev=path
  for(let j=0;j<rounds;j++){
    const out=[prev[0]]
    for(let i=1;i<prev.length;i++){
      const n=Math.max(1,Math.ceil(dist(prev[i],prev[i-1])/step))
      for(let k=1;k<n;k++) out.push(bumped(mix(prev[i-1],prev[i],k/n),amount))
      out.push(prev[i])
    }
    prev=out; amount*=.47;step*=.42
  }
  return prev
}
function rough(path,ink,width=.7,opacity=.9,amount=.5){
  line(jag(path,amount,5,2),ink,width,opacity)
}
function bar(a,b,from,to,col,w=.7,op=1){
  stroke(mix(a,b,from),mix(a,b,to),col,w,op)
}
function grain(canvas,amount,coarse){
  const w=canvas.width,h=canvas.height
  const pix=ctx.getImageData(0,0,w,h), buf=pix.data
  const layers=[2,8,27,64,200].map((s,ii)=>{
    const nx=Math.ceil(w/s)+2,ny=Math.ceil(h/s)+2,a=new Float32Array(nx*ny)
    const power=coarse*[.40,.32,.5,.75,1][ii]
    for(let k=0;k<a.length;k++)a[k]=jitter(power)
    return {s,nx,a}
  })
  for(let y=0;y<h;y++){
    for(let x=0;x<w;x++){
      let i=4*(y*w+x)
      let n=(r()+r()+r()-1.5)*amount
      for(const {s,nx,a} of layers){
        const fx=x/s,fy=y/s,u=fx|0,v=fy|0,from=v*nx+u
        const dx=fx-u,dy=fy-v
        n+= (a[from]*(1-dx)+a[from+1]*dx)*(1-dy)+(a[from+nx]*(1-dx)+a[from+nx+1]*dx)*dy
      }
      buf[i]+=n
      buf[i+1]+=n*.95
      buf[i+2]+=n*.8
    }
  }
  ctx.putImageData(pix,0,0)
}
window.drawOriginal = name => {
  const village=name==='ustye'
  const canvas=document.createElement('canvas')
  W=village?1600:1000
  H=village?900:660
  canvas.width=W*2
  canvas.height=H*2
  ctx=canvas.getContext('2d',{alpha:false,willReadFrequently:true})
  ctx.scale(2,2)
  ctx.lineJoin='round'
  ctx.lineCap='round'
  state=village?3262:1901
  if(village) villagePlate()
  else cavernPlate()
  grain(canvas, village?10:9,village?11:8)
  return canvas.toDataURL('image/png')
}
