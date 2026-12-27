import * as T from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';

const $ = id=>document.getElementById(id);
const canvas = document.querySelector('canvas'), scene = new T.Scene();
const renderer = new T.WebGLRenderer({canvas,alpha:true,antialias:true});
renderer.setPixelRatio(Math.min(window.devicePixelRatio,2));
renderer.toneMapping=T.ACESFilmicToneMapping;
renderer.toneMappingExposure=1.18;
const pm = new T.PMREMGenerator(renderer), room = new RoomEnvironment();
scene.environment=pm.fromScene(room,.05).texture;
room.dispose();pm.dispose();
scene.environmentIntensity=.82;
const camera=new T.OrthographicCamera(-1,1,1,-1,.01,50);
camera.position.z=6;
const lamp=(x,y,z,c,p)=>{
  const o=new T.DirectionalLight(c,p);
  o.position.set(x,y,z);scene.add(o);
};
lamp(-2,3,4,0xffe6c6,2.1);
lamp(3,1,-2,0xc0e2ff,2);
lamp(1,-2,1,0xaccfe8,1);
const pivot=new T.Group(), model=new T.Group(), actor=new T.Group();
scene.add(pivot,actor);pivot.add(model);
const loader=new GLTFLoader(), memo=new Map();
const metal={Steel:0x9cadb8,Iron:0x474e59,Hide:0x8e4533,Wrap:0xb46738,
             Edge:0xe9e5d7,Bronze:0xd29142,Wood:0x956131};
const offset={grip:[0,-.17,0],pommel:[0,-.27,0],guard:[0,0,0],mark:[.102,-.10,.05],
              ricasso:[0,.12,0],blade:[0,.26,0]};
async function get(k){
  if(memo.has(k))return memo.get(k);
  const task=(async()=>{
    await new Promise((ok,fail)=>{
      const s=document.createElement('script');
      s.src='data/'+k+'.js';s.onload=ok;s.onerror=fail;document.head.appendChild(s);
    });
    const data=Uint8Array.from(atob(window.blobs[k]),a=>a.charCodeAt(0));
    delete window.blobs[k];
    const obj=(await loader.parseAsync(data.buffer,'')).scene;
    if(k.startsWith('raw')){
      obj.traverse(o=>{
        if(!o.isMesh)return;
        const kind=o.name.split('_')[0], g=window.parts[k][o.name].split('@')[0];
        o.position.add(new T.Vector3(...offset[g]));
        o.material=new T.MeshStandardMaterial({color:metal[kind],roughness:.48,
          metalness:['Hide','Wrap','Wood'].includes(kind)?.08:.63,flatShading:true});
      });
    }
    return obj;
  })();
  memo.set(k,task);return task;
}
let mode='full', skin='steel', low=false, theta=.21, pitch=-.07, zoom=1, dx=0,dy=0;
let width=1,height=1,frame=2,seq=0,far=false,personHeight=0;
const state=()=>[mode,skin,low?'lod':'detail'].join('-');
function render(){
  camera.zoom=zoom;
  camera.position.set(dx,dy,6);
  camera.updateProjectionMatrix();
  pivot.rotation.x=pitch;model.rotation.y=theta;
  renderer.render(scene,camera);
}
function frameView(){
  width=canvas.clientWidth;height=canvas.clientHeight;
  const a=width/height, narrow=a<1.12;
  renderer.setSize(width,height,false);
  const short=mode==='grip', scale=mode==='scale', split=mode==='parts';
  actor.visible=scale;
  pivot.position.set(scale?.45:0,0,0);
  pivot.rotation.set(0,0,scale?0:short?-.48:-Math.atan(a*.98),'ZXY');
  model.rotation.y=0;
  if(model.children.length)model.children[0].position.y=-(short?.066 : .564);
  if(short)frame=Math.max(.999, .84/a);
  else if(scale)frame=far?personHeight*height/100:Math.max(2.12,1.79/a);
  else{
    const b=new T.Box3().setFromObject(pivot,true),size=b.getSize(new T.Vector3());
    if(!b.isEmpty())pivot.position.sub(b.getCenter(new T.Vector3()));
    frame=Math.max(size.y,size.x/a)*(split?1.18:narrow?1.12:1.13);
  }
  camera.left=-frame*a/2;camera.right=frame*a/2;
  camera.top=frame/2;camera.bottom=-frame/2;
  render();
}
function reset(){
  zoom=1;dx=0;dy=0;
  theta=mode==='grip'?.52:.16;pitch=mode==='grip'?-.32:-.075;
  frameView();
}
function pressed(id,v){$(id).setAttribute('aria-pressed',String(v))}
async function change(home=false){
  const n=++seq, split=mode==='parts', scale=mode==='scale';
  const suffix=low?'_lod':'',k=(split?'raw':skin)+suffix;
  $('status').textContent='Загрузка модели…';
  let sword,man;
  try{[sword,man]=await Promise.all([get(k),scale?get('actor'):null])}
  catch(e){$('status').textContent='Модель недоступна. Откройте общий вид внизу страницы.';throw e}
  if(n!==seq)return;
  model.clear();model.add(sword);
  if(scale){
    actor.add(man);
    man.rotation.y=-.23;
    const b=new T.Box3().setFromObject(man,true), center=b.getCenter(new T.Vector3());
    actor.position.set(-.31-center.x,-.936-b.min.y,0);
    personHeight=b.max.y-b.min.y;
  }
  for(const btn of document.querySelectorAll('[data-mode]'))btn.setAttribute('aria-pressed',String(!far&&mode===btn.dataset.mode));
  pressed('far',far);
  for (const id of ['silver','blue'])$(id).disabled=split;
  pressed('silver',!split&&skin==='steel');pressed('blue',!split&&skin==='special');pressed('lod',low);
  const stats=window.recipe.checks['raw'+suffix], dim=window.dims;
  $('measure').textContent=({full:dim,grip:'Хват 122 + 122 мм · между центрами 216 мм',
    scale:'Общий масштаб · без примерки',parts:'Шесть узлов · '+stats.parts+' деталей'})[mode];
  $('count').textContent=split?'Отдельные детали Sculta':stats.triangles.toLocaleString('ru-RU')+' треугольников';
  $('download').href=(split?'':'coat/')+k+'.glb';
  $('download').download='E28-Skopa-'+k+'.glb';
  $('status').textContent='';
  if(home)reset();else frameView();
  canvas.dataset.ready=(far?'far-':'')+state();
}
for(const btn of document.querySelectorAll('[data-mode]'))btn.onclick=()=>{far=false;mode=btn.dataset.mode;change(true)};
$('far').onclick=()=>{far=!far;mode='scale';change(true)};
$('silver').onclick=()=>{skin='steel';change()};
$('blue').onclick=()=>{skin='special';change()};
$('lod').onclick=()=>{low=!low;change()};
$('home').onclick=reset;
$('flip').onclick=()=>{theta+=Math.PI;render()};
function magnify(t){
  if(far){
    const old=frame;
    far=false;pressed('far',false);frameView();zoom=frame/old;
    document.querySelector('[data-mode="scale"]').setAttribute('aria-pressed','true');
    canvas.dataset.ready=state();
  }
  zoom=Math.max(.1,Math.min(12,zoom*t));render();
}
$('plus').onclick=()=>magnify(1.33);$('minus').onclick=()=>magnify(1/1.33);
canvas.onwheel=e=>{e.preventDefault();magnify(Math.exp(-e.deltaY*.0012))};
canvas.oncontextmenu=e=>e.preventDefault();
let drag;
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,e.button===2||e.shiftKey]};
canvas.onlostpointercapture=()=>drag=null;
canvas.onpointermove=e=>{
  if(!drag)return;
  const x=e.clientX-drag[0],y=e.clientY-drag[1];
  drag[0]=e.clientX;drag[1]=e.clientY;
  if(drag[2]){dx-=x*frame/height/zoom;dy+=y*frame/height/zoom}
  else {theta+=x*.012;pitch=Math.max(-1.48,Math.min(1.48,pitch+y*.009))}
  render();
};
canvas.ondblclick=reset;
new ResizeObserver(frameView).observe(canvas);
change(true);
