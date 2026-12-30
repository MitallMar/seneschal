import * as T from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
const $=s=>document.getElementById(s), V=(...x)=>new T.Vector3(...x);
const poses={
 Stow:[[0,'Опора'],[.17,'Сбор'],[.308,'Средний'],[.433,'Длинный'],[.54,'Подгиб'],[.657,'Поворот'],[.81,'В пазу'],[1,'Закрыто']],
 Deploy:[[0,'Покой'],[.18,'Створка'],[.343,'Вынос'],[.46,'Сбоку'],[.567,'Длинный'],[.692,'Средний'],[.87,'Развод'],[1,'Размах']]
};
const state={clip:'Stow',f:0,speed:.25,run:false,repeat:true,lid:'solid',view:'home',mode:'color',rig:false,solo:false,dark:false};
const cams={
 home:[.52,.79,.93,.12,.038,-.113],top:[0,1.57079,.86,.143,0,0],
 front:[0,.018,.94,.143,.144,-.003],back:[Math.PI,.17,.95,.143,.118,.020],
 side:[1.571,.25,.965,-.029,.114,0],joint:[1.04,.35,.32,.053,.133,.071],
 inside:[.23,1.07,.61,.071,.09,-.078],tip:[.09,.45,.48,.25,.11,-.085]
};
const press=(b,val)=>b.setAttribute('aria-pressed',String(val));
const max=()=>state.clip==='Stow'?72:48;
const canvas=$('model'),box=canvas.parentElement;
async function start(){
 const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true,preserveDrawingBuffer:true});
 renderer.setPixelRatio(Math.min(2,window.devicePixelRatio));
 const asset=await new GLTFLoader().parseAsync(Uint8Array.from(atob(RAW.data),c=>c.charCodeAt(0)).buffer,'');
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.01,20);
 const orbit=new OrbitControls(camera,canvas);
 orbit.minZoom=.42;orbit.maxZoom=16;orbit.rotateSpeed=.86;
 const sun=new T.DirectionalLight(0xfff0d7,2.13);sun.position.set(-2,4,3);
 const rim=new T.DirectionalLight(0xd0e6ff,2.13);rim.position.set(1,2,-3);
 const fill=new T.DirectionalLight(0xfff2d5,.72);fill.position.set(2,-2,1.5);
 scene.add(asset.scene,sun,rim,fill,new T.HemisphereLight(0xfafaff,0xe7d2be,1.78));
 const parts={};
 asset.scene.traverse(m=>{
  if(!m.isSkinnedMesh)return;
  m.frustumCulled=false;parts[m.name]=m;m.colorMat=m.material;
  m.ghostMat=new T.MeshStandardMaterial({color:0x9ca6a8,roughness:.48,transparent:true,opacity:.2,depthWrite:false,side:T.FrontSide});
 });
 const clay=new T.MeshStandardMaterial({color:0xbdb3a3,roughness:.76,side:T.DoubleSide});
 const wire=new T.MeshBasicMaterial({color:0x245157,wireframe:true});
 const bones=parts.Deck.skeleton.bones;
 const mixer=new T.AnimationMixer(asset.scene),acts={};
 for(const a of asset.animations){
   const ac=mixer.clipAction(a);ac.setLoop(T.LoopOnce,1);ac.clampWhenFinished=true;acts[a.name]=ac;
 }
 let action,dirty=true,period=0,last=0,follow;
 const lines=new T.Group();scene.add(lines);
 const tracks=[];
 for(let [name,color] of [['Long',0x00867c],['Mid',0x9445cc],['Short',0xfbca37]]){
   const leaf=parts[name],n=leaf.geometry.attributes.position.count;
   const samples=[0,...(name==='Short'?[]:Array.from({length:11},(_,i)=>(44+i)*40)),n-1];
   const g=new T.BufferGeometry().setAttribute('position',new T.BufferAttribute(new Float32Array(samples.length*3),3));
   const line=new T.Line(g,new T.LineBasicMaterial({color,depthTest:false,transparent:true}));
   line.renderOrder=8;line.frustumCulled=false;lines.add(line);
   const dots=new T.Points(g,new T.PointsMaterial({color,depthTest:false,transparent:true,size:6,sizeAttenuation:false}));
   dots.frustumCulled=false;dots.renderOrder=9;lines.add(dots);
   tracks.push({leaf,samples,g});
 }
 function points(){
   for(let {leaf,samples,g} of tracks){
     const x=leaf.geometry.attributes.position;
     samples.forEach((v,i)=>{
       const pt=leaf.applyBoneTransform(v,V().fromBufferAttribute(x,v));
       if(i!==samples.length-1)pt.lerp(leaf.applyBoneTransform(v+20,V().fromBufferAttribute(x,v+20)),.5);
       pt.toArray(g.attributes.position.array,i*3);
     });
     g.attributes.position.needsUpdate=true;
   }
 }
 function update(){
   for(let [key,test] of [['dir',state.clip],['view',state.view],['lid',state.lid]])
     for(const b of document.querySelectorAll('[data-'+key+']'))press(b,b.dataset[key]===test);
   for(const k of ['solo','rig','repeat'])press($(k),state[k]);
   press($('bg'),state.dark);document.body.classList.toggle('dark',state.dark);
   $('slider').max=max();
   $('material').value=state.mode;
   $('speed').value=String(state.speed).replace('0.','.');
   $('steps').innerHTML=poses[state.clip].map(([t,name],i)=>'<button data-k="'+i+'">'+(i+1)+' · '+name+'</button>').join('');
   for(const [name,m] of Object.entries(parts)){
     const lid=name.startsWith('Lid');
     const show=(!lid||state.lid!=='hide')&&(!state.solo||!['Deck','DeckLining','Lid','LidLining','Seat1','Seat2','CapPin','CapKnuckle'].includes(name));
     m.visible=show&&!(name==='LidLining'&&state.lid==='ghost');
     m.material=lid&&state.lid==='ghost'?m.ghostMat:state.mode==='clay'?clay:state.mode==='wire'?wire:m.colorMat;
   }
   lines.visible=state.rig;dirty=true;
 }
 function size(){
   const w=box.clientWidth,h=box.clientHeight;
   if(!w||!h)return;
   renderer.setSize(w,h,false);
   const ratio=w/h;
   const d=cams[state.view][2]*Math.max(.83,1/ratio);
   camera.top=d/2;camera.bottom=-d/2;camera.right=d*ratio/2;camera.left=-camera.right;
   camera.updateProjectionMatrix();dirty=true;
 }
 function view(name){
   state.view=name;const [a,e,f,x,y,z]=cams[name];
   follow=null;
   orbit.target.set(x,y,z);
   camera.position.copy(orbit.target).addScaledVector(V(Math.sin(a)*Math.cos(e),Math.sin(e),Math.cos(a)*Math.cos(e)),3);
   camera.zoom=1;size();orbit.update();
 }
 function draw(){
   if(action!==acts[state.clip]){
     if(action)action.stop();
     action=acts[state.clip];action.reset().play();
   }
   action.paused=false;
   mixer.setTime(state.f/60);
   asset.scene.updateMatrixWorld(true);
   parts.Deck.skeleton.update();
   if(state.view==='tip'){
     const joint=bones.find(b=>b.name.startsWith('Long_B05')).getWorldPosition(V());
     joint.y+=.043;
     const shift=joint.clone().sub(follow||orbit.target);
     camera.position.add(shift);orbit.target.add(shift);follow=joint;
   }
   if(state.rig)points();
   renderer.render(scene,camera);
   const a=poses[state.clip],t=state.f/max();
   let index=0;
   for(let i=1;i<a.length;i++)if(Math.abs(a[i][0]-t)<Math.abs(a[index][0]-t))index=i;
   $('slider').value=state.f;
   $('phase').textContent=(state.clip==='Stow'?'Складывание':'Раскрытие')+'  /  '+a[index][1];
   $('frame').textContent=(state.f/60).toFixed(2).replace('.',',')+' с   ·   '+Math.round(state.f)+' / '+max()+' к.';
   $('run').textContent=state.run?'Ⅱ Пауза':'▶ Пуск';
   [...$('steps').children].forEach((el,i)=>el.classList.toggle('on',i===index));
   dirty=false;
 }
 function set(o){
   period=0;
   if(o.clip&&o.clip!==state.clip&&o.f==null)o.f=0;
   Object.assign(state,o);
   if(o.view)view(o.view);
   state.f=Math.max(0,Math.min(max(),state.f));update();draw()
 }
 function seek(f){period=0;state.run=false;state.f=Math.max(0,Math.min(max(),f));draw()}
 function phase(i){seek(poses[state.clip][i][0]*max())}
 $('slider').oninput=e=>seek(+e.target.value);
 $('steps').onclick=e=>{if(e.target.dataset.k!=null)phase(+e.target.dataset.k)};
 $('prev').onclick=()=>seek(Math.round(state.f)-1);
 $('next').onclick=()=>seek(Math.round(state.f)+1);
 $('direction').onclick=e=>{let clip=e.target.dataset.dir;if(clip)set({clip,f:0,run:false})};
 $('views').onclick=e=>{
   let v=e.target.dataset.view;
   if(v==='inside')set({view:v,lid:'ghost',clip:'Stow',f:72,solo:false,run:false});
   else if(v==='tip')set({view:v,clip:'Stow',f:31.18,run:false});
   else if(v)set({view:v});
 };
 $('shell').onclick=e=>{const lid=e.target.dataset.lid;if(lid)set({lid,solo:false})};
 $('material').onchange=e=>set({mode:e.target.value});
 $('speed').onchange=e=>set({speed:+e.target.value});
 for(const name of ['rig','repeat','solo'])$(name).onclick=()=>set({[name]:!state[name]});
 $('bg').onclick=()=>set({dark:!state.dark});
 $('reset').onclick=()=>set({view:'home',lid:'solid',mode:'color',solo:false,rig:false,dark:false});
 $('run').onclick=()=>{
   if(!state.run&&state.f===max())set({clip:state.clip==='Stow'?'Deploy':'Stow',f:0});
   set({run:!state.run});
 };
 document.onkeydown=e=>{
  if(e.ctrlKey||e.altKey||e.metaKey||e.target.tagName==='SELECT')return;
  let k={' ':'run',ArrowLeft:'prev',ArrowRight:'next'}[e.key];
  if(k){e.preventDefault();$(k).click()}
  if(/^[1-8]$/.test(e.key))phase(+e.key-1);
 };
 canvas.ondblclick=()=>{view(state.view);draw()};
 orbit.addEventListener('change',()=>dirty=true);
 new ResizeObserver(size).observe(box);
 $('loading').style.display='none';
 function tick(now){
   const dt=T.MathUtils.clamp((now-last)/1000,0,.1);last=now;
   if(state.run){
    if(period>0){
     period-=dt;if(period<=0)set({clip:state.clip==='Stow'?'Deploy':'Stow',f:0})
    }else{
     state.f=Math.min(max(),state.f+dt*60*state.speed);
     if(state.f===max()){if(state.repeat)period=.7;else state.run=false}
     dirty=true;
    }
   }
   if(dirty)draw();requestAnimationFrame(tick);
 }
 set({view:'home'});requestAnimationFrame(tick);
 window.studio={parts,renderer,bones,camera,orbit,set,draw,state,seek,phase};
}
start().catch(e=>{console.error(e);$('loading').textContent='Ошибка 3D · откройте в браузере с WebGL 2'});
