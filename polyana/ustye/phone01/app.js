import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {gunzipSync} from 'fflate'
const $=q=>document.querySelector(q), canvas=$('canvas'),msg=$('#msg'), models=$('#models'), action=$('#action'),bar=$('input'),play=$('#play'),all=$('#all')
const names={alert:'Насторожиться',bite:'Укус',fall:'Падение',hit:'Получение удара',interrupt:'Прерывание',miss:'Промах',prepare:'Подготовка',run:'Бег',runTrot:'Бег → рысь',start:'Разгон',stop:'Торможение',strike:'Атака',trot:'Рысь',trotIn:'Выход на рысь',trotOut:'Остановка с рыси',trotRun:'Рысь → бег',trotWalk:'Рысь → шаг',walk:'Шаг',walkIn:'Начало шага',walkOut:'Конец шага',walkTrot:'Шаг → рысь',recover:'Перекат',spring:'Подъём с бока',launch:'Выход в бег',Brake:'Торможение',Sidestep:'Боковой ход',Sweep:'Взмах клешнёй',Ambush:'Засада',Snatch:'Захват',Bury:'Зарыться',Cleave:'Раскол',Idle:'Покой',Close:'Сомкнуть',Hold:'Удержание',Open:'Раскрыться',Brace:'Упор',Charge:'Разбег',Ram:'Таран',Stand:'Стойка',Cover:'Накрыть',Wait:'Ожидание',Loop:'Петля',Snap:'Хлопок',Crawl:'Ползти',Duck:'Пригнуться',Run:'Бег',Launch:'Взлёт',Perch:'На опоре',Slap:'Шлепок',Turn:'Разворот'}
for(let s of ['Left','Right']){
 let d=s==='Left'?' влево':' вправо'
 for(let [k,v] of Object.entries({flank:'Обход',watch:'Взгляд',block:'Блок',pin:'Прижать',release:'Отпустить'}))names[k+s]=v+d
 for(let [k,v] of Object.entries({Brake:'Торможение',Step:'Шаг',Turn:'Поворот'}))names[k+s[0]]=v+d
 for(let n of [90,180,360]){
 names['leap'+s+n]='Прыжок'+d+' '+n+'°'
 names[s.toLowerCase()+n]='Поворот'+d+' '+n+'°'}
 names['step'+s+45]='Шаг'+d+' 45°'
}
const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true})
renderer.setPixelRatio(Math.min(2,devicePixelRatio))
const scene=new T.Scene(),camera=new T.PerspectiveCamera(34,1,.01,100),ctrl=new OrbitControls(camera,canvas)
ctrl.enablePan=false;ctrl.maxPolarAngle=1.69;ctrl.minDistance=.5;ctrl.maxDistance=16
scene.add(new T.HemisphereLight(0xfff8ee,0xc0ad99,1.65))
for(let [x,y,z,c,p] of [[4,6,3,0xffe6c1,2.4],[-3,3,-4,0xb7eaff,3.8]]){
 const l=new T.DirectionalLight(c,p);l.position.set(x,y,z);scene.add(l)
}
const disk=document.createElement('canvas');disk.width=disk.height=128
const ctx=disk.getContext('2d'),g=ctx.createRadialGradient(64,64,0,64,64,64)
g.addColorStop(0,'#000a');g.addColorStop(1,'#0000');ctx.fillStyle=g;ctx.fillRect(0,0,128,128)
const shadow=new T.Mesh(new T.PlaneGeometry(2.35,2.35),new T.MeshBasicMaterial({map:new T.CanvasTexture(disk),transparent:true,depthWrite:false}))
shadow.rotation.x=-Math.PI/2;scene.add(shadow)
for(let r of [1.12,1.17]){
 let m=new T.Mesh(new T.RingGeometry(r,r+.005,128),new T.MeshBasicMaterial({color:0xf4deb3,transparent:true,opacity:.22,side:T.DoubleSide}))
 m.rotation.x=-Math.PI/2;scene.add(m)
}
let obj,mixer,clips,seq=[],len=0,time=0,speed=1,running=false,current,token=0,id,level=.4,dirty=true
function home(){
 ctrl.target.set(0,level,0)
 camera.position.set(id<=3?1.85:.72,.67,id<=3?-1:1).normalize().multiplyScalar(4.65/Math.min(1,camera.aspect)).add(ctrl.target)
 ctrl.update();dirty=true
}
function resize(){
 let {clientWidth:w,clientHeight:h}=canvas
 renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();home()
}
new ResizeObserver(resize).observe(canvas)
ctrl.addEventListener('change',()=>dirty=true)
$('#home').onclick=home
$('#orbit').onclick=e=>{ctrl.autoRotate=e.target.classList.toggle('on')}
function pause(p){running=!p;play.textContent=p?'▶ Пуск':'Ⅱ Пауза'}
function pose(){
 let t=time,part=seq[0]
 if(!part)return
 for(part of seq){if(t<=part.duration)break;t-=part.duration}
 if(current!==part){mixer.stopAllAction();current=part}
 let a=mixer.clipAction(part);a.reset().setLoop(T.LoopOnce,1).play();a.clampWhenFinished=true;a.time=Math.min(t,part.duration);mixer.update(0)
 bar.value=time/len*1000;$('output').textContent=time.toFixed(1)+' / '+len.toFixed(1)+' с';dirty=true
}
function choose(k,start=true){
 if(!clips?.length)return
 action.selectedIndex=(k+clips.length)%clips.length
 seq=clips[action.selectedIndex][1];len=seq.reduce((v,c)=>v+c.duration,0);time=0;pause(!start);pose()
}
play.onclick=()=>{if(time>=len)time=0;pause(running)}
action.onchange=()=>choose(action.selectedIndex)
$('#next').onclick=()=>choose(action.selectedIndex+1)
$('#prev').onclick=()=>choose(action.selectedIndex-1)
bar.oninput=()=>{pause(true);time=len*bar.value/1000;pose()}
$('#speed').onclick=e=>{speed=speed===1?.5:speed===.5?.25:1;e.target.textContent=speed+'×'}
all.onclick=()=>{if(all.classList.toggle('on'))pause(false)}
function dispose(o){
 o?.traverse(m=>{if(!m.isMesh)return
 m.geometry.dispose();m.skeleton?.dispose()
 for(let mat of [].concat(m.material)){for(let t of Object.values(mat))if(t?.isTexture){t.dispose();t.image?.close?.()}mat.dispose()}
 })
}
async function load(k,auto=false){
 const ticket=++token
 models.selectedIndex=k;pause(true);clips=[];seq=[];current=null;len=time=0
 action.replaceChildren();$('output').textContent='';bar.value=0
 const [num,title,family,str]=cards[k];id=num
 $('h1').textContent=title;$('#family').textContent=family+'  /  '+String(k+1).padStart(2,'0')+' из '+cards.length
 let b=$('#list').children[k];$('#list .on')?.classList.remove('on');b.classList.add('on');b.scrollIntoView({block:'nearest',inline:'center'})
 msg.textContent='Загрузка…'
 for(let e of document.querySelectorAll('footer .row > *'))e.disabled=true
 if(obj){scene.remove(obj);dispose(obj);obj=mixer=null;dirty=true}
 try{
 await new Promise(requestAnimationFrame)
 const bytes=gunzipSync(Uint8Array.from(atob(str),x=>x.charCodeAt(0)))
 const model=await new GLTFLoader().parseAsync(bytes.buffer,'')
 if(ticket!==token){dispose(model.scene);return}
 obj=model.scene;scene.add(obj)
 obj.traverse(m=>{if(m.isMesh)m.frustumCulled=false})
 const box=new T.Box3().setFromObject(obj,true),center=box.getCenter(new T.Vector3()),size=box.getSize(new T.Vector3()),scale=2/Math.max(...size.toArray())
 const group=new T.Group();scene.add(group);group.add(obj);group.scale.setScalar(scale);group.position.set(-center.x,-box.min.y,-center.z).multiplyScalar(scale)
 obj=group;level=size.y*scale/2;home()
 mixer=new T.AnimationMixer(obj)
 const map={}
 for(let a of model.animations){
 let key=a.name.split('_').pop()
 map[key]=a;clips.push([names[key]||key,[a]])}
 function combo(label,...keys){clips.unshift([label,keys.map(x=>map[x])])}
 if(map.recover)combo('Падение → перекат → стойка','fall','recover')
 if(map.spring)combo('Падение → подъём → бег','fall','spring','launch','run','run')
 if(map.Cleave)combo('Шаг → упор → раскол','StepL','BrakeL','Cleave')
 if(map.Close)combo('Раскрытие → захват','Open','Close','Hold')
 if(map.Sweep)combo('Ход → упор → взмах','Sidestep','Brake','Sweep')
 if(map.Snatch)combo('Ход → упор → захват','Sidestep','Brake','Snatch')
 if(map.Ram)combo('Разбег → таран','Charge','Ram')
 for(let [label] of clips)action.add(new Option(label))
 if(!clips.length)action.add(new Option('Этюд · без движений'))
 for(let e of document.querySelectorAll('footer .row > *'))e.disabled=!clips.length&&e.id!=='orbit'
 msg.textContent='';play.textContent=clips.length?'▶ Пуск':'Этюд';choose(0,auto)
 }catch(e){console.error(e);msg.textContent='Ошибка загрузки. Откройте файл в браузере.'}
}
cards.forEach(([i,title],k)=>{models.add(new Option(title));const b=document.createElement('button');b.textContent=title;b.onclick=()=>load(k,true);$('#list').append(b)})
models.onchange=()=>load(models.selectedIndex,true)
resize();load(0)
let last=performance.now()
function frame(now){
 const dt=Math.min(.1,(now-last)/1000);last=now
 if(running&&len){
 time+=dt*speed
 if(time>=len){if(all.classList.contains('on'))choose(action.selectedIndex+1);else time%=len}
 pose()}
 if(ctrl.autoRotate)ctrl.update(dt)
 if(dirty){renderer.render(scene,camera);dirty=false}
 requestAnimationFrame(frame)
}
requestAnimationFrame(frame)
