import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {gunzipSync} from 'fflate';

const $=q=>document.querySelector(q);
const items=JSON.parse($('#data').textContent);
const canvas=$('canvas'),bar=$('input'),menu=$('nav'),actions=$('select'),msg=$('#message');
const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.04,110);
const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:false,preserveDrawingBuffer:false});
renderer.setPixelRatio(Math.min(2,window.devicePixelRatio));
renderer.outputColorSpace=T.SRGBColorSpace;
renderer.shadowMap.enabled=true;
renderer.shadowMap.type=T.PCFSoftShadowMap;
scene.background=new T.Color(0x26373e);
const target=new T.Vector3(),controls=new OrbitControls(camera,canvas);
controls.enablePan=false;controls.minZoom=.42;controls.maxZoom=6;
controls.minPolarAngle=.03;controls.maxPolarAngle=Math.PI*.499;
const ambient=new T.HemisphereLight(0xfff6e8,0x69798a,1.63);
const sun=new T.DirectionalLight(0xffe6c6,2.4);
sun.position.set(-4,5,3);sun.castShadow=true;
Object.assign(sun.shadow.camera,{top:5,bottom:-5,left:-5,right:5,near:.1,far:17});
sun.shadow.camera.updateProjectionMatrix();sun.shadow.mapSize.set(1536,1536);
sun.shadow.normalBias=.009;sun.shadow.bias=-.00015;
const rim=new T.DirectionalLight(0xffe5bc,1.12);rim.position.set(1,3,-4);
const fill=new T.DirectionalLight(0xc3deff,.74);fill.position.set(3,2,2);
scene.add(ambient,sun,sun.target,rim,fill);
const floor=new T.Mesh(new T.PlaneGeometry(110,110),new T.MeshStandardMaterial({color:0x535f64,roughness:.96}));
floor.rotation.x=-Math.PI*.5;floor.position.y=-.00025;floor.receiveShadow=true;
scene.add(floor);
const grid=new T.GridHelper(88,176,0x9aaba9,0x98a39e);
grid.material.transparent=true;grid.material.opacity=.13;grid.position.y=.0003;scene.add(grid);
const sharedRoot=new T.Group(),body=new T.Group(),offset=new T.Group();
scene.add(sharedRoot);sharedRoot.add(offset);offset.add(body);
const band=new T.Mesh(new T.BoxGeometry(.036,.008,.20),new T.MeshStandardMaterial({color:0xbe562a,roughness:.67}));
band.castShadow=true;band.visible=false;body.add(band);
const well=new T.Mesh(new T.CircleGeometry(.405,48),new T.MeshBasicMaterial({color:0x593625}));
well.rotation.x=-Math.PI*.5;well.visible=false;body.add(well);
const feet=Array.from({length:8},()=>{
 const disc=new T.Mesh(new T.RingGeometry(.035,.058,20),new T.MeshBasicMaterial({side:T.DoubleSide,color:0x85e0c3}));
 disc.rotation.x=-Math.PI/2;disc.visible=false;scene.add(disc);return disc
});
let actor,mixer,track,model,queue,paths,link,palm,pins,revision=0;
let tick=0,speed=1,run=false,repeat=true,focus=false,foot=false,warm=false,dirty=true;
let loaded=false,oldTime=performance.now(),readyAt=0;
const tmp=new T.Vector3(),point=new T.Vector3(),up=new T.Vector3(0,1,0),q=new T.Quaternion(),q2=new T.Quaternion();
function dirtyNow(){dirty=true}
controls.addEventListener('change',dirtyNow);
function sizes(){
 const w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h||!model)return;
 renderer.setSize(w,h,false);
 const v=model.span*Math.max(.90,1.34/(w/h));
 camera.top=v/2;camera.bottom=-v/2;camera.left=-v*(w/h)/2;camera.right=-camera.left;camera.updateProjectionMatrix();dirty=true
}
new ResizeObserver(sizes).observe(canvas);
function reset(){
 if(!model)return;
 focus=false;$('#detail').classList.remove('on');
 const [az,el]=model.view.map(a=>a*Math.PI/180);
 camera.position.set(Math.sin(az)*Math.cos(el)*10,Math.sin(el)*10,Math.cos(az)*Math.cos(el)*10);
 controls.target.set(0,0,0);camera.zoom=1;sizes();controls.update();dirty=true
}
function playing(b){
 run=b;$('#play').textContent=b?'Пауза':'Пуск';$('#play').setAttribute('aria-pressed',String(b));
 oldTime=performance.now();readyAt=0;dirty=true
}
function interpolate(v,i,a){return v[i]+(a[i]-v[i])*frac}
let frac=0;
function sample(){
 if(!loaded)return;
 let part=queue.parts[0];
 for(const p of queue.parts)if(p.start<=tick)part=p;
 const desc=model.moves[part.role],f=Math.min(desc.ticks,Math.max(0,tick-part.start));
 const i=Math.min(Math.floor(f),desc.ticks-1);
 frac=f-i;
 if(link!==part){
  if(track)track.stop();
  track=mixer.clipAction(paths[desc.name]).reset().setLoop(T.LoopOnce,1).play();
  track.clampWhenFinished=true;track.paused=true;link=part;
  $('#part').textContent=desc.label
 }
 track.time=Math.min(f/120,track.getClip().duration);
 mixer.update(0);
 offset.position.set(part.base[0],0,part.base[1]);offset.rotation.y=part.base[2];
 const a=desc.root[i],b=desc.root[i+1];
 body.position.set(interpolate(a,0,b),0,interpolate(a,1,b));body.rotation.y=interpolate(a,2,b);
 band.visible=!!(desc.strap&&f>=desc.visible[0]&&f<=desc.visible[1]);
 if(band.visible){
  const k=Math.min(i,desc.strap.length-2),start=desc.strap[k],end=desc.strap[k+1];
  band.position.fromArray(start).lerp(tmp.fromArray(end),f-k);
  band.quaternion.fromArray(start,3).slerp(q.fromArray(end,3),f-k);
 }
 well.visible=['Strain','Sink','Free','Bury'].includes(part.role);
 well.position.set(-.6,.0015,1.47);
 sharedRoot.updateMatrixWorld(true);
 let n=0;
 for(let j=0;j<pins.length;j++){
  const [name,bone,pin]=pins[j],down=desc.contacts[name].some(([lo,hi])=>lo-1e-5<=f/120&&f/120<=hi+1e-5);
  if(down)n++;
  const marker=feet[j];marker.visible=foot;
  if(foot){
   marker.position.copy(pin).applyMatrix4(bone.matrixWorld);
   marker.position.y=.005;
   marker.material.color.setHex(down?0x76f2c5:0xff9a5a)
  }
 }
 $('#count').textContent='Опор '+n+' / 8';
 body.getWorldPosition(point);
 target.copy(point).add(tmp.set(0,model.view[2],model.view[3]));
 if(focus){
  const side=part.role==='Nip'?'L':'R';
  const pivot=palm[side];
  target.copy(pivot.point).applyMatrix4(pivot.bone.matrixWorld)
 }
 camera.position.add(tmp.subVectors(target,controls.target));controls.target.copy(target);
 controls.update();
 bar.value=tick;$('#time').textContent=((tick/120).toFixed(2)+' / '+(queue.ticks/120).toFixed(2)+' с').replaceAll('.',',');
 canvas.dataset.role=part.role;canvas.dataset.key=model.key;
 dirty=true
}
function choose(index,start=false){
 if(!loaded)return;
 index=(index+model.choices.length)%model.choices.length;
 actions.selectedIndex=index;queue=model.choices[index];link=null;tick=0;bar.max=queue.ticks;
 playing(start);sample()
}
function cleanup(){
 if(!actor)return;
 mixer.stopAllAction();mixer.uncacheRoot(actor);body.remove(actor);
 actor.traverse(o=>{if(!o.isMesh)return;o.geometry.dispose();o.skeleton?.dispose();
 for(const mat of [].concat(o.material)){for(const val of Object.values(mat))if(val?.isTexture){val.dispose();val.image?.close?.()}mat.dispose()}});
 actor=null;track=null
}
function bone(name){
 const obj=actor.getObjectByName(name)||actor.getObjectByName(name.replaceAll('.',''));
 if(!obj)throw Error('bone '+name);return obj
}
async function load(id){
 const order=++revision;playing(false);loaded=false;cleanup();
 model=items[id];
 msg.textContent='Загрузка…';
 for(const [j,node] of Array.from(menu.children).entries())node.classList.toggle('on',j===id);
 $('h1').textContent=model.title;$('#kind').textContent=model.key+'   /   '+model.tag.toUpperCase();
 $('#meta').textContent=Object.keys(model.moves).length+' клипов   ·   '+model.family+' связок';
 actions.replaceChildren();
 for(const sel of document.querySelectorAll('footer button, footer input, select'))sel.disabled=true;
 try{
  await new Promise(requestAnimationFrame);
  if(order!==revision)return;
  const bytes=gunzipSync(Uint8Array.from(atob(model.bytes),x=>x.charCodeAt(0)));
  const gltf=await new GLTFLoader().parseAsync(bytes.buffer,'');
  if(order!==revision)return;
  actor=gltf.scene;body.add(actor);sharedRoot.scale.setScalar(model.scale);
  actor.traverse(o=>{if(o.isMesh){o.castShadow=o.receiveShadow=true;o.frustumCulled=false}});
  pins=Object.entries(model.feet).map(([k,p])=>[k,bone(k),new T.Vector3(...p)]);
  palm={};for(const side of ['L','R'])palm[side]={bone:bone('palm.'+side),point:new T.Vector3(...model.focus[side])};
  mixer=new T.AnimationMixer(actor);
  paths=Object.fromEntries(gltf.animations.map(a=>[a.name,a]));
  if(gltf.animations.length!==Object.keys(model.moves).length)throw Error('clip count');
  actions.replaceChildren();
  const groups=['Связки','Общие движения','Свои приёмы','Прежние цельные движения'].map(name=>{let e=document.createElement('optgroup');e.label=name;actions.append(e);return e});
  model.choices.forEach((v,i)=>{
   let idx=0;
   if(i>=model.family){
    let role=v.parts[0].role;
    idx=i<model.family+10?1:['Sweep','Ambush','Snatch','Cleave','Bury'].includes(role)?3:2
   }
   groups[idx].append(new Option(v.label,i))
  });
  const sequence=[...actions.options].map(e=>model.choices[Number(e.value)]);
  model.choices=sequence;
  for(let i=0;i<sequence.length;i++)actions.options[i].value=String(i);
  for(const e of groups)if(!e.children.length)e.remove();
  for(const sel of document.querySelectorAll('footer button, footer input, select'))sel.disabled=false;
  msg.textContent='';loaded=true;reset();choose(0,false)
 }catch(e){msg.textContent='Не удалось открыть модель. Нужен браузер с WebGL 2.';console.error(e)}
}
function seek(t){playing(false);tick=Math.max(0,Math.min(queue.ticks,t));sample()}
function toggle(){if(!loaded)return;if(tick>=queue.ticks)tick=0;playing(!run)}
items.forEach((v,i)=>{const b=document.createElement('button');b.textContent=v.title;b.onclick=()=>load(i);menu.append(b)});
actions.onchange=()=>choose(actions.selectedIndex,true);
$('#play').onclick=toggle;
$('#prev').onclick=()=>choose(actions.selectedIndex-1,true);
$('#next').onclick=()=>choose(actions.selectedIndex+1,true);
$('#back').onclick=()=>seek(Math.round(tick/4)*4-4);
$('#forward').onclick=()=>seek(Math.round(tick/4)*4+4);
bar.oninput=()=>seek(Number(bar.value));
$('#repeat').onclick=e=>{repeat=!repeat;e.target.classList.toggle('on',repeat)};
$('#speed').onclick=e=>{speed=speed===1?.5:speed===.5?.25:1;e.target.textContent=String(speed).replace('.',',')+'×'};
$('#reset').onclick=()=>{reset();sample()};
$('#wire').onclick=e=>{foot=!foot;e.target.classList.toggle('on',foot);sample()};
$('#fire').onclick=e=>{
 warm=!warm;e.target.classList.toggle('on',warm);
 sun.color.setHex(warm?0xffab58:0xffe6c6);ambient.intensity=warm?1.09:1.63;
 rim.color.setHex(warm?0xb7dcff:0xffe5bc);dirty=true
};
$('#detail').onclick=e=>{focus=!focus;e.target.classList.toggle('on',focus);camera.zoom=focus?2.16:1;camera.updateProjectionMatrix();sample()};
addEventListener('keydown',e=>{
 if(e.target===actions||!loaded)return;
 if(e.code==='Space'){e.preventDefault();toggle()}
 if(e.code==='ArrowRight'||e.code==='ArrowLeft'){e.preventDefault();seek(tick+(e.code==='ArrowLeft'?-4:4))}
 if(/^[1-4]$/.test(e.key))load(Number(e.key)-1)
});
function draw(now){
 const delta=Math.min(.09,(now-oldTime)/1000);oldTime=now;
 if(run&&loaded){
  if(tick>=queue.ticks){
   if(!repeat)playing(false);
   else if(!readyAt)readyAt=now+460;
   else if(now>readyAt){tick=0;readyAt=0;link=null}
  }else tick=Math.min(queue.ticks,tick+delta*120*speed);
  sample()
 }
 if(dirty&&loaded){renderer.render(scene,camera);dirty=false}
 requestAnimationFrame(draw)
}
load(0);requestAnimationFrame(draw)
