import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

const $=id=>document.getElementById(id);
let renderer,scene,camera,geometry,root;
const cache=new Map(),loader=new GLTFLoader(),target=new T.Vector3(),ray=new T.Raycaster();
const clay=new T.MeshStandardMaterial({color:0xb8b6a8,roughness:.72,metalness:.1});
const chosen=new T.MeshStandardMaterial({color:0xf9b446,roughness:.42,metalness:.25});
const host=$('work');
let yaw=.29,pitch=.12,zoom=1,span=1,drag,visible=false,spin=false,token=0,raw=false,gray=false,split=0,parts=[],pick;
window.shelfData={};
function load(key){
    if(cache.has(key))return cache.get(key);
    const promise=new Promise((yes,no)=>{
        const tag=document.createElement('script');
        tag.src='data/'+key+'.js';
        tag.onerror=()=>no(new Error('Файл недоступен'));
        tag.onload=async()=>{
            try{
                const b=window.shelfData[key];delete window.shelfData[key];
                const decoded=Uint8Array.fromBase64?Uint8Array.fromBase64(b):Uint8Array.from(atob(b),ch=>ch.charCodeAt(0));
                yes((await loader.parseAsync(decoded.buffer,'')).scene);
            }catch(err){no(err)}finally{tag.remove()}
        };
        document.head.appendChild(tag)
    });
    cache.set(key,promise);
    return promise;
}
function draw(){
    if(!visible||!geometry||!host.clientWidth)return;
    const w=host.clientWidth,h=host.clientHeight,r=w/h;
    const radius=span*.66/zoom/Math.min(1,r)*(1+(raw?split*.005:0));
    camera.top=radius;camera.bottom=-radius;camera.right=radius*r;camera.left=-radius*r;
    camera.position.set(Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),Math.cos(yaw)*Math.cos(pitch)).multiplyScalar(5);
    camera.lookAt(0,0,0);camera.updateProjectionMatrix();
    renderer.render(scene,camera)
}
function resize(){
    if(!visible||!host.clientWidth)return;
    renderer.setSize(host.clientWidth,host.clientHeight,false);draw();
}
function pointer(e){
    if(!raw||!geometry)return;
    const box=host.getBoundingClientRect();
    ray.setFromCamera({x:(e.clientX-box.left)*2/box.width-1,y:1-(e.clientY-box.top)*2/box.height},camera);
    const hit=ray.intersectObject(geometry,true)[0]?.object;
    pick=pick===hit?null:hit;setSpread(split);
    $('part').textContent=pick?pick.name:'Щёлкните по детали, чтобы увидеть её имя'
}
function init(){
    renderer=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio,2));
    renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=.89;
    host.appendChild(renderer.domElement);
    scene=new T.Scene();root=new T.Group();scene.add(root);
    const room=new RoomEnvironment(),pmrem=new T.PMREMGenerator(renderer);
    scene.environment=pmrem.fromScene(room,.05).texture;scene.environmentIntensity=.85;
    room.dispose();pmrem.dispose();
    camera=new T.OrthographicCamera(-1,1,1,-1,.1,18);
    for(const [color,power,x,y,z] of [[0xffdfb5,2.1,-3,4,3],[0xbfe0ff,.92,3,.6,3],[0xfce6be,2.18,1,4,-3]]){
        const light=new T.DirectionalLight(color,power);light.position.set(x,y,z);scene.add(light)
    }
    scene.add(new T.HemisphereLight(0xfff8ec,0x6a5646,.51));
    const surface=renderer.domElement;
    surface.onpointerdown=e=>{drag={x:e.clientX,y:e.clientY,a:yaw,p:pitch};surface.setPointerCapture(e.pointerId)};
    surface.onpointermove=e=>{if(!drag)return;
        yaw=drag.a-(e.clientX-drag.x)*.009;pitch=T.MathUtils.clamp(drag.p+(e.clientY-drag.y)*.009,-1.558,1.558);draw()};
    surface.onpointerup=e=>{if(drag&&Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<4)pointer(e);drag=null};
    surface.onpointercancel=()=>drag=null;
    surface.onwheel=e=>{e.preventDefault();zoom=T.MathUtils.clamp(zoom*Math.exp(-e.deltaY*.0012),.42,5);draw()};
    surface.ondblclick=()=>setAngle('front');
    new ResizeObserver(resize).observe(host);
    resize();
}
export function stopView(){
    token++;visible=spin=false;
    $('spin').setAttribute('aria-pressed','false');
}
export function setAngle(key){
    pitch=0;zoom=1;yaw=({front:0,side:Math.PI/2,rear:Math.PI-.24})[key];
    draw()
}
export function setSpread(value){
    split=value;
    for(const p of parts){
        p.mesh.position.copy(p.origin);
        if(raw)p.mesh.position.addScaledVector(p.move,split/100);
        p.mesh.material=raw&&pick===p.mesh?chosen:gray?clay:p.paint
    }
    draw()
}
function rotate(){
    if(!spin||!visible)return;
    if(!drag)yaw+=.009;
    draw();requestAnimationFrame(rotate)
}
export function toggleSpin(){spin=!spin;if(spin)rotate();return spin}
export async function openView(code,key,plain,explode,amount,file){
    const id=++token;
    if(!visible){yaw=.29;pitch=.12;zoom=1}
    visible=true;
    const note=$('loading');note.hidden=false;note.textContent='Загружаю модель…';
    try{
        if(!renderer)init();
        const obj=await load(file);
        if(id!==token)return;
        raw=explode;gray=plain;split=amount;
        root.clear();
        root.position.set(0,0,0);
        root.updateMatrixWorld(true);
        geometry=obj;root.add(geometry);
        geometry.traverse(m=>{if(m.isMesh && m.userData.origin)m.position.copy(m.userData.origin)});
        const box=new T.Box3().setFromObject(geometry),dims=box.getSize(new T.Vector3());
        box.getCenter(target);span=Math.max(dims.x,dims.y,dims.z);
        root.position.copy(target).multiplyScalar(-1);
        parts=[];pick=null;
        obj.traverse(mesh=>{
            if(!mesh.isMesh)return;
            mesh.userData.origin??=mesh.position.clone();
            mesh.userData.finish??=mesh.material;
            if(mesh.userData.finish.map)mesh.userData.finish.map.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
            mesh.geometry.computeBoundingBox();
            const p=mesh.geometry.boundingBox.getCenter(new T.Vector3()).applyMatrix4(mesh.matrixWorld).sub(target);
            const sign=/sling|hook|seat|stop|tab|tie|palm|foot_/.test(mesh.name)?-1:1;
            const layer=/Oak|Lacquer/.test(mesh.name)?0:/Brass/.test(mesh.name)?3:1.55;
            mesh.userData.delta??=new T.Vector3(p.x*.56,p.y*.46,sign*span*layer*.205);
            parts.push({mesh,origin:mesh.userData.origin,paint:mesh.userData.finish,move:mesh.userData.delta});
        });
        note.hidden=true;host.dataset.mesh=code+'_'+key;host.dataset.count=parts.length;
        resize();setSpread(amount)
    }catch(err){
        if(id!==token)return;
        note.textContent='Просмотр 3D недоступен. Используйте «Щиты в Godot» в папке коллекции.';
        console.error(err)
    }
}
