import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
const $=q=>document.querySelector(q),$$=q=>[...document.querySelectorAll(q)]
const c=$('canvas'),s=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.012,99)
const r=new T.WebGLRenderer({canvas:c,alpha:true,antialias:true})
r.setPixelRatio(Math.min(2,devicePixelRatio))
r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap
const ctrl=new OrbitControls(camera,c)
ctrl.enableDamping=true;ctrl.dampingFactor=.15;ctrl.minZoom=.42;ctrl.maxZoom=8
s.add(new T.HemisphereLight(0xfff9ed,0xcfdbff,1.08))
const key=new T.DirectionalLight(0xffe6c6,2.54)
key.position.set(-3.2,5.6,4.1);key.castShadow=true;key.shadow.mapSize.set(2048,2048)
key.shadow.bias=-.00017;key.shadow.normalBias=.001
s.add(key)
const edge=new T.DirectionalLight(0xc8e8ff,3.8);edge.position.set(1,2,-3);s.add(edge)
const group=new T.Group();s.add(group)
let stacked=false,model=13,mode=0,turn=0,mix=2,seed=521,rocks=[],dirty=true,angle=0
let ring=['I','II','III','IV']
ctrl.addEventListener('change',()=>dirty=true)
function highlight(q,i){$$(q+' button').forEach((b,j)=>b.classList.toggle('active',i===j))}
function reset(){
 ctrl.target.set(0,0,0);camera.zoom=1
 camera.position.set(mode===0?1.38:.44,mode===0?1.1:.51,5.72);camera.lookAt(ctrl.target)
 ctrl.update();size()
}
function size(){
 const w=c.clientWidth,h=c.clientHeight,aspect=w/h
 r.setSize(w,h,false)
 if(mode===1&&group.children.length===4){
  stacked=aspect<.94
  group.children.forEach((v,j)=>v.position.set(stacked?0:(j%2-.5)*(rocks[model].mm/1000+.12),stacked?(1.5-j)*.55:(.5-Math.floor(j/2))*.622,0))
  note()
 }
 let full=new T.Box3().setFromObject(group).getSize(new T.Vector3())
 let span=Math.max(.31,full.y*(mode===0?.97:.635)+.18,full.x/aspect*.64)
 camera.top=span;camera.bottom=-span;camera.right=span*aspect;camera.left=-camera.right
 camera.updateProjectionMatrix();dirty=true
}
function note(){
 $('#desc strong').textContent=rocks[model].name
 let len=rocks[model].mm
 $('#desc small').textContent=len+' × 448 × 448 мм'
 $('#note').textContent=mode===0?'Грань '+ring[turn]+' из IV. Поверните камень пальцем или смените грань кнопкой.':mode===1?(stacked?'Один блок в четырёх положениях. Грани I–IV сверху вниз.':'Один блок в четырёх положениях. Слева направо, сверху вниз.'):
 mix===0?'Один и тот же блок, одна и та же сторона.':mix===1?'Тот же блок. Меняется только поворот на 90°, 180° или 270°.':'Несколько блоков одной длины. Повторное нажатие меняет раскладку.'
}
function place(i,x,y,j){
 let m=rocks[i].obj.clone()
 m.rotation.set(j*Math.PI/2,0,0);m.position.set(x,y,0);m.scale.set(1,1,1)
 m.castShadow=true;m.receiveShadow=true;group.add(m)
}
function arrange(){
 if(!rocks.length)return
 group.clear()
 const length=rocks[model].mm/1000
 if(mode===0){angle=turn*Math.PI/2;place(model,0,0,turn)}
 else if(mode===1){for(let j=0;j<4;j++)place(model,(j%2-.5)*(length+.128),(.5-Math.floor(j/2))*.622,j)}
 else{
    const options=rocks.map((v,i)=>v.mm===rocks[model].mm?i:-1).filter(i=>i>=0)
    let tick=++seed
    const random=n=>{tick=(Math.imul(tick,1664525)+1013904223)>>>0;return Math.floor(tick/4294967296*n)}
    const count=Math.max(3,Math.floor(4/(length+.012)))
    for(let j=0;j<5;j++){
      let last=-1
      for(let q=0;q<count;q++){
        let ix=0
        if(mix===2){do{ix=random(options.length)}while(ix===last);last=ix}
        place(mix===2?options[ix]:model,(q-(count-1)*.5+(j%2-.5)*.5)*(length+.012),(2-j)*.46,mix===0?0:random(4))
      }
    }
 }
 highlight('#spins',turn);highlight('#modes',mode);highlight('#swap',mix)
 $('#spins').hidden=mode===2;$('#swap').hidden=mode!==2
 note();reset()
}
function choose(i){
 model=i;$('#kit').selectedIndex=i
 highlight('#variants',model)
 $('#variants .active').scrollIntoView({block:'nearest',inline:'center'})
 arrange()
}
function frame(){
 if(mode===0&&group.children.length){
  const m=group.children[0],d=Math.atan2(Math.sin(angle-m.rotation.x),Math.cos(angle-m.rotation.x))
  if(Math.abs(d)>.0006){m.rotation.x+=d*.18;dirty=true}
 }
 ctrl.update()
 if(dirty){r.render(s,camera);dirty=false}
 requestAnimationFrame(frame)
}
async function init(){
 $('#msg').textContent='Загрузка камней…'
 const bin=atob(window.pack)
 window.pack=null
 const bytes=new Uint8Array(bin.length)
 for(let i=0;i<bytes.length;i++)bytes[i]=bin.charCodeAt(i)
 let modelSet=await new GLTFLoader().parseAsync(bytes.buffer,'')
 modelSet.scene.traverse(obj=>{
   if(!obj.isMesh)return
   for(const t of Object.values(obj.material))if(t?.isTexture)t.anisotropy=Math.min(8,r.capabilities.getMaxAnisotropy())
   obj.geometry.computeBoundingBox()
   let mm=Math.round(obj.geometry.boundingBox.getSize(new T.Vector3()).x*1000)
   rocks.push({obj,mm,name:obj.name})
 })
 rocks.sort((a,b)=>a.name.localeCompare(b.name))
 if(rocks.length!==24)throw Error('Incomplete library')
 rocks.forEach(({name,mm},i)=>{
    $('#kit').add(new Option(name+' · '+mm+' мм'))
    let b=document.createElement('button');b.textContent=name;b.onclick=()=>choose(i);$('#variants').append(b)
 })
 $('#kit').onchange=e=>choose(e.target.selectedIndex)
 $$('#modes button').slice(0,3).forEach((b,i)=>b.onclick=()=>{mode=i;arrange()})
 $$('#spins button').forEach((b,i)=>b.onclick=()=>{
    turn=i===4?(turn+1)%4:i
    if(mode===1){mode=0;arrange()}
    angle=turn*Math.PI/2;highlight('#spins',turn);note()
 })
 $$('#swap button').forEach((b,i)=>b.onclick=()=>{mix=i;arrange()})
 $('#reset').onclick=reset
 $('#msg').textContent=''
 new ResizeObserver(size).observe(c)
 choose(13);frame()
}
init().catch(e=>{$('#msg').textContent='Ошибка чтения набора';console.error(e)})
