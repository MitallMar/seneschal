import * as T from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
const $=s=>document.getElementById(s), V=(...x)=>new T.Vector3(...x);
const state={clip:'Unfurl',f:82,speed:.5,run:false,cam:'home',lid:'full',bones:'none',dark:false,joint:'Wing.L',offset:[0,0,0]};
const cams={
 home:[.44,.43,1,0,.089,-.018,.907],front:[0,.055,1,0,.082,0,.874],
 top:[0,1,.0001,0,0,-.034,.871],side:[1,.11,.08,0,.095,-.032,.928],
 rear:[-.19,.43,-1,0,.072,-.04,.904],belly:[0,-1,.0001,0,-.02,-.023,.86],
 nest:[.31,1,.28,.086,.092,-.088,.574],head:[.4,-.07,1,0,-.05,.207,.456]
};
const titles={Unfurl:'Оба крыла',Left:'Левое крыло',Right:'Правое крыло',Guard:'Охрана'};
const fan=[[0,'Покой'],[37,'Подъём'],[57,'Вынос'],[82,'Взмах'],[108,'Размах'],[152,'Складки'],[181,'В пазу'],[216,'Покой']];
const guard=[[0,'Покой'],[43,'Поворот'],[61,'Жвалы'],[83,'Жало'],[109,'Крючки'],[156,'Покой']];
const colors={Axis:0x63e1fc,Bite:0xff9a5c,Legs:0xd9f78c,Case:0xb39afa,Wing:0xffca4e,Veins:0x5dfcdc,Folds:0xff9ad5};
const marks=()=>state.clip==='Guard'?guard:fan;
const end=()=>marks().at(-1)[0];
async function start(){
 const canvas=$('model'),field=$('field');
 const r=new T.WebGLRenderer({canvas,alpha:true,antialias:true,preserveDrawingBuffer:true});
 r.setPixelRatio(Math.min(2,devicePixelRatio));
 const asset=await new GLTFLoader().parseAsync(Uint8Array.from(atob(RAW.data),c=>c.charCodeAt(0)).buffer,'');
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.001,8);
 const orbit=new OrbitControls(camera,canvas);orbit.minZoom=.42;orbit.maxZoom=13;orbit.rotateSpeed=.86;
 const direct=(pos,col,intensity)=>{const l=new T.DirectionalLight(col,intensity);l.position.set(...pos);scene.add(l)};
 direct([-1.2,2,1.8],0xffebce,2.1);direct([1.2,1.6,-2.8],0xc2e1ff,2.3);direct([2,-1,1],0xffe6d0,.84);
 scene.add(asset.scene,new T.HemisphereLight(0xfffaf3,0xe2c8a9,1.6));
 const ghost=new T.MeshStandardMaterial({color:0x90b0a7,roughness:.43,transparent:true,opacity:.23,depthWrite:false,side:T.FrontSide});
 const parts={},joints={};
 asset.scene.traverse(m=>{
   if(m.isSkinnedMesh){m.frustumCulled=false;parts[m.userData.label]=m;m.initial=m.material}
   if(m.isBone)joints[m.userData.label]=m;
 });
 if(Object.keys(parts).length!==14||Object.keys(joints).length!==130)throw Error('Состав модели отличается');
 for(const name of Object.keys(joints))$('joint').add(new Option(name,name));
 const skeleton=parts.Body.skeleton;
 const mixer=new T.AnimationMixer(asset.scene),acts={};
 for(const a of asset.animations){
   const ac=mixer.clipAction(a);ac.setLoop(T.LoopOnce,1);ac.clampWhenFinished=true;acts[a.name]=ac;
 }
 let action,dirty=true,last=null,edited=null,base=new T.Quaternion();
 const total=skeleton.bones.length;
 const marker=new T.Group();scene.add(marker);
 const localTips=skeleton.bones.map((b,i)=>V(...b.userData.tip).applyMatrix4(skeleton.boneInverses[i]));
 function overlay(type,mat,order){
   const q=new T.BufferGeometry();
   for(const name of ['position','color'])q.setAttribute(name,new T.BufferAttribute(new Float32Array(total*2*3),3));
   const obj=new type(q,mat);obj.frustumCulled=false;obj.renderOrder=order;marker.add(obj);return q;
 }
 const opts={transparent:true,depthTest:false,depthWrite:false};
 const lines=overlay(T.LineSegments,new T.LineBasicMaterial({...opts,vertexColors:true}),21);
 const dots=overlay(T.Points,new T.PointsMaterial({...opts,vertexColors:true,size:5.5,sizeAttenuation:false}),22);
 const low=overlay(T.Points,new T.PointsMaterial({...opts,color:0x112125,size:8,sizeAttenuation:false}),20);
 const ring=overlay(T.Points,new T.PointsMaterial({...opts,color:0xff7521,size:11,sizeAttenuation:false}),23);
 function skeletonView(){
   marker.visible=state.bones!=='none'||$('manual').open;
   if(!marker.visible)return;
   let n=0;ring.setDrawRange(0,0);
   for(const [i,b] of skeleton.bones.entries()){
     const key=b.userData.label,kind=b.userData.family;
     const focused=$('manual').open&&key===state.joint;
     const wing=['Veins','Folds','Case','Wing'].includes(kind);
     if(!focused&&!(state.bones==='all'||state.bones==='wing'&&wing||state.bones==='body'&&!wing||
        state.bones==='vein'&&['Veins','Wing'].includes(kind)))continue;
     const col=new T.Color(focused?0xff6812:colors[kind]);
     const a=b.getWorldPosition(V()),t=localTips[i].clone().applyMatrix4(b.matrixWorld);
     a.toArray(lines.attributes.position.array,n*6);t.toArray(lines.attributes.position.array,n*6+3);
     col.toArray(lines.attributes.color.array,n*6);col.toArray(lines.attributes.color.array,n*6+3);
     for(const g of [dots,low])a.toArray(g.attributes.position.array,n*3);
     col.toArray(dots.attributes.color.array,n*3);
     if(focused){
       a.toArray(ring.attributes.position.array,0);t.toArray(ring.attributes.position.array,3);ring.setDrawRange(0,2);
     }
     n++;
   }
   lines.setDrawRange(0,n*2);dots.setDrawRange(0,n);low.setDrawRange(0,n);
   for(const g of [lines,dots,low,ring])for(const a of Object.values(g.attributes))a.needsUpdate=true;
 }
 function sync(){
   for(const key of ['clip','cam','lid'])for(const b of document.querySelectorAll('[data-'+key+']'))
      b.setAttribute('aria-pressed',String(b.dataset[key]===state[key]));
   $('dark').setAttribute('aria-pressed',String(state.dark));field.classList.toggle('night',state.dark);
   $('slider').max=end();$('bones').value=state.bones;$('joint').value=state.joint;$('speed').value=String(state.speed).replace('0.','.');
   $('marks').innerHTML=marks().map(([f,w])=>'<button data-f="'+f+'">'+w+'</button>').join('');
   for(const [name,m] of Object.entries(parts))if(name.startsWith('Cover')){
     m.visible=state.lid!=='off'&&!(state.lid==='one'&&name.endsWith('.L'))&&!(state.lid==='ghost'&&name.startsWith('CoverInside'));
     m.material=state.lid==='ghost'?ghost:m.initial;m.renderOrder=2;
   }
   for(const [i,k] of [...'xyz'].entries()){$('a'+k).value=state.offset[i];$('v'+k).value=state.offset[i]+'°'}
 }
 function size(){
   const w=field.clientWidth,h=field.clientHeight,ratio=w/h;
   const extent=cams[state.cam][6],width=Math.max(extent,extent*.85*ratio);
   r.setSize(w,h,false);camera.left=-width/2;camera.right=width/2;camera.top=width/ratio/2;camera.bottom=-camera.top;
   camera.updateProjectionMatrix();dirty=true;
 }
 function cameraAt(key){
   const [x,y,z,tx,ty,tz]=cams[key];state.cam=key;camera.zoom=1;
   $('caption').hidden=key==='nest'||key==='head';
   orbit.target.set(tx,ty,tz);camera.position.copy(V(x,y,z).normalize().multiplyScalar(2.35)).add(orbit.target);
   orbit.update();size();
 }
 function draw(){
   if(edited){edited.quaternion.copy(base);edited=null}
   if(action!==acts[state.clip]){
     if(action)action.stop();
     action=acts[state.clip];action.reset().play();
   }
   action.paused=false;mixer.setTime(state.f/60);
   if(state.offset.some(a=>a)){
     edited=joints[state.joint];base.copy(edited.quaternion);
     const [x,y,z]=state.offset.map(a=>a*Math.PI/180);
     edited.quaternion.multiply(new T.Quaternion().setFromEuler(new T.Euler(x,y,z)));
   }
   asset.scene.updateMatrixWorld(true);skeleton.update();skeletonView();
   r.render(scene,camera);
   const p=marks();let ix=0;
   p.forEach(([f],i)=>{if(Math.abs(f-state.f)<Math.abs(p[ix][0]-state.f))ix=i});
   $('label').textContent=edited?'Ручная проба':titles[state.clip];
   $('action').textContent=edited?state.joint:p[ix][1];
   $('frame').textContent=(state.f/60).toFixed(2).replace('.',',')+' с   ·   '+Number(state.f.toFixed(2)).toLocaleString('ru')+' / '+end();
   $('slider').value=state.f;$('play').textContent=state.run?'Пауза':'Пуск';
   [...$('marks').children].forEach((el,i)=>el.classList.toggle('current',i===ix));
   dirty=false;
 }
 function set(opts){
   if(opts.clip&&opts.clip!==state.clip&&opts.f==null)opts.f=opts.clip==='Guard'?61:82;
   if(opts.run||opts.clip||opts.f!=null||opts.joint)state.offset=[0,0,0];
   Object.assign(state,opts);
   if(opts.cam)cameraAt(opts.cam);
   state.f=Math.max(0,Math.min(end(),state.f));sync();draw();
 }
 function seek(f){state.f=Math.max(0,Math.min(end(),f));state.run=false;if(state.offset.some(x=>x))set({f});else draw()}
 function play(){set({run:!state.run,f:state.f>=end()?0:state.f})}
 $('play').onclick=play;
 $('prev').onclick=()=>seek(Math.round(state.f)-1);$('next').onclick=()=>seek(Math.round(state.f)+1);
 $('slider').oninput=e=>seek(+e.target.value);
 $('marks').onclick=e=>{if(e.target.dataset.f!=null)seek(+e.target.dataset.f)};
 $('speed').onchange=e=>state.speed=+e.target.value;
 $('bones').onchange=e=>set({bones:e.target.value});
 $('dark').onclick=()=>set({dark:!state.dark});
 $('reset').onclick=()=>{$('manual').open=false;set({cam:'home',bones:'none',lid:'full',dark:false,offset:[0,0,0]})};
 for(const b of document.querySelectorAll('[data-cam],[data-lid],[data-clip]')){
   b.onclick=()=>{
     const {cam,lid,clip}=b.dataset;
     if(cam){
       if(cam==='nest')set({cam,clip:'Unfurl',lid:'one',f:181,run:false});
       else if(cam==='head')set({cam,clip:'Guard',f:61,run:false,lid:'full'});
       else set({cam});
     }else if(lid)set({lid});else set({clip,f:clip==='Guard'?61:82,run:false});
   }
 }
 $('manual').ontoggle=()=>{
   if($('manual').open){set({run:false});$('panel').scrollTop=$('panel').scrollHeight}
   else set({offset:[0,0,0]});
 };
 $('joint').onchange=e=>set({joint:e.target.value,run:false});
 for(const k of 'xyz')$('a'+k).oninput=()=>set({offset:[...'xyz'].map(s=>+$('a'+s).value),run:false});
 $('zero').onclick=()=>set({offset:[0,0,0]});
 window.addEventListener('keydown',e=>{
   if(e.target.matches('select,input')||e.ctrlKey||e.altKey||e.metaKey)return;
   if(e.code==='Space'){e.preventDefault();if(!e.repeat)play()}
   if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();seek(Math.round(state.f)+(e.key==='ArrowRight'?1:-1))}
 });
 canvas.ondblclick=()=>{cameraAt(state.cam);draw()};
 orbit.addEventListener('change',()=>dirty=true);
 new ResizeObserver(size).observe(field);
 function tick(now){
   if(state.run){
     state.f=(state.f+60*Math.min(.10,(now-(last??now))/1000)*state.speed)%end();
     dirty=true;
   }
   if(dirty)draw();last=now;requestAnimationFrame(tick);
 }
 $('error').hidden=true;set({cam:'home'});requestAnimationFrame(tick);
 window.studio={set,seek,state,renderer:r,asset,skeleton,joints,parts,camera};
}
start().catch(e=>{$('error').hidden=false;$('error').textContent='Ошибка просмотра. '+e.message;console.error(e)});
