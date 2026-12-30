import * as T from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {courtyard} from './ground.js';
const $=s=>document.getElementById(s), V=(...x)=>new T.Vector3(...x);
const state={clip:'All',f:0,speed:1,run:false,cam:'wide',loop:true,trail:false,light:false,plain:false,angle:0};
const target=V(...RAW.target).multiplyScalar(.001);
const offsets={Takeoff:0,Hover:84,Dive:228};
const duration={...RAW.lengths,All:356};
const labels={
 All:[[0,'Покой'],[20,'Отрыв'],[55,'Подъём'],[132,'Зависание'],[244,'Замах'],[263,'Пике'],[284,'Укол'],[308,'Отход'],[356,'Возврат']],
 Takeoff:[[0,'Покой'],[11,'Створки'],[20,'Отрыв'],[36,'Подъём'],[61,'Торможение'],[84,'Зависание']],
 Hover:[[0,'Верх взмаха'],[RAW.beat/2,'Вниз'],[RAW.beat,'Вверх'],[36,'Крен'],[72,'Полцикла'],[144,'Стык']],
 Dive:[[0,'Зависание'],[16,'Замах'],[27,'Наклон'],[39,'Пике'],[56,'Укол'],[72,'Отход'],[104,'Торможение'],[128,'Возврат']]
};
const phases={Takeoff:[[0,'Подготовка'],[9,'Раскрытие'],[20,'Взлёт'],[54,'Торможение'],[73,'Зависание']],
 Hover:[[0,'Зависание']],Dive:[[0,'Замах'],[17,'Наклон'],[28,'Пикирование'],[48,'Вынос жала'],[55,'Укол'],[58,'Выход из пике'],[75,'Отход'],[107,'Зависание']]};
const cams={
 wide:[-1,.38,.07,4.35],follow:[-.57,.39,1.,1.24],side:[-1,.13,.025,1.14],
 front:[0,.16,1,.99],top:[0,1,.0001,1.04],strike:[-1,.17,.22,1.19],
 high:[-.9,1.25,-.7,4.7],attack:[-1,.24,.14,3.8],
 tact16:[-1,1.46,1,16],tact32:[-1,1.46,1,32]
};
const end=()=>duration[state.clip];
const at=()=>{
 if(state.clip!=='All')return [state.clip,state.f];
 const key=state.f<84?'Takeoff':state.f<228?'Hover':'Dive';
 return [key,state.f-offsets[key]];
};
const smooth=(a,b,t)=>{const u=Math.max(0,Math.min(1,(t-a)/(b-a)));return u*u*(3-2*u)};
async function boot(){
 const canvas=$('model'),field=$('field');
 const r=new T.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true,powerPreference:'high-performance'});
 r.setPixelRatio(Math.min(1.75,devicePixelRatio));
 r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap;
 const asset=await new GLTFLoader().parseAsync(Uint8Array.from(atob(RAW.data),c=>c.charCodeAt(0)).buffer,'');
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.005,160);
 const orbit=new OrbitControls(camera,canvas);orbit.minZoom=.42;orbit.maxZoom=7;orbit.rotateSpeed=.86;
 const sun=new T.DirectionalLight(0xffefd4,2.38);sun.position.set(1.4,6,-1.7);
 sun.target.position.set(0,.35,1.03);sun.castShadow=true;
 sun.shadow.mapSize.set(1536,1536);Object.assign(sun.shadow.camera,{left:-2.7,right:2.7,top:2.7,bottom:-2.7,near:.1,far:16});
 sun.shadow.bias=-.00015;sun.shadow.normalBias=.0011;
 const rim=new T.DirectionalLight(0xbbdbff,1.75);rim.position.set(-3,1,-3);
 const fill=new T.DirectionalLight(0xffecd4,1.19);fill.position.set(-.7,1,3);
 const hemi=new T.HemisphereLight(0xfffaff,0x998e78,1.46);
 scene.add(asset.scene,sun,sun.target,rim,hemi,fill);
 const world=courtyard(scene,target);
 scene.background=new T.Color(0xe4ddca);
 const parts={},joints={};
 asset.scene.traverse(m=>{
   if(m.isSkinnedMesh){
     m.frustumCulled=false;m.castShadow=true;parts[m.userData.label]=m;
     if(m.userData.label.startsWith('Membrane'))m.material.emissiveIntensity=1.25;
   }
   if(m.isBone)joints[m.userData.label]=m;
 });
 if(Object.keys(parts).length!==14||Object.keys(joints).length!==130)throw Error('Неожиданный состав модели');
 const skeleton=parts.Body.skeleton;
 const mixer=new T.AnimationMixer(asset.scene),acts={};
 for(const a of asset.animations){
   const ac=mixer.clipAction(a);ac.setLoop(T.LoopOnce,1);ac.clampWhenFinished=true;acts[a.name]=ac;
 }
 let action,dirty=true,last=null,prevFocus=null,pending=0;
 const trail=new T.Group();scene.add(trail);
 function evaluate(key,f){
   if(action!==acts[key]){if(action)action.stop();action=acts[key];action.reset().play()}
   action.paused=false;mixer.setTime(f/60);
   asset.scene.updateMatrixWorld(true);skeleton.update();
   return joints.Thorax.getWorldPosition(V());
 }
 function paths(){
   for(const [key,a,b,color] of [['Takeoff',0,84,0x174943],['Dive',0,56,0xb64419],['Dive',56,128,0x174943]]){
     const pts=[];for(let i=a;i<=b;i++)pts.push(evaluate(key,i));
     const g=new T.BufferGeometry().setFromPoints(pts);
     const line=new T.Line(g,new T.LineDashedMaterial({color,dashSize:.043,gapSize:.025,transparent:true,opacity:.91}));
     line.computeLineDistances();line.name=key;trail.add(line);
     for(let i=0;i<pts.length;i+=8){
       const dot=new T.Mesh(new T.SphereGeometry(.014,9,6),new T.MeshBasicMaterial({color}));
       dot.name=key;dot.position.copy(pts[i]);trail.add(dot);
     }
   }
 }
 paths();
 function sync(){
   for(const key of ['clip','cam'])for(const b of document.querySelectorAll('[data-'+key+']'))
      b.setAttribute('aria-pressed',String(b.dataset[key]===state[key]));
   for(const id of ['trail','plain','loop','light'])$(id).setAttribute('aria-pressed',String(state[id]));
   $('fieldSize').value=state.cam.startsWith('tact')?state.cam.slice(4):'';
   $('slider').max=end();$('speed').value=String(state.speed).replace('0.','.');
   $('marks').innerHTML=labels[state.clip].map(([f,w])=>'<button data-f="'+f+'">'+w+'</button>').join('');
   for(const n of ['stamp','caption','frame'])$(n).hidden=state.plain;
   trail.visible=state.trail&&!state.plain;
   for(const line of trail.children)line.visible=state.clip==='All'||state.clip===line.name;
   sun.intensity=state.light?.6:2.38;sun.color.set(state.light?0xffac62:0xffefd4);
   hemi.intensity=state.light?.92:1.46;hemi.color.set(state.light?0xa9d0ff:0xfffaff);
   rim.intensity=state.light?1.8:1.75;fill.intensity=state.light?.46:1.19;
   scene.background.set(state.light?0x344351:0xe4ddca);
 }
 function lens(){
   const w=field.clientWidth,h=field.clientHeight,aspect=w/h;
   const d=cams[state.cam][3];
   const height=state.cam.startsWith('tact')?d:Math.max(d/aspect,d*(state.cam==='wide'?.66:.83));
   camera.left=-height*aspect*.5;camera.right=-camera.left;camera.top=height*.5;camera.bottom=-camera.top;
   camera.updateProjectionMatrix();
 }
 function size(){r.setSize(field.clientWidth,field.clientHeight,false);lens();dirty=true}
 function cameraAt(key){
   const [x,y,z]=cams[key];state.cam=key;camera.zoom=1;
   const v=V(x,y,z).normalize().applyAxisAngle(V(0,1,0),state.angle*Math.PI/180);
   orbit.target.set(0,0,0);prevFocus=V();camera.position.copy(v.multiplyScalar(45));
   orbit.update();lens();
 }
 function draw(){
   const [key,f]=at(),point=evaluate(key,f),tactical=state.cam.startsWith('tact');
   let aim;
   if(['wide','high','attack'].includes(state.cam)||tactical)aim=V(0,state.cam==='attack'?1.26:1.,1.16);
   else if(state.cam==='strike'){
     const near=key==='Dive'?smooth(34,54,f)-smooth(58,77,f):0;
     aim=point.clone().add(V(0,.075,0)).lerp(target.clone().add(V(0,.30,-.13)),near);
   }
   else{
     // Match the broad trajectory, leave the slow hover displacement visible.
     const hold=key==='Hover'?1:key==='Takeoff'?smooth(45,76,f):1.-smooth(1,16,f)+smooth(99,123,f);
     aim=point.clone().lerp(V(0,1.68,0),hold);
     aim.y+=.063;aim.z-=.03;
   }
   if(prevFocus){const move=aim.clone().sub(prevFocus);camera.position.add(move);orbit.target.add(move)}
   prevFocus=aim.clone();camera.updateMatrixWorld();
   world.scale.visible=tactical;
   const h=Math.max(0,point.y-.1686);
   world.spot.position.x=point.x;world.spot.position.z=point.z;
   world.spot.scale.setScalar(1+h*.84);
   world.spot.material.opacity=.66/(1+5*h);
   world.cap.emissive.set(0xff6d1d);
   world.cap.emissiveIntensity=key==='Dive'&&f>=56?.74*(1.-smooth(56,65,f)):0;
   r.render(scene,camera);
   const name=phases[key].filter(([a])=>a<=f).at(-1)[1];
   $('stamp').textContent=name;
   $('frame').textContent=(state.f/60).toFixed(2).replace('.',',')+' с   ·   '+Number(state.f.toFixed(2)).toLocaleString('ru')+' / '+end();
   $('caption').textContent=tactical?'Поле '+state.cam.slice(4)+' м по высоте. Фигура 1,75 м.':state.cam==='strike'?'Мишень на высоте 63 см':state.trail?'След груди · Точки через 8 кадров':'';
   $('slider').value=state.f;$('run').textContent=state.run?'Пауза':'Пуск';
   let k=0;labels[state.clip].forEach(([f],i)=>{if(Math.abs(f-state.f)<Math.abs(labels[state.clip][k][0]-state.f))k=i});
   [...$('marks').children].forEach((el,i)=>el.classList.toggle('current',i===k));
   dirty=false;
 }
 function set(opts){
   if(opts.clip&&opts.clip!==state.clip&&opts.f==null)opts.f=0;
   Object.assign(state,opts);if(opts.cam)cameraAt(opts.cam);
   state.f=Math.max(0,Math.min(end(),state.f));sync();draw();
 }
 function seek(f){state.f=Math.max(0,Math.min(end(),f));state.run=false;draw()}
 function play(){set({run:!state.run,f:state.f>=end()?0:state.f})}
 $('run').onclick=play;
 $('prev').onclick=()=>seek(Math.round(state.f)-1);$('next').onclick=()=>seek(Math.round(state.f)+1);
 $('slider').oninput=e=>seek(+e.target.value);
 $('marks').onclick=e=>{if(e.target.dataset.f!=null)seek(+e.target.dataset.f)};
 $('speed').onchange=e=>state.speed=+e.target.value;
 $('fieldSize').onchange=e=>set({cam:e.target.value?'tact'+e.target.value:'wide',angle:0});
 for(const id of ['trail','loop','light','plain'])$(id).onclick=()=>set({[id]:!state[id]});
 for(const b of document.querySelectorAll('button[data-cam],button[data-clip]')){
   b.onclick=()=>{
     const {cam,clip}=b.dataset;
     if(cam==='strike')set({cam,clip:'Dive',f:56,angle:0,run:false});
     else if(cam)set({cam,angle:0});
     else set({clip,f:0,run:true,loop:clip!=='Takeoff',...(state.cam==='strike'||clip==='Hover'&&state.cam==='wide'?{cam:'follow'}:{})});
   }
 }
 window.addEventListener('keydown',e=>{
   if(e.target.matches('select,input')||e.ctrlKey||e.altKey||e.metaKey)return;
   if(e.code==='Space'){e.preventDefault();if(!e.repeat)play()}
   if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();seek(Math.round(state.f)+(e.key==='ArrowRight'?1:-1))}
   if(e.code==='KeyR'){set({cam:state.cam,angle:0})}
 });
 canvas.ondblclick=()=>set({cam:state.cam,angle:0});
 orbit.addEventListener('change',()=>dirty=true);
 new ResizeObserver(size).observe(field);
 function tick(now){
   const dt=60*Math.min(.10,(now-(last??now))/1000);
   if(state.run)pending+=dt;else pending=0;
   // At most 60 automatic animation updates per second on fast displays.
   // Camera interaction and manual sub-frame seeks are independent.
   const advance=RAW.beat===6?Math.floor(pending+.008):pending;
   if(state.run&&advance>0){
     state.f+=advance*state.speed;pending-=advance;
     if(state.f>=end()){
       if(!state.loop){state.f=end();state.run=false}
       else state.f=(state.clip==='All'?84:0)+state.f-end();
     }
     dirty=true;
   }
   if(dirty)draw();last=now;requestAnimationFrame(tick);
 }
 $('error').hidden=true;size();set({cam:'wide'});requestAnimationFrame(tick);
 window.studio={set,seek,state,renderer:r,asset,skeleton,joints,parts,camera,world,target};
}
boot().catch(e=>{$('error').hidden=false;$('error').textContent='Ошибка просмотра. '+e.message;console.error(e)});
