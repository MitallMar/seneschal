import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
const el=id=>document.getElementById(id)
const descriptions=[
'Льняной чепец с алой лентой и длинная коса. На переднике вышиты три колоса.',
'Кожаный передник с карманом, молот на поясе и высокие рабочие сапоги.',
'Венок полевых цветов, зелёная накидка, три флакона для настоев.',
'Круглые очки, седая борода и книга в кожаном переплёте с застёжкой.',
'Короткая алая туника, перо на шапке и сумка с печатью на клапане.',
'Бирюзовая повязка с гранатом. Пояс с двумя цепочками поверх длинного платья.',
'Вязаная шапка, короткий плащ, обмотки на сапогах и моток верёвки.',
'Рыжее каре с синей повязкой. Инструменты для глины в кармане фартука.',
'Стальной шлем с полями, нарамник с ромбом и меч в ножнах.',
'Тёмные волосы до спины, шапка с парой перьев и накидка винного цвета.'
]
function fail(e){
 el('msg').hidden=false
 el('msg').textContent='Не удалось открыть модель. Проверьте папку viewer и поддержку WebGL 2. '+e.message
 console.error(e)
}
function payload(id){
 return new Promise((resolve,reject)=>{
   const s=document.createElement('script')
   s.src='viewer/'+id+'.js'
   s.onload=()=>{
     const d=window._town[id];delete window._town[id];s.remove()
     if(!d)return reject(Error('Нет данных '+id))
     resolve(Uint8Array.fromBase64?Uint8Array.fromBase64(d):Uint8Array.from(atob(d),c=>c.charCodeAt(0)))
   }
   s.onerror=()=>{s.remove();reject(Error(id))}
   document.body.appendChild(s)
 })
}
function release(model){
 const textures=new Set()
 model.traverse(o=>{
   if(o.isSkinnedMesh){
     o.geometry.dispose()
     for(const a of Object.values(o.material))if(a?.isTexture)textures.add(a)
     o.material.dispose()
     o.skeleton.dispose()
   }
 })
 for(const t of textures){t.dispose();t.image?.close?.()}
}
function init(){
 window._town=Object.create(null)
 const stage=el('stage'),scene=new T.Scene(),camera=new T.PerspectiveCamera(31,1,.03,25)
 const renderer=new T.WebGLRenderer({antialias:true,alpha:true})
 renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.8))
 renderer.toneMapping=T.ACESFilmicToneMapping
 renderer.toneMappingExposure=1.04
 stage.prepend(renderer.domElement)
 const control=new OrbitControls(camera,renderer.domElement)
 control.enablePan=false
 control.minDistance=.36;control.maxDistance=8
 control.minPolarAngle=.36;control.maxPolarAngle=2.18
 function render(){renderer.render(scene,camera)}
 control.addEventListener('change',render)
 scene.add(new T.HemisphereLight(0xfffaff,0xd7d9de,1.55))
 function key(color,amount,x,y,z){
   const l=new T.DirectionalLight(color,amount)
   l.position.set(x,y,z);scene.add(l)
 }
 key(0xffe6d0,2.1,3.8,5.4,3.5)
 key(0xd0e6ff,.69,-5,2,2)
 key(0xffdcaf,2.8,-1.7,3,-4.2)
 let index=0,model,parts=[],seq=0,current='full',pose='idle',live=-1
 let ref=new Map()
 function turn(name,axis,degrees){
   const item=ref.get(name)
   const {bone,world,local}=item
   const q=new T.Quaternion().setFromAxisAngle(new T.Vector3(...axis),T.MathUtils.degToRad(degrees))
   bone.quaternion.copy(local).multiply(world.clone().invert()).multiply(q).multiply(world)
 }
 const params=[
  ['turn','Поворот головы',-40,40,[]],
  ['blink','Закрыть глаза',0,100,['eyeBlinkLeft','eyeBlinkRight']],
  ['jaw','Открыть рот',0,100,['jawOpen']],
  ['smile','Улыбка',0,100,['mouthSmileLeft','mouthSmileRight']],
  ['brow','Поднять брови',0,100,['browInnerUp']]
 ]
 function poseModel(id){
   pose=id
   for(const a of ['idle','step','bind'])el(a).setAttribute('aria-pressed',String(id===a))
   if(!model)return
   for(const {bone,local} of ref.values())bone.quaternion.copy(local)
   const x=[1,0,0],z=[0,0,1]
   if(pose!=='bind'){
     turn('LeftArm',z,-20);turn('RightArm',z,20)
     turn('LeftForeArm',x,-7);turn('RightForeArm',x,-11)
   }
   if(pose==='step'){
     turn('LeftUpLeg',x,-18);turn('RightUpLeg',x,12)
     turn('LeftLeg',x,9);turn('RightLeg',x,17)
     turn('LeftForeArm',x,10);turn('RightForeArm',x,-31)
   }
   turn('Head',[0,1,0],Number(el('turn').value))
   for(const [slider,,,,morphs] of params)for(const mesh of parts)for(const m of morphs){
     const key=mesh.morphTargetDictionary[m]
     if(!Number.isInteger(key))throw Error(m)
     mesh.morphTargetInfluences[key]=Number(el(slider).value)/100
   }
   for(const mesh of parts)mesh.material.wireframe=el('wire').checked
   model.updateMatrixWorld(true)
   render()
 }
 function view(id){
   current=id
   stage.parentElement.dataset.view=id
   for(const a of ['full','near','back'])el(a).setAttribute('aria-pressed',String(id===a))
   if(!model)return
   const info=residents[live],near=id==='near',rear=id==='back'
   const h=info.height+(live===4||live===9?.17:.09)
   const height=near?info.eye[1]-.025:h*.496
   const d=(near?.89:h*1.94)*Math.max(1,(near?.84:.59)/camera.aspect)
   const yaw=rear?Math.PI-.21:near?-.08:-.15
   camera.position.set(d*Math.sin(yaw),height+(near?.018:.043)*d,d*Math.cos(yaw)+(near?.05:0))
   control.target.set(0,height,near?.05:0)
   control.update();render()
 }
 for(const id of ['full','near','back'])el(id).onclick=()=>view(id)
 for(const id of ['idle','step','bind'])el(id).onclick=()=>poseModel(id)
 for(const [id,title,min,max] of params){
   const label=document.createElement('label')
   label.htmlFor=id
   const out=document.createElement('output'),input=document.createElement('input')
   input.id=id;input.type='range';input.min=min;input.max=max;input.value=0
   function change(){
     out.value=input.value+(id==='turn'?'°':'%')
     poseModel(pose)
   }
   label.append(title,out,input);el('knobs').append(label)
   input.oninput=change;change()
 }
 el('reset').onclick=()=>{
   for(const [id] of params){el(id).value=0;el(id).oninput()}
 }
 el('wire').onchange=()=>poseModel(pose)
 let last=0
 function animate(t){
    if(!el('spin').checked)return
    if(last){control.autoRotate=true;control.autoRotateSpeed=2.8;control.update(Math.min(.05,(t-last)/1000))}
    last=t
    requestAnimationFrame(animate)
 }
 el('spin').onchange=()=>{
   last=0;control.autoRotate=false
   if(el('spin').checked)requestAnimationFrame(animate)
 }
 function resize(){
   const w=stage.clientWidth,h=stage.clientHeight
   camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h,false);view(current)
 }
 resize()
 new ResizeObserver(resize).observe(stage)
 const choices=residents.map((r,i)=>{
   const b=document.createElement('button')
   b.className='person';b.title=r.name+' · '+r.role
   b.dataset.id=r.id
   b.innerHTML='<img alt="" src="finished/proof/'+r.id+'-face.png"><i aria-hidden="true">'+r.id.slice(1,3)+'</i><span>'+r.name+'</span>'
   b.onclick=()=>load(i).catch(fail)
   el('cast').append(b)
   return b
 })
 async function load(i){
   const ticket=++seq
   index=(i+residents.length)%residents.length
   const info=residents[index]
   stage.removeAttribute('data-ready')
   el('msg').hidden=false
   el('msg').textContent='Загружаю модель…'
   choices.forEach((b,k)=>b.setAttribute('aria-pressed',String(index===k)))
   const bytes=await payload(info.id)
   if(ticket!==seq)return
   const imported=await new GLTFLoader().parseAsync(bytes.buffer,'')
   if(ticket!==seq){release(imported.scene);return}
   if(model){scene.remove(model);release(model)}
   live=index;model=imported.scene;scene.add(model)
   model.updateMatrixWorld(true)
   ref=new Map();parts=[]
   let tris=0
   model.traverse(o=>{
     if(o.isBone)ref.set(o.name.replace('mixamorig',''),{bone:o,world:o.getWorldQuaternion(new T.Quaternion()),local:o.quaternion.clone()})
     if(o.isSkinnedMesh){
       if(o.material.name.toLowerCase().includes('cards')){
         o.material.anisotropy=0;o.material.specularIntensity=.12;o.material.roughness=.91
         o.material.alphaTest=.01
       }
       o.frustumCulled=false;parts.push(o);tris+=o.geometry.index.count/3
     }
   })
   if(!ref.has('Head')||ref.size!==52||tris!==info.tris||!parts.every(o=>o.morphTargetInfluences?.length===51))throw Error('Скелет, мимика или число полигонов не прошли проверку')
   el('name').textContent=info.name
   el('role').textContent=info.role
   el('description').textContent=descriptions[index]
   el('stamp').textContent=info.id.slice(1,3)+' / 10'
   el('height').textContent=(info.height*100).toLocaleString('ru-RU',{maximumFractionDigits:1})+' см'
   el('tris').textContent=info.tris.toLocaleString('ru-RU')
   el('download').href='finished/'+info.id+'.glb'
   el('download').textContent='GLB · '+(info.bytes/1048576).toFixed(1).replace('.',',')+' МиБ'
   poseModel(pose);view(current)
   el('msg').hidden=true
   stage.dataset.ready=info.id
   if(el('cast').scrollWidth>el('cast').clientWidth)el('cast').scrollLeft=choices[index].offsetLeft-el('cast').clientWidth/2+choices[index].clientWidth/2
 }
 el('prev').onclick=()=>load(index-1).catch(fail)
 el('next').onclick=()=>load(index+1).catch(fail)
 window.addEventListener('keydown',e=>{
   if(e.target.tagName==='INPUT')return
   if(e.key==='ArrowLeft')el('prev').click()
   if(e.key==='ArrowRight')el('next').click()
 })
 load(0).catch(fail)
}
try{init()}catch(e){fail(e)}
