"use strict";
const $=id=>document.getElementById(id),T=THREE;
const stage=$('stage'), fmt=(x,n=2)=>Number(x).toLocaleString('ru-RU',{maximumFractionDigits:n});
const titles={runTrot:"Бег → рысь",start:"Старт",trotRun:"Рысь → бег",run:"Бег",K02_PivotL:"Поворот влево",K02_PivotR:"Поворот вправо"};
const beasts={hound:"Гончая",crab:"Перевозчик"};
const CAMERA={hound:{home:[-1.10,.32,1.66],close:[-2.17,.41,.92],top:[-1.55,1.53,2.38],field:[-.83,.69,16]},
              crab:{home:[.32,.90,2.22],close:[1.14,1.02,.87],top:[0,1.535,2.25],field:[.49,.72,16]}};
function array(text,type=Float32Array){
 const str=atob(text), bytes=new Uint8Array(str.length);
 for(let i=0;i<str.length;i++)bytes[i]=str.charCodeAt(i);
 return new type(bytes.buffer);
}
const renderer=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true,powerPreference:'high-performance'});
renderer.setClearColor(0,0);renderer.setPixelRatio(Math.min(1.6,window.devicePixelRatio));
renderer.outputColorSpace=T.SRGBColorSpace;renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.04;
renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
stage.prepend(renderer.domElement);
const atlas={};
let actor="hound",action="runTrot",side="L",method="momentum",style="marked",view="close";
let tick=61,spin=0,elevation=0,zoom=1,playing=false,red=true,position=0,last=0;
const panelNames=['До исправления','После исправления'];
const clip=()=>MOTION[actor].clips[action];
const panels=panelNames.map(()=>{
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.01,100);
 const anchor=new T.Group();scene.add(anchor);
 const hemi=new T.HemisphereLight(0xfff6e8,0x8294aa,1.6);scene.add(hemi);
 const key=new T.DirectionalLight(0xffe6c6,2.3);key.position.set(-2.2,4.7,2.5);
 key.castShadow=true;key.shadow.mapSize.set(1024,1024);key.shadow.bias=-.00015;key.shadow.normalBias=.0023;
 Object.assign(key.shadow.camera,{left:-2.2,right:2.2,top:2.2,bottom:-2.2,near:.1,far:14});
 key.shadow.camera.updateProjectionMatrix();scene.add(key);
 const rim=new T.DirectionalLight(0xffd9ba,1.65);rim.position.set(1,2,-3);scene.add(rim);
 const fill=new T.DirectionalLight(0xb9e8ff,1.5);fill.position.set(2,1.3,1);scene.add(fill);
 const plane=new T.Mesh(new T.PlaneGeometry(45,45),new T.ShadowMaterial({opacity:.45}));
 plane.rotation.x=-Math.PI/2;plane.position.y=-.003;plane.receiveShadow=true;scene.add(plane);
 const deck=new T.GridHelper(40,160,0x51727e,0x557683);
 deck.material.transparent=true;deck.material.opacity=.24;deck.position.y=-.005;scene.add(deck);
 const dots=new T.Points(new T.BufferGeometry(),new T.PointsMaterial({color:0xff3055,transparent:true,opacity:.93,sizeAttenuation:false,size:4,depthTest:false,depthWrite:false,toneMapped:false}));
 dots.frustumCulled=false;dots.renderOrder=10;anchor.add(dots);
 return {scene,camera,anchor,dots,deck,plane};
});
async function initGeometry(which){
 const d=MOTION[which],tex=async k=>await new T.TextureLoader().loadAsync(d.tex[k]);
 const [color,normal,orm]=await Promise.all(['color','normal','orm'].map(tex));
 for(const m of [color,normal,orm]){m.flipY=false;m.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy())}
 color.colorSpace=T.SRGBColorSpace;
 const material=new T.MeshStandardMaterial({map:color,normalMap:normal,normalScale:new T.Vector2(.78,.78),
   roughness:1,roughnessMap:orm,metalness:d.tex.metal,metalnessMap:orm,aoMap:orm,aoMapIntensity:.55});
 const diagnostic=new T.MeshStandardMaterial({vertexColors:true,metalness:.03,roughness:.67,side:T.DoubleSide});
 const geo=new T.BufferGeometry(),ids=array(d.index,Uint32Array),parts=array(d.color,Uint8Array);
 for(const [name,att,n,type]of [["position","x",3],["normal","normal",3],["uv","uv",2],["skinIndex","j",4,Uint16Array],["skinWeight","w",4]]){
   geo.setAttribute(name,new T.BufferAttribute(array(d[att],type),n));
 }
 geo.setAttribute("uv1",geo.attributes.uv);
 geo.setAttribute("color",new T.BufferAttribute(new Float32Array(parts.length*3),3));
 geo.setIndex(new T.BufferAttribute(ids,1));
 const selected={};
 for(const [letter,first] of [["L",1],["R",3]]){
    const keep=[];
    for(let i=0;i<ids.length;i+=3)if(parts[ids[i]]===first||parts[ids[i]]===first+1)keep.push(ids[i],ids[i+1],ids[i+2]);
    selected[letter]=new T.BufferAttribute(new Uint32Array(keep),1);
 }
 const meshes=panels.map(panel=>{
    const mesh=new T.SkinnedMesh(geo,material),bones=Array.from({length:d.n},()=>new T.Bone());
    mesh.bind(new T.Skeleton(bones,bones.map(()=>new T.Matrix4())),new T.Matrix4());
    mesh.bindMode='detached';mesh.frustumCulled=false;mesh.castShadow=true;mesh.receiveShadow=true;
    mesh.visible=false;panel.anchor.add(mesh);return mesh;
 });
 for(const c of Object.values(d.clips))for(const m of ['original','scipy','momentum'])c[m].data=array(c[m].frames);
 atlas[which]={geo,material,diagnostic,parts,selected,all:geo.index,meshes};
}
function activate(){
 const a=atlas[actor];if(!a)return;
 for(const [id,item] of Object.entries(atlas))for(const m of item.meshes)m.visible=id===actor;
 const first=side==='L'?1:3;
 const palette=[new T.Color(0x69767e),new T.Color(0x18ced2),new T.Color(0xff8a30)];
 const col=a.geo.attributes.color;
 for(let i=0;i<a.parts.length;i++){
    const p=a.parts[i],clr=palette[p===first?1:p===first+1?2:0];
    col.setXYZ(i,clr.r,clr.g,clr.b);
 }
 col.needsUpdate=true;
 a.geo.setIndex(style==='isolate'?a.selected[side]:a.all);
 for(const m of a.meshes)m.material=style==='skin'?a.material:a.diagnostic;
 for(const id of ['hound','crab','skin','marked','isolate','home','close','top','field','spots']){
   $(id).classList.toggle("on",[actor,style,view,red?'spots':''].includes(id));
 }
}
function resize(){
 renderer.setSize(stage.clientWidth,stage.clientHeight,false);
 draw();
}
function renderPanel(i,width,height){
 const pane=panels[i],a=atlas[actor],dog=actor==='hound',c=clip(),track=c[i?method:'original'];
 const turn=view==='close'?0:c.yaw[tick];
 const hand=side==='L'?1:-1;
 const target=view==='close'?(dog?[-.16*hand,.403,.025]:[.5*hand,.20,.174]):[0,dog ? .50 : .235,0];
 const [az,pitch,size]=CAMERA[actor][view];
 const cam=pane.camera,aspect=width/height;
 const half=(view==='field'?size/c.scale:Math.max(size,(view==='close'?(dog?1.18:.97):dog?2.54:2.25)/aspect))*.5*zoom;
 const angle=(view==='close'?az*hand:az)+spin,tilt=Math.max(-.18,Math.min(1.565,pitch+elevation));
 cam.left=-half*aspect;cam.right=half*aspect;cam.top=half;cam.bottom=-half;cam.updateProjectionMatrix();
 const center=new T.Vector3(...target),arm=Math.cos(tilt);
 cam.position.set(Math.sin(angle)*arm,Math.sin(tilt),Math.cos(angle)*arm).multiplyScalar(14).add(center);
 cam.lookAt(center);pane.anchor.rotation.y=turn;
 pane.deck.visible=view!=='close'&&style!=='isolate';
 pane.plane.visible=style!=='isolate';
 pane.deck.position.x=-(c.root[tick][0]%.25);pane.deck.position.z=-(c.root[tick][1]%.25);
 const mesh=a.meshes[i],bones=mesh.skeleton.bones;
 for(let j=0;j<bones.length;j++)bones[j].matrixWorld.fromArray(track.data,(tick*bones.length+j)*16);
 const dots=pane.dots;
 const hit=c[side][tick]||[];
 dots.visible=red&&!i&&!!hit.length;
 if(dots.visible){
    let pos=dots.geometry.getAttribute("position");
    if(!pos||pos.count<hit.length/3){
      dots.geometry.dispose();dots.geometry=new T.BufferGeometry();
      pos=new T.BufferAttribute(new Float32Array(Math.max(3072,hit.length)),3);
      dots.geometry.setAttribute('position',pos);
    }
    pos.array.set(hit);pos.needsUpdate=true;dots.geometry.setDrawRange(0,hit.length/3);
    dots.material.size=(view==='close'?4.3:2.6)*Math.min(1.35,1/zoom);
 }
 renderer.setViewport(i*width,0,width,height);renderer.setScissor(i*width,0,width,height);
 renderer.render(pane.scene,cam);
}
function seriesLabel(n){
 if(!n)return 'Без пересечения';
 const plural=n%100>=11&&n%100<=14?'пар':(n%10===1?'пара':n%10>=2&&n%10<=4?'пары':'пар');
 return n+' '+plural+' граней';
}
function timeline(){
 const c=clip(),can=$("events"),w=can.width=Math.max(100,can.clientWidth*2),h=can.height=64,ctx=can.getContext("2d");
 ctx.fillStyle="#334753";ctx.fillRect(0,19,w,26);
 for(let i=0;i<c.steps;i++){
    const x=i*w/(c.steps-1);
    if(i%(c.fps)===0){ctx.fillStyle="#86a4b4";ctx.fillRect(x,10,1,44)}
    if(c.original.pairs[side][i]){ctx.fillStyle="#ff756d";ctx.fillRect(x,16,Math.max(1.7,w/(c.steps-1)+.35),32)}
 }
}
function draw(){
 if(!atlas[actor])return;
 const w=Math.floor(stage.clientWidth/2),h=stage.clientHeight;
 const c=clip();
 renderer.setScissorTest(true);renderPanel(0,w,h);renderPanel(1,w,h);
 $("seek").value=tick;
 $("counter").textContent="Кадр "+fmt(tick/4)+" / "+fmt((c.steps-1)/4);
 for(const [id,n] of [["before",c.original.pairs[side][tick]],["after",c[method].pairs[side][tick]]]){
   $(id).textContent=seriesLabel(n);$(id).classList.toggle("warn",n>0);
 }
 $("hold").textContent="На опоре  "+c.anchors[tick].length+" из "+c.legs.length;
 $("movieTime").textContent="Кадр "+fmt(tick/4)+"    ·    "+fmt(tick/c.fps/4,3)+" с";
}
function focus(){
 const c=clip();
 const hot=Object.keys(c[side]).map(Number);
 if(!hot.length){return 0}
 if(actor==='hound'&&action==='runTrot'&&side==='L')return 61;
 if(actor==='hound'&&action==='start'&&side==='R')return 116;
 if(actor==='crab'&&c[side][20])return 20;
 return hot.reduce((a,b)=>c[side][a].length>c[side][b].length?a:b);
}
function refresh(){
 const c=clip();
 $("clips").replaceChildren();
 for(const [name,value] of Object.entries(MOTION[actor].clips)){
    const btn=document.createElement("button");btn.textContent=titles[name];btn.className=name===action?"on":"";
    btn.onclick=()=>load(actor,name);$("clips").append(btn);
 }
 $("side").value=side;$("method").value=method;$("seek").max=c.steps-1;
 $("methodTitle").textContent=method==="momentum"?"Meta Momentum":"SciPy";
 $("total").textContent=c.original.episodes+" → "+c[method].episodes;
 $("slip").textContent=fmt(c.original.slip,3)+" → "+fmt(c[method].slip,3)+" мм";
 $("duration").textContent=fmt(c.seconds,3)+" с";
 $("hz").textContent=4*c.fps+" Гц";
 $("movieTitle").textContent=beasts[actor]+"   /   "+titles[action];
 $("source").textContent=actor==='hound'?
   "DI-0001 · v11. Слева и справа исходные ритм и путь. Все 33 клипа сохранены, изменены четыре.":
   "K02 · опыт с ранними поворотами r01 по 4 секунды. В основной версии Stride01 поворот занимает 5 секунд и уже проходит проверку.";
 $("event").disabled=!Object.keys(c[side]).length;
 const notes={runTrot:"Левая передняя лапа выходит наружу, задняя проходит ближе к телу. Обратите внимание на локоть и пальцы.",
    run:"Справа пересечение видно только между 16-м и 17-м кадрами. Слева оно длится заметно дольше.",
    start:"На старте сближаются лапы обеих сторон. После коррекции положение плеча согласовано с лопаткой.",
    trotRun:"Слева передняя лапа проходит близко к колену задней. Путь корпуса и время опор сохранены."};
 $("caption").textContent=(actor==="hound"?notes[action]:
    "Во время поворота расходятся сгибы первой и второй ноги. Концы ног повторяют исходную постановку, клешни сохраняют свой ход.")+
   (style==="skin"?"":(actor==="hound"?" Бирюзовая — передняя лапа, оранжевая — задняя.":" Бирюзовая — первая нога, оранжевая — вторая."));
 activate();timeline();draw();
}
function stop(){playing=false;$("play").textContent="▶ Пуск"}
function setView(which){
 view=which;spin=0;elevation=0;zoom=1;activate();draw()
}
function load(kind,id){
 stop();actor=kind;action=id||Object.keys(MOTION[actor].clips)[0];
 side="L";tick=focus();spin=0;elevation=0;zoom=1;refresh()
}
function jump(x){
 stop();tick=Math.max(0,Math.min(clip().steps-1,x));draw();
}
function animate(t){
 if(!playing)return;
 position=(position+4*clip().fps*(t-last)*.001*Number($("speed").value))%(clip().steps-1);
 last=t;tick=Math.round(position);draw();requestAnimationFrame(animate)
}
function playback(){
 if(playing){stop();return}
 playing=true;position=tick;last=performance.now();$("play").textContent="Ⅱ Пауза";
 requestAnimationFrame(animate);
}
$("hound").onclick=()=>load("hound");$("crab").onclick=()=>load("crab");
$("method").onchange=()=>{method=$("method").value;refresh()};
$("side").onchange=()=>{stop();side=$("side").value;if(Object.keys(clip()[side]).length)tick=focus();refresh()};
$("seek").oninput=()=>jump(Number($("seek").value));
$("prev").onclick=()=>jump(tick-1);$("next").onclick=()=>jump(tick+1);
$("play").onclick=playback;$("event").onclick=()=>{jump(focus());setView("close")};
for(const id of ["home","close","top","field"])$(id).onclick=()=>setView(id);
for(const id of ["marked","skin","isolate"])$(id).onclick=()=>{style=id;refresh()};
$("spots").onclick=()=>{red=!red;activate();draw()};
let drag=null;
stage.onpointerdown=e=>{drag=[e.clientX,e.clientY];stage.setPointerCapture(e.pointerId)};
stage.onpointermove=e=>{if(!drag)return;spin-=(e.clientX-drag[0])*.009;elevation+=(e.clientY-drag[1])*.007;
 drag=[e.clientX,e.clientY];draw()};
stage.onlostpointercapture=()=>drag=null;
stage.onwheel=e=>{e.preventDefault();zoom=Math.max(.22,Math.min(3.2,zoom*Math.exp(e.deltaY*.001)));draw()};
document.addEventListener("keydown",e=>{
 if(e.ctrlKey||e.altKey||e.metaKey)return;
 if(e.code==="Space"&&e.target.tagName==="SELECT")return;
 if(e.code==="ArrowRight"||e.code==="ArrowLeft")e.preventDefault();
 if(e.code==="Space"){e.preventDefault();playback()}
 if(e.code==="ArrowRight"||e.code==="ArrowLeft"){e.preventDefault();jump(tick+(e.code==="ArrowRight"?1:-1))}
});
window.addEventListener("resize",()=>{if(atlas[actor]){resize();timeline()}});
window.studio={
 shot(params){
    stop();
    document.body.classList.toggle("film",!!params.film);
    actor=params.actor;action=params.action;view=params.view;style=params.style;
    method=params.method||"momentum";red=params.spots??true;side=params.side||"L";
    tick=params.tick??focus();spin=params.spin||0;elevation=params.elevation||0;zoom=params.zoom||1;
    resize();refresh();
    if(params.note)$("caption").textContent=params.note;
    window.studio.speed=params.label||"";
    this.frame(tick);
 },
 frame(n){tick=n;draw();if(this.speed)$("movieTime").textContent=this.speed+"   ·   Кадр "+fmt(n/4)},
 state(){return {actor,action,style,method,view,side,tick,zoom,spin,playing,hit:clip().original.pairs[side][tick]}}
};
(async()=>{
 try{
   await Promise.all(["hound","crab"].map(initGeometry));
   resize();refresh();$("loading").hidden=true;window.ready=true;
 }catch(e){$("loading").textContent="Не удалось открыть данные модели. Проверьте папку viewer.";throw e}
})();
