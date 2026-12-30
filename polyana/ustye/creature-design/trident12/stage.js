import * as T from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
import {armature} from './shell.js';
const $=s=>document.getElementById(s), V=(...x)=>new T.Vector3(...x);
const angles={hero:[.54,.51],front:[.015,.18],side:[1.48,.31],back:[.02,1.35]};
const names=['Исходный панцирь','А  ·  Воронёный хитин','Б  ·  Жуковый перелив','В  ·  Минеральная маскировка'];
if(RAW.mineral)names.splice(1,3,'В  ·  Прежний','В1  ·  Вкрапления','В2  ·  Сколы');
const state={skin:-1,pose:-1,cam:'hero',az:angles.hero[0],el:angles.hero[1],zoom:1,cave:false,rotate:false};
async function main(){
 const screen=$('model'),field=$('field');
 const r=new T.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true,powerPreference:'high-performance'});
 const model=await new GLTFLoader().parseAsync(Uint8Array.from(atob(RAW.data),c=>c.charCodeAt(0)).buffer,'');
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.01,8);
 scene.add(model.scene);
 const pmrem=new T.PMREMGenerator(r),room=new RoomEnvironment(r);
 scene.environment=pmrem.fromScene(room,.035).texture;room.dispose();pmrem.dispose();
 const sun=new T.DirectionalLight(0xffefd6,2.1);sun.position.set(-2.2,3.8,2.1);
 const edge=new T.DirectionalLight(0xb7e6ff,2.25);edge.position.set(1,2,-3);
 const fill=new T.DirectionalLight(0xffe6c6,.64);fill.position.set(3.2,-1.,2.8);
 const hemi=new T.HemisphereLight(0xfffbf3,0xe0c7a6,1.04);
 scene.add(sun,edge,fill,hemi);
 const parts={},joints={};
 model.scene.traverse(m=>{
   if(m.isSkinnedMesh){m.frustumCulled=false;parts[m.userData.label]=m;m.material.envMapIntensity=.27}
   if(m.isBone)joints[m.userData.label]=m;
 });
 const skeleton=parts.Body.skeleton;
 const mixer=new T.AnimationMixer(model.scene),action=mixer.clipAction(model.animations.find(a=>a.name==='Takeoff'));
 action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play();
 function pose(k){
   action.paused=false;mixer.setTime((k?84:0)/60);
   model.scene.updateMatrixWorld(true);skeleton.update();
   return joints.Thorax.getWorldPosition(V());
 }
 pose(0);
 const setting={value:1};
 const changed=armature(parts,setting);
 const samples=[0,1].map(k=>{
   const pivot=pose(k),points=[];
   for(const obj of Object.values(parts)){
     const pos=obj.geometry.attributes.position;
     for(let i=0;i<pos.count;i+=19){
       const p=obj.applyBoneTransform(i,V().fromBufferAttribute(pos,i)).applyMatrix4(obj.matrixWorld).sub(pivot);
       points.push(p);
     }
   }
   return points;
 });
 const origin=V(),y=V(0,1,0);
 function setup(){
   sun.intensity=state.cave?.95:1.9;sun.color.set(state.cave?0xf9b667:0xfff1de);
   edge.intensity=state.cave?2.45:1.72;fill.intensity=state.cave?.45:.74;hemi.intensity=state.cave?.49:.89;
   hemi.color.set(state.cave?0xb7d2ef:0xfffffa);
   for(const m of changed){
     m.trialMat.envMapIntensity=state.cave?.26:.37;
     if(m.resinMat)m.resinMat.envMapIntensity=m.trialMat.envMapIntensity;
   }
 }
 function frame(az,el){
   const z=V(Math.sin(az)*Math.cos(el),Math.sin(el),Math.cos(az)),x=V().crossVectors(y,z).normalize();
   const up=V().crossVectors(z,x).normalize();
   const bounds=samples.map(points=>{
     let l=10,r=-10,t=-10,b=10;
     for(const p of points){
       const a=p.dot(x),h=p.dot(up);l=Math.min(l,a);r=Math.max(r,a);t=Math.max(t,h);b=Math.min(b,h);
     }
     return {w:r-l,h:t-b,offset:V().addScaledVector(x,(l+r)/2).addScaledVector(up,(t+b)/2)};
   });
   return {z,bounds};
 }
 function render(skin,k,w,h,view,zoom=1,spin=false){
   const p=pose(k),b=view.bounds[k];
   p.add(b.offset);
   camera.position.copy(p).addScaledVector(view.z,2.8);camera.lookAt(p);
   const ratio=w/h;
   const bounds=state.pose<0?view.bounds:[b];
   const width=(spin?Math.max(.845,.805*ratio):Math.max(...bounds.flatMap(q=>[q.w,q.h*ratio]))*1.10)/zoom;
   camera.left=-width*.5;camera.right=width*.5;camera.top=width/ratio*.5;camera.bottom=-camera.top;
   camera.updateProjectionMatrix();camera.updateMatrixWorld(true);
   setting.value=RAW.mineral?skin+2:skin||1;
   for(const m of changed)m.material=skin&&(skin===3||RAW.mineral)&&m.resinMat?m.resinMat:(skin?m.trialMat:m.oldMat);
   if(r.domElement.width!==w||r.domElement.height!==h)r.setSize(w,h,false);
   r.render(scene,camera);
   return r.domElement;
 }
 function text(g,s,x,y,size,color,align='center',face='Georgia'){
   g.textAlign=align;g.font=size+'px '+face;g.fillStyle=color;g.fillText(s,x,y);
 }
 function compose(c,opts={}){
   const g=c.getContext('2d',{alpha:false}),W=c.width,H=c.height;
   const skins=opts.skins||(state.skin<0?[1,2,3]:[state.skin]);
   const poses=opts.poses||(state.pose<0?[0,1]:[state.pose]);
   const dark=state.cave;
   const ink=dark?'#f8ead2':'#152f34',paper=dark?'#1c292f':'#faf5e8',accent=dark?'#edb974':'#96451c',line=dark?'#506167':'#d6cbb6';
   const page=!!opts.page,portrait=!page&&H>W*1.22&&skins.length>1;
   const head=page?110:0,foot=page?55:0;
   const count=portrait?poses.length:skins.length,rows=portrait?skins.length:poses.length;
   const cellW=W/count,cellH=(H-head-foot)/rows;
   const titleSize=page?34:Math.max(14,Math.min(W/43,H/23,cellW/13.7));
   const label=page?70:titleSize*1.75;
   const view=frame(state.az,state.el);setup();
   g.fillStyle=paper;g.fillRect(0,0,W,H);
   if(page){
     text(g,opts.title||'Пикировщик   ·   панцирь',48,72,48,ink,'left');
     text(g,opts.subtitle||'У С Т Ь Е     /     M 4      ·      Т Р Е З У Б Е Ц',W-50,67,22,accent,'right','Segoe UI');
     g.fillStyle=line;g.fillRect(46,head-4,W-92,1);
   }
   for(let j=0;j<rows;j++){
     for(let i=0;i<count;i++){
       const s=skins[portrait?j:i],k=poses[portrait?i:j];
       const x=cellW*i,y=head+cellH*j,cy=y+cellH/2;
       g.save();g.beginPath();g.rect(x,y,cellW,cellH);g.clip();
       const grad=g.createRadialGradient(x+cellW*.5,cy,1,x+cellW*.5,cy,Math.min(cellH,cellW)*.62);
       grad.addColorStop(0,dark?'#3e4d53':'#fffdf7');grad.addColorStop(1,paper);
       g.fillStyle=grad;g.fillRect(x,y,cellW,cellH);
       const top=portrait||j===0?label:label*.52;
       const rw=Math.round(cellW),rh=Math.round(cellH-label);
       const tile=render(s,k,rw,rh,view,state.zoom,opts.spin);
       g.drawImage(tile,x,y+top,rw,rh);
       if(portrait){
         text(g,RAW.mineral?names[s]:['Исходный','А · Воронёный','Б · Перелив','В · Минеральный'][s],x+cellW/2,y+label*.78,titleSize,ink);
       }else if(j===0)text(g,names[s],x+cellW/2,y+label*.72,Math.min(titleSize,cellW/16.8),ink);
       if(i===0&&!portrait&&!opts.noLabel){
         const note=k?'КРЫЛЬЯ':'ПОКОЙ';
         const f=page?18:Math.max(11,titleSize*.52);
         text(g,note,x+f*1.35,y+top+f*1.56,f,accent,'left','Segoe UI');
       }
       if(i){g.fillStyle=line;g.fillRect(x,y+12,1,cellH-24)}
       g.restore();
     }
     if(j){g.fillStyle=line;g.fillRect(24,head+j*cellH,W-48,1)}
   }
   if(page)text(g,opts.footer||'Сверху  —  в покое.     Снизу  —  с раскрытыми крыльями.     Масштаб, камера и свет одинаковы.',W/2,H-19,22,dark?'#d7caba':'#665b48','center','Segoe UI');
 }
 function draw(){
   const w=field.clientWidth,h=field.clientHeight;
   const density=Math.min(1.75,devicePixelRatio,Math.sqrt((state.rotate?1536000:3600000)/(w*h)));
   const a=Math.round(w*density),b=Math.round(h*density);
   if(a!==screen.width||b!==screen.height){screen.width=a;screen.height=b}
   compose(screen,{spin:state.rotate});
 }
 function set(opts){
   Object.assign(state,opts);
   if(opts.cam&&angles[opts.cam])[state.az,state.el]=angles[opts.cam];
   for(const key of ['skin','pose','cam'])for(const b of document.querySelectorAll('[data-'+key+']'))
      b.setAttribute('aria-pressed',String(b.dataset[key]===String(state[key])));
   for(const key of ['rotate','cave'])$(key).setAttribute('aria-pressed',String(state[key]));
   $('rotate').textContent=state.rotate?'Остановить':'Поворот';
   draw();
 }
 for(const b of document.querySelectorAll('[data-cam],[data-pose],[data-skin]')){
   b.onclick=()=>{
     const {cam,pose,skin}=b.dataset;
     if(cam)set({cam,rotate:false,zoom:1});else if(pose!=null)set({pose:+pose});else set({skin:+skin,zoom:1});
   }
 }
 $('reset').onclick=()=>set({cam:'hero',pose:-1,skin:-1,zoom:1,rotate:false,cave:false});
 $('cave').onclick=()=>set({cave:!state.cave});$('rotate').onclick=()=>set({rotate:!state.rotate,cam:''});
 let grab=null,dirty=false;
 screen.onpointerdown=e=>{screen.setPointerCapture(e.pointerId);grab=[e.clientX,e.clientY,state.az,state.el];set({rotate:false,cam:''})};
 screen.onpointermove=e=>{if(!grab)return;state.az=grab[2]-(e.clientX-grab[0])*.009;state.el=Math.max(-1.35,Math.min(1.55,grab[3]+(e.clientY-grab[1])*.007));dirty=true};
 screen.onpointerup=screen.onpointercancel=()=>grab=null;
 screen.onwheel=e=>{e.preventDefault();state.zoom=Math.min(3.7,Math.max(.65,state.zoom*Math.exp(-e.deltaY*.001)));dirty=true};
 screen.ondblclick=()=>set({cam:'hero',rotate:false,zoom:1});
 let last=0;
 function tick(t){
   if(state.rotate&&t-last>=32){state.az+=.00049*Math.min(t-last,70);last=t;dirty=true}
   if(dirty){dirty=false;draw()}
   requestAnimationFrame(tick);
 }
 new ResizeObserver(()=>dirty=true).observe(field);
 $('error').hidden=true;set({});requestAnimationFrame(tick);
 window.studio={set,state,compose,parts,skeleton,joints,pose,screen,frame,render,changed,setting,r};
}
main().catch(e=>{$('error').hidden=false;$('error').textContent=e.message;console.error(e)});
