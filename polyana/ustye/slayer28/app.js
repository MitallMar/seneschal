import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
const $=q=>document.querySelector(q), c=$('canvas'),s=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.01,30),r=new T.WebGLRenderer({canvas:c,alpha:true,antialias:true})
r.setPixelRatio(Math.min(2,devicePixelRatio))
const pm=new T.PMREMGenerator(r)
s.environment=pm.fromScene(new RoomEnvironment(),.035).texture
s.environmentIntensity=.86
pm.dispose()
for(const [x,y,z,t,p] of [[5,2,4,0xffe6d0,2.1],[-3,1,-4,0xb7d8ff,3],[-1,3,3,0xffffff,.85]]){
 let l=new T.DirectionalLight(t,p);l.position.set(x,y,z);s.add(l)
}
const ctrl=new OrbitControls(camera,c)
ctrl.minZoom=.42;ctrl.maxZoom=18
let models=[],mode=1,part=0,spin=false,dirty=true
ctrl.addEventListener('change',()=>dirty=true)
function layout(reset=false){
 const h=[2.43,.57,.375,.64][part],y=[1.10,.218,.417,1.98][part]
 const a=c.clientWidth/c.clientHeight,span=Math.max(h,(mode===1?(part===2?.71:.865):part===2?.30:.45)/a)
 r.setSize(c.clientWidth,c.clientHeight,false)
 camera.left=-span*a/2;camera.right=span*a/2;camera.top=span/2;camera.bottom=-span/2
 if(reset){camera.zoom=1;camera.position.set(.03,y+.03,5);ctrl.target.set(0,y,0)}
 camera.updateProjectionMatrix();ctrl.update()
 models.forEach((m,i)=>{m.visible=mode===1||mode===2*i;m.position.x=mode===1?(i-.5)*(part===2?.339:.443):0})
 dirty=true
}
function buttons(sel,fn){let list=[...document.querySelectorAll(sel+' button')]
 list.forEach((b,i)=>b.onclick=()=>{list.forEach(e=>e.classList.toggle('active',e===b));fn(i)})}
buttons('#view',i=>{mode=i;layout()})
buttons('#part',i=>{part=i;layout(true)})
$('#reset').onclick=()=>{models.forEach(m=>m.rotation.y=0);spin=false;$('#spin').classList.remove('active');layout(true)}
$('#keys').onclick=()=>$('dialog').showModal()
$('#wire').onclick=e=>{let wire=e.target.classList.toggle('active');s.traverse(o=>{if(o.isMesh)o.material.wireframe=wire});dirty=true}
$('#spin').onclick=e=>spin=e.target.classList.toggle('active')
function frame(t){
 if(spin){models.forEach(m=>m.rotation.y+=.012);dirty=true}
 if(dirty)r.render(s,camera)
 dirty=false;requestAnimationFrame(frame)
}
async function load(){
 $('aside').textContent='Загрузка моделей…'
 for(let ids of window.assets.assets){
 const bytes=new Uint8Array(await new Blob(ids.map(i=>{let s=atob(window.assets.chunks[i]),a=new Uint8Array(s.length);for(let j=0;j<a.length;j++)a[j]=s.charCodeAt(j);return a})).arrayBuffer())
 const gltf=await new GLTFLoader().parseAsync(bytes.buffer,'')
 s.add(gltf.scene);models.push(gltf.scene)
 }
 window.assets=null;$('aside').textContent=''
 layout(true);new ResizeObserver(()=>layout()).observe(c);frame()
}
load().catch(e=>{$('aside').textContent='Не удалось загрузить модели';console.error(e)})
