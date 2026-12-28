import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {MeshoptDecoder} from 'meshoptimizer'
import {gunzipSync,strFromU8} from 'fflate'
const $=q=>document.querySelector(q),$$=q=>[...document.querySelectorAll(q)]
const tabs=$$('header button'),main=$('main'),photo=$('#photo'),msg=$('#msg'),iframe=$('iframe'),c=$('canvas')
const {slides,doc}=window
let page=0,slide=0,z=1,tx=0,ty=0,photoStart=0,oldLen=0
let touch=new Map()
function attr(){photo.style.transform='translate('+tx+'px,'+ty+'px) scale('+z+')'}
function normal(){z=1;tx=ty=0;attr()}
function select(i){
 slide=(i+slides.length)%slides.length
 let item=slides[slide]
 photo.src=item.pic;photo.alt=item.title
 photo.style.objectFit=item.key==='EconomyFar'?'none':'contain'
 $('.counter').textContent=String(slide+1).padStart(2,'0')+' / '+slides.length
 $('h2').textContent=item.title;$('p').textContent=item.desc
 const strip=$$('#strip button');strip.forEach((v,j)=>v.classList.toggle('on',j===slide))
 strip[slide].scrollIntoView({block:'nearest',inline:'center'})
 normal()
}
function bin(text){const b=atob(text),a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);return a}
function unpack(text){return gunzipSync(bin(text))}
function toggle(b,on){b.classList.toggle('on',on)}
function album(){
 slides.forEach(({title,pic},i)=>{let b=document.createElement('button');b.title=title
 let t=document.createElement('img');t.alt=title;t.src=pic;b.append(t);b.onclick=()=>select(i);$('#strip').append(b)})
 $('#back').onclick=()=>select(slide-1);$('#forward').onclick=()=>select(slide+1)
 $('#fit').onclick=()=>{document.body.classList.toggle('solo');normal()}
 photo.ondblclick=()=>{if(z>1)normal();else{z=2;attr()}}
 photo.onpointerdown=e=>{
  photo.setPointerCapture(e.pointerId);touch.set(e.pointerId,[e.clientX,e.clientY])
  if(touch.size===1)photoStart=e.clientX
  else photoStart=null
 }
 photo.onpointermove=e=>{
  if(!touch.has(e.pointerId))return
  const p=touch.get(e.pointerId);touch.set(e.pointerId,[e.clientX,e.clientY])
  if(touch.size===2){
    let [a,b]=touch.values(),d=Math.hypot(a[0]-b[0],a[1]-b[1])
    if(oldLen)z=T.MathUtils.clamp(z*d/oldLen,1,6)
    oldLen=d
  }else if(z>1){
    tx+=e.clientX-p[0];ty+=e.clientY-p[1]
    tx=T.MathUtils.clamp(tx,-main.clientWidth*z*.42,main.clientWidth*z*.42)
    ty=T.MathUtils.clamp(ty,-main.clientHeight*z*.42,main.clientHeight*z*.42)
  }
  if(z===1)normal();else attr()
 }
 photo.onpointerup=e=>{
   if(z===1&&photoStart!==null&&Math.abs(e.clientX-photoStart)>50)select(slide+(e.clientX<photoStart?1:-1))
   touch.delete(e.pointerId);oldLen=0
 }
 photo.onpointercancel=e=>{touch.delete(e.pointerId);oldLen=0}
 photo.onwheel=e=>{e.preventDefault();z=T.MathUtils.clamp(z*Math.exp(-e.deltaY*.0012),1,6);if(z===1)normal();else attr()}
}
let renderer,ctrl,scene,camera,ready=false,loading=false,dirty=true,mode='orbit',current='Vista',walk='gate',meters=0,run=false,prev=0,show=true,turn=0
const hidden=[],ceiling=[],actors=new T.Group(),torches=[]
const poses=[['Vista','Панорама'],['Threshold','Вход'],['Watch','Дозор'],['Stairs','Башня'],['Crypt','Провал'],['Vault','Под сводом'],['Gate','Арка'],['LeftSocket','Гнездо'],['Wear','Износ'],['Tablet','Знак'],['Reverse','Назад'],['Plan','План']]
const paths=[['gate','К вратам'],['below','Под двор'],['wall','На башню'],['keep','К дозору'],['guard','В караульную']]
let hand
const flag=(o,name)=>{if(name.startsWith('24 '))hidden.push(o);if(['18','23'].includes(name.slice(0,2)))ceiling.push(o)}
async function build(){
 if(loading||ready)return
 loading=true;msg.hidden=false;msg.textContent='Поднимаем своды…'
 try{
 await new Promise(requestAnimationFrame)
 renderer=new T.WebGLRenderer({canvas:c,antialias:true,powerPreference:'high-performance'})
 renderer.setPixelRatio(Math.min(1.7,devicePixelRatio))
 renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.07
 scene=new T.Scene();scene.background=new T.Color(0x12202a)
 scene.fog=new T.FogExp2(0x526576,.009)
 camera=new T.PerspectiveCamera(43,1,.04,174)
 ctrl=new OrbitControls(camera,c);ctrl.minDistance=.46;ctrl.maxDistance=64
 ctrl.maxPolarAngle=1.91;ctrl.minPolarAngle=.001
 ctrl.addEventListener('change',()=>dirty=true)
 scene.add(actors)
 const slate=new T.Group();slate.rotation.x=-Math.PI/2;scene.add(slate)
 const mesh=window.stash
 const {items,instances,palette,actors:people}=JSON.parse(strFromU8(unpack(mesh.meta)))
 const bytes=unpack(mesh.bytes)
 await MeshoptDecoder.ready
 const surfaces={},textures={}
 const tex=async(url,srgb)=>{
   let t=await new T.TextureLoader().loadAsync(url)
   t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=Math.min(5,renderer.capabilities.getMaxAnisotropy())
   if(srgb)t.colorSpace=T.SRGBColorSpace
   return t
 }
 for(let key of Object.keys(mesh.textures)){
   const src=mesh.textures[key]
   textures[key]=await Promise.all([tex(src[0],true),tex(src[1],false)])
 }
 for(let k in palette){
   const [key,,,rough,norm]=palette[k], [map,normalMap]=textures[key]
   const m=surfaces[k]=new T.MeshStandardMaterial({map,normalMap,vertexColors:true,side:T.DoubleSide,roughness:Math.max(.25,rough*.83),metalness:k==='bronze'||k==='metal'?.32:0})
   m.normalScale.setScalar(norm*.82)
   if(k==='core'||k==='fire'){m.emissive=new T.Color(k==='core'?0xffb42e:0xf85b0a);m.emissiveIntensity=k==='core'?6:3}
 }
 for(const rec of items){
   const {g,k,tag,lo,d,v,f,at,va,fa}=rec
   const raw=new Uint8Array(v*16),indices=new Uint32Array(f)
   MeshoptDecoder.decodeVertexBuffer(raw,v,16,bytes.subarray(at,at+va))
   MeshoptDecoder.decodeIndexBuffer(new Uint8Array(indices.buffer),f,4,bytes.subarray(at+va,at+va+fa))
   const a=new Float32Array(v*3),uv=new Float32Array(v*2),n=new Int8Array(v*3),color=new Uint8Array(v*3)
   const ints=new Uint16Array(raw.buffer)
   for(let j=0;j<v;j++){
    for(let i=0;i<3;i++){
     a[3*j+i]=lo[i]+d[i]*ints[8*j+i]/65535
     n[3*j+i]=raw[16*j+10+i]-127
     const val=raw[16*j+13+i]/255
     color[3*j+i]=Math.round(255*val*val)
    }
    for(let i=0;i<2;i++)uv[2*j+i]=lo[i+3]+d[i+3]*ints[j*8+i+3]/65535
   }
   let geo=new T.BufferGeometry()
   geo.setAttribute('position',new T.BufferAttribute(a,3))
   geo.setAttribute('normal',new T.BufferAttribute(n,3,true))
   geo.setAttribute('uv',new T.BufferAttribute(uv,2))
   geo.setAttribute('color',new T.BufferAttribute(color,3,true))
   geo.setIndex(new T.BufferAttribute(indices,1))
   let obj
   if(tag){
     const rows=instances[tag]
     obj=new T.InstancedMesh(geo,surfaces[k],rows.length)
     rows.forEach((row,i)=>{
      obj.setMatrixAt(i,new T.Matrix4().set(...row.slice(0,12),0,0,0,1))
      obj.setColorAt(i,new T.Color(...row.slice(12)))
     })
   }else obj=new T.Mesh(geo,surfaces[k])
   obj.name=g+' '+k
   slate.add(obj);flag(obj,g)
   if(['93','94'].includes(g.slice(0,2)))torches.push(obj)
 }
 msg.textContent='Выходим на дорогу…'
 const body=await new GLTFLoader().parseAsync(bin(mesh.body).buffer,'')
 body.scene.traverse(o=>{if(o.name.startsWith('E02'))o.visible=false})
 people.forEach(([x,y,z,phi])=>{let b=body.scene.clone();b.position.set(x,y,z);b.rotation.y=phi;actors.add(b)})
 window.stash=null
 scene.add(new T.HemisphereLight(0xddedff,0xa7a2a3,1.08))
 const light=(rgb,p,x,y,z)=>{let l=new T.DirectionalLight(rgb,p);l.position.set(x,y,z);scene.add(l)}
 light(0xffeccf,1.57,-6,9,3);light(0x9bcaff,.92,3,4,-7)
 const flare=document.createElement('canvas');flare.width=flare.height=128
 const ctx=flare.getContext('2d'),grad=ctx.createRadialGradient(64,64,0,64,64,64)
 grad.addColorStop(0,'#ffeaa1');grad.addColorStop(.21,'#ff912a88');grad.addColorStop(.52,'#ff70192b');grad.addColorStop(1,'#ff600000')
 ctx.fillStyle=grad;ctx.fillRect(0,0,128,128)
 let sprite=new T.SpriteMaterial({map:new T.CanvasTexture(flare),blending:T.AdditiveBlending,transparent:true,depthWrite:false})
 for(let p of doc.pitch){
    let l=new T.PointLight(0xff8a31,16,5.6);l.position.fromArray(p);actors.add(l)
    let o=new T.Sprite(sprite);o.position.copy(l.position);o.scale.set(1.56,1.56,1.56);actors.add(o)
 }
 hand=new T.PointLight(0xffba70,4.6,6.1);scene.add(hand)
 ready=true;loading=false
 msg.hidden=true;preset('Vista')
 new ResizeObserver(sizing).observe(c)
 requestAnimationFrame(frame)
 }catch(e){loading=false;msg.textContent='Не удалось включить 3D. Альбом доступен без WebGL.';console.error(e)}
}
function sizeFov(){
 const a=c.clientWidth/Math.max(1,c.clientHeight)
 if(a<=0||!ready)return
 const p=doc.shots[current],aspect=current==='Vista'?1.26:Math.max(1.35,p[3])
 camera.aspect=a
 camera.fov=mode==='path'?T.MathUtils.clamp(61/Math.pow(a/1.45,.19),50,82):
 T.MathUtils.clamp(T.MathUtils.radToDeg(2*Math.atan(Math.tan(T.MathUtils.degToRad(p[2]/2))/Math.min(Math.max(a,current==='Vista'?.76:.44),aspect))),21,83)
 camera.updateProjectionMatrix();dirty=true
}
function sizing(){
 if(c.clientWidth<1||!ready)return
 renderer.setSize(c.clientWidth,c.clientHeight,false)
 sizeFov()
}
function hud(){
 const manual=mode==='orbit'
 $('#go').textContent=run?'Ⅱ Пауза':manual?'▶ Пройти':'▶ Пуск'
 $('#cut').textContent=manual?'Один палец — вращение, два — масштаб и сдвиг':paths.find(p=>p[0]===walk)[1]
 $('#mode').hidden=!manual;toggle($('#mode'),show)
 $('output').textContent=meters.toFixed(1)+' м'
 $('#track').value=Math.round(meters/route().at(-1)[0]*1000)
 $$('#cameras button').forEach((b,j)=>toggle(b,manual&&poses[j][0]===current))
}
function preset(k){
 if(!ready)return
 current=k;mode='orbit';run=false;meters=0
 ctrl.enabled=true
 let [p,q]=doc.shots[k]
 camera.position.fromArray(p);ctrl.target.fromArray(q)
 ctrl.update();sizing();hud();dirty=true
}
function route(){return doc.roads[walk]}
function place(){
 let data=route(),i=1
 while(i<data.length-1&&data[i][0]<meters)i++
 let a=data[i-1],b=data[i],t=T.MathUtils.clamp((meters-a[0])/(b[0]-a[0]),0,1)
 let p=a.map((v,j)=>v+(b[j]-v)*t)
 camera.position.fromArray(p,1);camera.lookAt(new T.Vector3().fromArray(p,4))
 hand.position.copy(camera.position);hand.position.y-=.13
 hud();dirty=true
}
function travel(m,play){
 if(!ready)return
 run=play;mode='path';ctrl.enabled=false;meters=m
 sizing();place()
}
function frame(now){
 const dt=Math.max(0,Math.min(.084,(now-prev)/1000));prev=now
 if(page===1){
  if(run){
   let len=route().at(-1)[0]
   meters=Math.min(len,meters+dt*1.52)
   if(meters>=len)run=false
   place()
  }
  if(dirty){
    for(let o of hidden)o.visible=camera.position.z<4.2
    for(let o of ceiling)o.visible=camera.position.y<16.8||camera.position.z>6
    actors.visible=mode==='orbit'&&show
    for(let o of torches)o.visible=actors.visible
    hand.visible=mode==='path'
    renderer.render(scene,camera);dirty=false
  }
 }
 requestAnimationFrame(frame)
}
function change(i){
 page=i;run=false
 document.body.classList.remove('solo')
 document.body.classList.toggle('kit',i===2)
 tabs.forEach((t,j)=>toggle(t,i===j))
 $('#album').hidden=$('#bottom').hidden=i!==0
 $('#three').hidden=$('#walk').hidden=i!==1
 iframe.hidden=i!==2
 msg.hidden=true
 if(i===1){
   if(!ready)build()
   else{sizing();hud()}
 }
 if(i===2&&!iframe.srcdoc){
    iframe.srcdoc=strFromU8(unpack(window.kitData))
    window.kitData=null
 }
}
album()
tabs.forEach((t,i)=>t.onclick=()=>change(i))
poses.forEach(([key,name])=>{let b=document.createElement('button');b.textContent=name;b.onclick=()=>preset(key);$('#cameras').append(b)})
paths.forEach(([k,label])=>$('#places').add(new Option(label,k)))
$('#places').onchange=e=>{walk=e.target.value;travel(0,true)}
$('#go').onclick=()=>travel(meters>=route().at(-1)[0]?0:meters,!run)
$('#track').oninput=e=>travel(e.target.value/1000*route().at(-1)[0],false)
$('#mode').onclick=()=>{show=!show;hud();dirty=true}
$('#home').onclick=()=>{preset('Vista');$('#cameras').scrollLeft=0}
window.onkeydown=e=>{
 if(e.key==='Escape'){document.body.classList.remove('solo');if(page===1)preset('Vista')}
 if(page===0&&['ArrowRight','ArrowLeft'].includes(e.key))select(slide+(e.key==='ArrowRight'?1:-1))
}
change(0);select(0)
