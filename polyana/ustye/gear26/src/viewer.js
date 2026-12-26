import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

const $=q=>document.querySelector(q), all=q=>[...document.querySelectorAll(q)];
const gear=[
 ['E02','0083','Меч «Кромка»','Правая рука','Короткая прямая гарда, кожаная обмотка и круглое стальное навершие с латунным штифтом.','M6 38 16 28M10 22 22 34M14 26 33 7 39 5 37 12 19 30M5 38l3-1 1 4-4 1Z'],
 ['E11','0084','Щит «Спуск»','Левая рука','Пять дощечек под светлой сыромятью. Скошенные углы укреплены железом, с тыла — обмотанная кожей рукоять.','M6 13 13 6H31L38 13Q38 32 22 40 6 32 6 13ZM29 20a7 7 0 1 1-14 0 7 7 0 1 1 14 0'],
 ['E37','0052','Лёгкая стёганая куртка','Торс','Крашеное льняное полотно, четыре поперечные застёжки и невысокий ворот со светлой окантовкой.','M16 5 7 10 2 32 8 34 13 21 11 39H33L31 21 36 34 42 32 37 10 28 5 22 10 16 5ZM22 10v29'],
 ['E21','0053','Походный ранец','За спиной','Два кармана и светлая скатка на паре ремней. Вместе с ранцем снимаются обе плечевые лямки.','M6 7H38V15H6ZM9 15V37H35V15M9 20Q22 28 35 20M22 18V29'],
 ['EQ34','0085','Сумка личного запаса','На поясе','Оливковый холст и откидной клапан. Две петли держат сумку на поясе, даже когда ранец остаётся на земле.','M5 13H39V32H5ZM5 20 10 24H34L39 20M14 13V32M30 13V32']
].map(([id,di,title,slot,text,glyph])=>({id,di,title,slot,text,glyph,src:'icons/'+id+'.png'}));
const wearing=new Set(gear.map(g=>g.id));
let chosen=gear[1],drag,quality='full',mode='fitting',yaw=-.14,zoom=1,pitch=.08,fieldQuality='low',span=16,back=true,pack=true;
let renderer,camera,scene,display,cache={},models={},raf=0;
const icon=g=>'<img draggable="false" alt="'+g.title+'" src="icons/128/'+g.id+'.png">';
const outline=g=>'<svg viewBox="0 0 44 44" aria-hidden="true"><path d="'+g.glyph+'"/></svg>';
const num=n=>n.toLocaleString('ru-RU');
function msg(s){$('#message').textContent=s}
function active(q,k,value){for(const b of all(q+' button')){const on=b.dataset[k]===value;b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on))}}
function itemElement(g,from){
 const b=document.createElement('button');const eq=from==='equipped';
 const here=wearing.has(g.id)===eq;
 b.dataset.id=g.id;b.draggable=here;b.title=here?g.title:'Перенести сюда · '+g.title;
 b.setAttribute('aria-label',b.title);b.className=eq?'row':'slot'+(here?'':' empty');
 b.innerHTML=eq?'<span class="slot '+(here?'':'empty')+'">'+(here?icon(g):outline(g))+'</span><span><em>'+g.slot+'</em><strong>'+(here?g.title:'Надеть')+'</strong></span><span class="plus">'+(here?'−':'+')+'</span>':(here?icon(g):outline(g));
 b.onclick=()=>{if(!here){change(g,eq);return}choose(g)};
 if(here)b.ondblclick=()=>change(g,!eq);
 b.ondragstart=e=>{drag=g;choose(g);e.dataTransfer.effectAllowed='move';e.dataTransfer.setData('text/plain',g.id)};
 b.ondragend=()=>{drag=null;all('.zone').forEach(x=>x.classList.remove('hover'))};
 return b
}
function choose(g){
 chosen=g;const on=wearing.has(g.id);
 $('#name').textContent=g.title;$('#kind').textContent=g.slot;$('#code').textContent=g.id+' · DI-'+g.di;
 $('#info').textContent=g.text;$('#icon').src='icons/512/'+g.id+'.png';$('#icon').alt=g.title;
 $('#state').textContent=on?'На искателе':'В поклаже';
 $('#equip').textContent=on?'Снять':'Надеть';
 all('[data-id]').forEach(x=>x.classList.toggle('active',x.dataset.id===g.id&&x.draggable))
}
function refresh(){
 $('#rows').replaceChildren(...gear.map(g=>itemElement(g,'equipped')));
 $('#slots').replaceChildren(...gear.map(g=>itemElement(g,'stash')));
 $('#amount').textContent=wearing.size+' / 5';$('#total').textContent=(5-wearing.size)+' / 5';
 $('#pack').textContent=wearing.has('E21')?'Снять ранец':'Вернуть ранец';
 choose(chosen);paint()
}
function change(g,wear){
 if(wear)wearing.add(g.id);else wearing.delete(g.id);
 chosen=g;refresh();
 msg(g.id==='E21'&&!wear&&wearing.has('EQ34')?'Ранец снят. Сумка личного запаса осталась на поясе.':(g.title+' · '+(wear?'на искателе':'в поклаже')))
}
for(const z of all('.zone')){
 z.ondragover=e=>{if(drag){e.preventDefault();z.classList.add('hover')}};
 z.ondragleave=e=>{if(!z.contains(e.relatedTarget))z.classList.remove('hover')};
 z.ondrop=e=>{e.preventDefault();z.classList.remove('hover');if(drag)change(drag,z.id==='equipped');drag=null}
}
function popup(src,title,wide=false){
 $('#preview').src=src;$('#preview').alt=title;
 $('.full').classList.toggle('wide',wide);$('#caption').textContent=title;$('#pop').showModal();
 requestAnimationFrame(()=>{let p=$('.full');p.scrollTo((p.scrollWidth-p.clientWidth)/2,(p.scrollHeight-p.clientHeight)/2)})
}
$('#close').onclick=()=>$('#pop').close();
$('#pop').onclick=e=>{if(e.target===$('#preview'))$('#pop').close()};
$('#enlarge').onclick=()=>popup(chosen.src,chosen.title+' · Рисунок');
$('#equip').onclick=()=>change(chosen,!wearing.has(chosen.id));
$('#reset').onclick=()=>{gear.forEach(g=>wearing.add(g.id));refresh();msg('Все пять вещей на искателе.')};
$('#pack').onclick=()=>{change(gear[3],!wearing.has('E21'));yaw=2.76;zoom=1;paint()};
function table(){
 const t=$('#table');
 const heading=(v,n='')=>{let b=document.createElement('div');b.innerHTML=v;b.className=n;t.append(b)};
 heading('');
 for(const g of gear)heading(g.title+'<small>'+g.id+' · DI-'+g.di+'</small>');
 const paths=['icons/','studio/','studio/'],labels=['Рисунок','Модель','В походе'];
 for(let i=0;i<3;i++){
  heading(labels[i]+'<small>'+['Инвентарь','Крупный план','Меньше деталей'][i]+'</small>','label');
  for(const g of gear){
   const b=document.createElement('button');let src=paths[i]+g.id+(i===2?'_lod':'')+'.png';
   b.innerHTML='<img src="'+src+'" alt="'+g.title+'">';b.title=labels[i]+' · '+g.title;
   b.onclick=()=>{choose(g);popup(src,b.title)};t.append(b)
  }
 }
}
function field(){
 const src='frames/'+(back?'back':'front')+span+(fieldQuality==='low'?'_lod':'')+(pack?'':'_drop')+'.png';
 $('#shot').src=src;
 $('#face').textContent=back?'Спереди':'Со спины';$('#drop').textContent=pack?'Снять ранец':'Вернуть ранец';
 $('#fieldCaption').textContent='Godot 4.8  ·  1920 × 1080  ·  '+(fieldQuality==='low'?'12 403':'87 644')+' треугольников в полном комплекте  ·  '+(pack?'с ранцем':'без ранца');
 active('#span','w',String(span));active('#mesh','r',fieldQuality)
}
$('#face').onclick=()=>{back=!back;field()};$('#drop').onclick=()=>{pack=!pack;field()};
$('#bigFrame').onclick=()=>popup($('#shot').src,span+' м · '+(back?'со спины':'спереди')+' · '+(pack?'с ранцем':'без ранца')+' · 1:1',true);
all('#span button').forEach(b=>b.onclick=()=>{span=Number(b.dataset.w);field()});
all('#mesh button').forEach(b=>b.onclick=()=>{fieldQuality=b.dataset.r;field()});
function page(tab){
 mode=tab;all('.page').forEach(x=>x.hidden=x.id!==mode);active('nav','tab',mode);
 if(mode==='field')field();
 if(mode==='fitting')paint()
}
all('nav button').forEach(b=>b.onclick=()=>page(b.dataset.tab));
$('#compareGo').onclick=()=>page('fitting');
function load(q){
 if(cache[q])return cache[q];
 return cache[q]=new Promise((resolve,reject)=>{
  const t=document.createElement('script');t.src='scene/'+q+'.js';
  t.onerror=()=>reject(Error(t.src));
  t.onload=async()=>{
    try{
     let bin=atob(window['glb_'+q]);window['glb_'+q]=null;
     const a=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)a[i]=bin.charCodeAt(i);bin=null;
     const mesh=await new GLTFLoader().parseAsync(a.buffer,'');let root=mesh.scene;
     for(const id of ['Base','Harness',...gear.map(g=>g.id)])if(!root.getObjectByName(id))throw Error('Missing '+id);
     root.traverse(ob=>{if(ob.isMesh){ob.castShadow=true;ob.receiveShadow=true}});
     root.visible=false;scene.add(root);models[q]=root;resolve(root)
    }catch(e){reject(e)}
  };document.body.append(t)
 })
}
function draw(){
 raf=0;if(!display||mode!=='fitting')return;
 const view=$('#canvas'),w=view.clientWidth,h=view.clientHeight;
 if(!w||!h)return;
 const aspect=w/h;
 const visibleHeight=Math.max(2.04,1.87/aspect)/zoom;
 const y=.889+.30*(zoom-1);
 const x=wearing.has('E02')?-.102*Math.cos(yaw):0;
 camera.left=-visibleHeight*aspect/2;camera.right=-camera.left;camera.top=visibleHeight/2;camera.bottom=-camera.top;
 camera.position.set(x,y+5*Math.sin(pitch),5*Math.cos(pitch));
 camera.lookAt(x,y,0);camera.updateProjectionMatrix();renderer.setSize(w,h,false);
 display.rotation.y=yaw;
 let tris=0;display.traverseVisible(o=>{if(o.isMesh)tris+=(o.geometry.index?.count||o.geometry.attributes.position.count)/3});
 $('#triangles').textContent=num(tris)+' треугольников';
 $('.floor').style.opacity=zoom>1.16?'0':'1';$('#turn').textContent=Math.cos(yaw)<0?'Спереди':'Со спины';
 $('#zoom').textContent=zoom>1.04?'−':'＋';
 renderer.render(scene,camera)
}
function paint(){
 if(!display)return;
 for(const {id} of gear)display.getObjectByName(id).visible=wearing.has(id);
 display.getObjectByName('Harness').visible=wearing.has('E21');
 if(!raf)raf=requestAnimationFrame(draw)
}
async function setQuality(q){
 quality=q;active('#quality','q',q);
 try{
  const dest=await load(q);if(quality!==q)return;
  if(display)display.visible=false;
  display=dest;dest.visible=true;$('#loading').hidden=true;paint()
 }catch(e){failed(e)}
}
function failed(error){
 console.error(error);$('#loading').textContent='Не удалось открыть 3D. Доступны рисунки и кадры яруса.';$('#loading').hidden=false
}
function init(){
 scene=new T.Scene();camera=new T.OrthographicCamera(-1,1,1,-1,.1,15);
 renderer=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});renderer.setPixelRatio(Math.min(2,window.devicePixelRatio));
 renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=.92;
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
 let pm=new T.PMREMGenerator(renderer);const room=new RoomEnvironment();scene.environment=pm.fromScene(room,.05).texture;scene.environmentIntensity=.34;pm.dispose();room.dispose();
 scene.add(new T.HemisphereLight(0xffedce,0x829c9e,.48));
 for(const [x,y,z,colour,intensity,shadows] of [[-3,5,4,0xffe6ca,2.1,true],[3,2,2,0xdbebff,1.0,false],[2,4,-4,0xffd69a,2.9,false]]){
  const sun=new T.DirectionalLight(colour,intensity);sun.position.set(x,y,z);sun.castShadow=shadows;
  if(shadows){sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-2,right:2,top:2,bottom:-2,near:.1,far:16});sun.shadow.normalBias=.0018;sun.shadow.bias=-.00015}
  scene.add(sun)
 }
 const view=$('#canvas');view.append(renderer.domElement);
 new ResizeObserver(paint).observe(view);
 let last=null;
 view.onpointerdown=e=>{last=[e.clientX,e.clientY];view.setPointerCapture(e.pointerId)};
 view.onpointermove=e=>{if(last){yaw+=(e.clientX-last[0])*.012;pitch=T.MathUtils.clamp(pitch+(e.clientY-last[1])*.006,-.34,.86);last=[e.clientX,e.clientY];paint()}};
 view.onlostpointercapture=()=>last=null;
 view.addEventListener('wheel',e=>{e.preventDefault();zoom=T.MathUtils.clamp(zoom*Math.exp(-e.deltaY*.001),1,2.5);paint()},{passive:false});
 $('#prev').onclick=()=>{yaw-=Math.PI/5;paint()};$('#next').onclick=()=>{yaw+=Math.PI/5;paint()};
 $('#turn').onclick=()=>{yaw=Math.cos(yaw)<0?-.14:2.79;pitch=.08;paint()};
 $('#zoom').onclick=()=>{zoom=zoom>1.04?1:1.75;paint()};
 all('#quality button').forEach(b=>b.onclick=()=>setQuality(b.dataset.q));setQuality('full')
}
table();refresh();try{init()}catch(e){failed(e)}
