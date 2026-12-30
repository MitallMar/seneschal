import * as T from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {design,sample,posterior,smooth} from './fan.cjs';
const $=id=>document.getElementById(id);
const V=(...a)=>new T.Vector3(...a), rad=Math.PI/180, duration=3.6;
const cams={
 home:[.44,.43,1,0,89,-18,907],
 front:[0,.055,1,0,82,0,874],
 top:[0,1,.0001,0,0,-34,871],
 side:[1,.11,.08,0,95,-32,928],
 back:[-.19,.43,-1,0,72,-40,904],
 detail:[.35,1,.32,109,75,-68,530],
};
const state={t:.394,len:0,cam:'front',lid:'full',run:false,speed:.5};
const phase=t=>t<.055?'Покой':t<.17?'Приподнимает надкрылья':t<.31?'Выносит крылья':t<.55?'Пробный взмах':t<.65?'Опускает крылья':t<.80?'Собирает перепонку':t<.873?'Укладывает крылья':t<.966?'Закрывает надкрылья':'Покой';
// Painted in material coordinates. The same branch follows the same patch through the gesture.
function resin(d){
 const c=document.createElement('canvas'),N=c.width=c.height=1024,g=c.getContext('2d');
 let seed=45112;const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
 const grad=g.createLinearGradient(0,0,N,0);
 for(const [a,b] of [[0,'#5a2210'],[.11,'#974415'],[.27,'#cb631d'],[.56,'#ee9132'],[.88,'#ffb84e'],[1,'#e68833']])grad.addColorStop(a,b);
 g.fillStyle=grad;g.fillRect(0,0,N,N);
 for(let i=0;i<12000;i++){
   const x=rnd()*N,y=rnd()*N;
   g.fillStyle=i%4?'rgba(255,230,146,.057)':'rgba(119,52,10,.064)';
   g.beginPath();g.ellipse(x,y,1+rnd()*18,1+rnd()*6,rnd()-.5,0,Math.PI*2);g.fill();
 }
 const line=(w,col,x,y,u,v,a,b)=>{
   g.lineWidth=w;g.strokeStyle=col;g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(u,v,a,b);g.stroke();
 };
 for(let i=0;i<3;i++){
   const base=(i+.5)*N/3;
   for(const s of [-1,1]){
     for(let j=0;j<12;j++){
       const x=95+j*65+rnd()*30,top=base+s*(100+128*rnd()),f=x+85+90*rnd();
       for(let k=0;k<4;k++){
         const t=k*.20+.10,at=x+2*t*(1-t)*108+(f-x)*t*t,ay=base+s*36*t*(1-t)+(top-base)*t*t;
         line(1.45,'#8d451a69',at,ay,at+30,ay+s*2,at+72,ay+s*(rnd()*70-30));
       }
       line(3.2,'#ffdc7f8a',x,base+3,x+108,base+s*18+3,f,top+3);
       line(2.2,'#7f3614a6',x,base,x+108,base+s*18,f,top);
     }
   }
   for(let j=0;j<80;j++){
     const x=j*N/80,w=3+15*(1-j/80)**2;
     g.lineCap='round';
     line(w+3,'#9b410d96',x,base,x+9,base,x+14,base);
     line(w*1.36,'#572209',x,base,x+9,base,x+14,base);
     line(w*.37,'#e18c36',x,base-w*.18,x+9,base-w*.18,x+14,base-w*.18);
   }
 }
 g.beginPath();g.moveTo(0,0);
 d.params.forEach(({reach},i)=>g.lineTo(reach/d.length*N,i/(d.cols-1)*N));
 g.lineTo(0,N);g.lineWidth=9;g.strokeStyle='#7d390d';g.stroke();
 const tex=new T.CanvasTexture(c);tex.flipY=false;tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4;
 return tex;
}
async function boot(){
 const r=new T.WebGLRenderer({canvas:$('model'),alpha:true,antialias:true,preserveDrawingBuffer:true});
 r.setPixelRatio(Math.min(2,devicePixelRatio));
 const asset=await new GLTFLoader().parseAsync(Uint8Array.from(atob(RAW.data),c=>c.charCodeAt(0)).buffer,'');
 const scene=new T.Scene(),animal=new T.Group(),cam=new T.OrthographicCamera(-1,1,1,-1,2,6500);
 scene.add(animal);
 const orbit=new OrbitControls(cam,r.domElement);orbit.minZoom=.42;orbit.maxZoom=8;
 const direct=(pos,col,intensity)=>{const l=new T.DirectionalLight(col,intensity);l.position.set(...pos);scene.add(l)};
 direct([-1.2,2,1.8],0xffebce,2.1);direct([1.2,1.6,-2.8],0xc2e1ff,2.3);direct([2,-1,1],0xffe6d0,.84);
 scene.add(new T.HemisphereLight(0xfffaf3,0xe2c8a9,1.6));
 const subjects=[],texture=resin(design());
 const ghost=new T.MeshStandardMaterial({color:0x9caea6,metalness:.1,roughness:.45,transparent:true,opacity:.23,depthWrite:false,side:T.FrontSide});
 const sheet=new T.MeshStandardMaterial({map:texture,side:T.DoubleSide,roughness:.61,transparent:true,opacity:.92,color:0xdfb774,emissiveMap:texture,emissive:0xfff0cc,emissiveIntensity:.19});
 const rootMat=new T.MeshStandardMaterial({color:0x6a351c,roughness:.65});
 const bodyMat=new T.MeshStandardMaterial({color:0x49332b,roughness:.83});
 const variants=[308,368].map(length=>{
   const body=new T.Group();animal.add(body);
   const d=design(length);
   return {body,d};
 });
 for(const {body,d} of variants)for(const side of [1,-1]){
   const half=new T.Group();body.add(half);half.scale.x=side;
   const lid=new T.Group();lid.position.set(20,124,111);half.add(lid);
   const fields=[];
   for(const key of ['Deck','DeckLining','Lid','LidLining']){
     const m=asset.scene.getObjectByName(key),g=m.geometry.clone();
     const q=g.attributes.position;const pts=new Float32Array(q.count*3);
     for(let i=0;i<q.count;i++)V().fromBufferAttribute(q,i).multiplyScalar(1000).toArray(pts,3*i);
     const tri=[];
     for(let i=0;i<g.index.count;i+=3){
       const a=g.index.getX(i),b=g.index.getX(i+1),c=g.index.getX(i+2);
       if(Math.max(pts[3*a],pts[3*b],pts[3*c])>.001)tri.push(a,b,c);
     }
     g.setIndex(tri);
     const cap=key.startsWith('Lid');
     const skin=m.material.clone();
     if(!key.endsWith('Lining')){skin.metalness=.42;skin.roughness=.91}
     const obj=new T.Mesh(g,skin);obj.frustumCulled=false;
     if(cap){lid.add(obj);obj.position.copy(lid.position).negate()}else half.add(obj);
     fields.push({key,obj,skin,pts,q,cap});
   }
   function pad(x,y,z,a,b,c,material,parent=half){
     const u=new T.Mesh(new T.SphereGeometry(1,20,12),material);
     u.position.set(x,y,z);u.scale.set(a,b,c);parent.add(u);return u;
   }
   pad(47,54,79,17,28,25,rootMat);
   const collar=pad(20,103,109,17,24,17,bodyMat);
   const muscle=pad(32,94,105,14,24,16,rootMat);
   const belly=pad(45,32,-56,30,6,137,bodyMat);
   const wing=new T.Mesh(new T.BufferGeometry(),sheet);wing.frustumCulled=false;
   wing.renderOrder=1;half.add(wing);
   subjects.push({side,half,lid,fields,wing,belly,collar,muscle,d});
 }
 function setup(){
   for(const {fields,wing,belly,d} of subjects){
     const length=d.length;
     for(const {q,pts} of fields){
       for(let i=0;i<q.count;i++)q.setXYZ(i,pts[3*i],pts[3*i+1],posterior(pts[3*i+2],length));
       q.needsUpdate=true;
     }
     belly.position.z=-56-(length-308)/2;belly.scale.z=137+(length-308)/2;
     wing.geometry.dispose();const geom=wing.geometry=new T.BufferGeometry();
     geom.setIndex(d.f);geom.setAttribute('position',new T.BufferAttribute(new Float32Array(d.uv.length/2*3),3));
     geom.setAttribute('uv',new T.Float32BufferAttribute(d.uv,2));
   }
 }
 function update(){
   for(const k of ['len','cam','lid'])for(const b of document.querySelectorAll('[data-'+k+']'))
     b.setAttribute('aria-pressed',String(b.dataset[k]===String(state[k])));
   $('pair').hidden=state.len!==0;
   $('label').textContent=state.len===308?'Крыло 30,8 см':state.len===368?'Крыло 36,8 см':'В одном масштабе';
   $('play').textContent=state.run?'Пауза':'Пуск';
   for(const {side,lid,fields} of subjects){
     lid.visible=state.lid!=='off'&&!(side>0&&state.lid==='one');
     for(const {obj,cap,key,skin} of fields)if(cap){
       obj.visible=!(state.lid==='ghost'&&key==='LidLining');
       obj.material=state.lid==='ghost'?ghost:skin;obj.renderOrder=2;
     }
   }
 }
 function pose(t){
   state.t=t;
   const data=[];
   for(const {side,lid,wing,collar,muscle,d} of subjects){
     if(state.len && d.length!==state.len)continue;
     const g=wing.geometry,p=g.attributes.position;
     const m=sample(d,t,side,p.array);data.push(m);p.needsUpdate=true;g.computeVertexNormals();
     const flare=smooth(3,23,m.lid);
     lid.position.set(20+4*flare,124+7*flare,111-10*flare);
     lid.rotation.set(rad*m.lid,-12*rad*flare,24*rad*flare,'XYZ');
     collar.position.set(20+3*flare,101+9*flare,108-3*flare);
     collar.scale.set(16+4*flare,20+6*flare,15+2*flare);
     muscle.position.set(32+4*flare,93+13*flare,106-4*flare);
     muscle.scale.set(12+4*flare,21+9*flare,14);
     muscle.rotation.z=-.20*flare;
   }
   const {press,lift,free}=data[0],cycle=Math.sin(t*Math.PI*4);
   animal.rotation.x=(3.1*press-6.2*lift-2.6*free+.5*cycle)*rad;
   animal.rotation.z=(2.2*Math.sin(Math.PI*2*t)*free-1.6*(data[0].lift-data[1].lift))*rad;
   animal.position.y=-13*press+17*lift+7*free+2*cycle;
   $('action').textContent=phase(t);$('slider').value=Math.round(t*1000);
   $('time').textContent=(t*duration).toFixed(2).replace('.',',')+' с';
   draw();
 }
 let stack=false;
 function draw(){
   const w=$('field').clientWidth,h=$('field').clientHeight;
   r.autoClear=false;r.setScissorTest(false);r.clear();
   r.setScissorTest(true);
   for(let i=0;i<2;i++){
     if(state.len && variants[i].d.length!==state.len)continue;
     variants[0].body.visible=i===0;variants[1].body.visible=i===1;
     const rect=state.len?[0,0,w,h]:stack?[0,(1-i)*h/2,w,h/2]:[i*w/2,0,w/2,h];
     r.setViewport(...rect);r.setScissor(...rect);r.render(scene,cam);
   }
   r.setScissorTest(false);r.setViewport(0,0,w,h);
 }
 function size(){
   const w=$('field').clientWidth,h=$('field').clientHeight;
   stack=state.len===0&&w/h<1;
   $('pair').classList.toggle('stack',stack);
   const view=cams[state.cam],extent=view[6],ratio=w/h*(state.len?1:stack?2:.5);
   const width=Math.max(extent,extent*(stack?.98:state.len?.85:.99)*ratio);
   r.setSize(w,h,false);cam.left=-width/2;cam.right=width/2;cam.top=width/ratio/2;cam.bottom=-cam.top;
   cam.updateProjectionMatrix();draw();
 }
 function camera(key){
   const [x,y,z,tx,ty,tz]=cams[key];state.cam=key;cam.zoom=1;
   orbit.target.set(tx,ty,tz);cam.position.copy(V(x,y,z).normalize().multiplyScalar(2350)).add(orbit.target);
   orbit.update();size();
 }
 function seek(opts){
   if([0,308,368].includes(opts.len)&&opts.len!==state.len){state.len=opts.len;size()}
   if(opts.cam)camera(opts.cam);
   if(opts.lid)state.lid=opts.lid;
   state.run=!!opts.run;update();pose(opts.t??state.t);
 }
 function play(){
   if(!state.run&&state.t>=1)pose(0);
   state.run=!state.run;update();
 }
 let last;
 function tick(now){
   if(state.run){
     let dt=Math.min(.09,(now-(last??now))/1000);
     pose((state.t+dt*state.speed/duration)%1);
   }
   last=now;requestAnimationFrame(tick);
 }
 for(const b of document.querySelectorAll('button[data-cam],button[data-len],button[data-lid],button[data-t]')){
   b.onclick=()=>{const {t,cam,lid,len}=b.dataset;seek({t:t===undefined?state.t:Number(t)/1000,cam,lid,len:Number(len),run:t===undefined&&state.run})};
 }
 $('play').onclick=play;
 $('slider').oninput=e=>seek({t:+e.target.value/1000});
 $('speed').onchange=e=>state.speed=+e.target.value;
 window.addEventListener('keydown',e=>{
   if(e.target.matches('button,select,input')||e.repeat)return;
   if(e.code==='Space'){e.preventDefault();play()}
   if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();seek({t:Math.max(0,Math.min(1,state.t+(e.key==='ArrowRight'?1:-1)/180))})}
 });
 orbit.addEventListener('change',draw);
 new ResizeObserver(size).observe($('field'));
 setup();seek({cam:state.cam});requestAnimationFrame(tick);
 window.study={seek,state,renderer:r,subjects,cam,animal};
}
boot().catch(err=>{$('error').hidden=false;$('error').textContent='Не удалось открыть этюд. Проверьте поддержку WebGL. '+err.message;console.error(err)});
