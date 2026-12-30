import * as T from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
const $=s=>document.getElementById(s);
const V=(...x)=>new T.Vector3(...x);
const angles={hero:[.57,.32],0:[0,0],1:[Math.PI/2,0],2:[Math.PI,0],3:[-Math.PI/2,0],top:[0,Math.PI/2],bottom:[0,-Math.PI/2],jaw:[.35,-.32]};
const labels=['Анфас','Нос влево','Сзади','Нос вправо'];
const press=(b,v)=>b.setAttribute('aria-pressed',String(v));
const canvas=$('model'),stage=$('stage'),section=document.querySelector('section');
const state={mode:'color',layout:'solo',view:'hero',spin:false};
async function init(){
 const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,preserveDrawingBuffer:true});
 renderer.outputColorSpace=T.SRGBColorSpace;
 renderer.setPixelRatio(Math.min(2,window.devicePixelRatio));
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.01,30);
 const orbit=new OrbitControls(camera,canvas);
 orbit.enableDamping=false;
 orbit.minZoom=.42;orbit.maxZoom=12;orbit.rotateSpeed=.82;orbit.autoRotateSpeed=2;
 const glb=await new GLTFLoader().parseAsync(Uint8Array.from(atob(INPUT.model),c=>c.charCodeAt(0)).buffer,'');
 scene.add(glb.scene);
 const meshes=[];
 const clay=new T.MeshStandardMaterial({color:0xb8a893,roughness:.88,side:T.DoubleSide});
 const wire=new T.MeshBasicMaterial({color:0x21464b,wireframe:true});
 glb.scene.traverse(m=>{if(m.isMesh){m.original=m.material;meshes.push(m)}});
 const box=new T.Box3().setFromObject(glb.scene,true),size=box.getSize(V()),center=box.getCenter(V());
 const maxDim=Math.max(...size.toArray());
 let tris=meshes.reduce((s,m)=>s+(m.geometry.index?.count||m.geometry.attributes.position.count)/3,0);
 $('counts').textContent=tris.toLocaleString('ru-RU')+' треугольников · без скелета';
 const sun=new T.DirectionalLight(0xffefd7,2.1);sun.position.set(-3,4,3);
 const rim=new T.DirectionalLight(0xd0e2ff,2.0);rim.position.set(1,2,-3);
 const fill=new T.DirectionalLight(0xffead3,.72);fill.position.set(2,-2,1.5);
 scene.add(sun,rim,fill,new T.HemisphereLight(0xfffaff,0xe9dbcf,1.87));
 $('strip').innerHTML=INPUT.art.map((img,i)=>'<figure><img alt="'+labels[i]+'" src="data:image/png;base64,'+img+'"><figcaption>'+labels[i]+'</figcaption></figure>').join('');
 let dirty=true;
 function render(){renderer.render(scene,camera);dirty=false}
 function resize(){
  const w=stage.clientWidth,h=stage.clientHeight;if(!w||!h)return;
  renderer.setSize(w,h,false);
  const a=w/h;
  const dim=Math.max(1,1/a)*((state.layout==='pair'?1.09:state.view==='hero'?1.09:1.13)*maxDim);
  camera.left=-dim*a*.5;camera.right=-camera.left;camera.top=dim*.5;camera.bottom=-camera.top;
  camera.updateProjectionMatrix();dirty=true
 }
 function ui(){
  for(const key of ['solo','pair','refs'])press($(key),key===state.layout);
  for(const b of document.querySelectorAll('[data-m]'))press(b,b.dataset.m===state.mode);
  for(const b of document.querySelectorAll('[data-v]'))press(b,b.dataset.v===state.view&&state.layout!=='refs');
  press($('spin'),state.spin);$('spin').textContent=state.spin?'Остановить':'Вращать';
  section.classList.toggle('compare',state.layout==='pair');
  $('strip').style.display=state.layout==='refs'?'grid':'none';
  $('label').textContent=state.layout==='pair'?'Объём · '+labels[+state.view]:'Проба · надкрылья закрыты';
  if(state.layout==='pair')$('guide').querySelector('img').src='data:image/png;base64,'+INPUT.art[+state.view];
  orbit.autoRotate=state.spin;
  for(const m of meshes)m.material=state.mode==='clay'?clay:state.mode==='wire'?wire:m.original;
  dirty=true;
 }
 function view(name){
  state.view=String(name);state.spin=false;
  if(state.layout==='refs'||(!(name in labels)&&state.layout==='pair'))state.layout='solo';
  ui();resize();
  const [a,e]=angles[name];
  orbit.target.copy(center);
  if(name==='jaw')orbit.target.add(V(0,-.076,.276).multiplyScalar(maxDim));
  camera.zoom=name==='jaw'?1.95:1;
  camera.position.copy(orbit.target).addScaledVector(V(Math.sin(a)*Math.cos(e),Math.sin(e),Math.cos(a)*Math.cos(e)),3.3);
  camera.updateProjectionMatrix();orbit.update();render();
 }
 function mode(name){if(state.layout==='refs'){state.layout='solo';view('hero')}state.mode=name;ui();render()}
 for(const b of document.querySelectorAll('[data-m]'))b.onclick=()=>mode(b.dataset.m);
 for(const b of document.querySelectorAll('[data-v]'))b.onclick=()=>view(b.dataset.v);
 $('solo').onclick=()=>{state.layout='solo';view(state.view||'hero')};
 $('pair').onclick=()=>{state.layout='pair';view(labels[+state.view]&&state.view?state.view:'0')};
 $('refs').onclick=()=>{state.spin=false;state.layout='refs';ui()};
 $('reset').onclick=()=>{state.layout='solo';view('hero')};
 $('spin').onclick=()=>{if(state.layout!=='solo'){state.layout='solo';view(state.view||'hero')}
  state.spin=!state.spin;state.view='';ui()};
 $('light').onclick=()=>press($('light'),document.body.classList.toggle('night'));
 canvas.ondblclick=()=>view(state.view||'hero');
 orbit.addEventListener('change',()=>dirty=true);
 orbit.addEventListener('start',()=>{
   if(state.layout==='pair')$('label').textContent='Свободный ракурс · выберите вид для совмещения';
   if(state.spin){state.spin=false;ui()}
 });
 $('note').style.display='none';
 new ResizeObserver(resize).observe(stage);
 view('hero');
 let last=performance.now();
 function loop(now){
   if(state.spin)orbit.update(Math.min(.05,Math.max(0,now-last)/1000));
   if(dirty)render();last=now;requestAnimationFrame(loop);
 }
 requestAnimationFrame(loop);
 window.trident={view,mode,render,resize,state,camera,box,size,center,meshes,renderer};
}
init().catch(err=>{$('note').textContent='Нужен браузер с WebGL 2';console.error(err)});
