'use strict';
const $=id=>document.getElementById(id);
const pi=Math.PI,rad=pi/180,clamp=(x,a,b)=>Math.max(a,Math.min(x,b));
const add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),mul=(a,n)=>a.map(v=>v*n);
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],len=a=>Math.hypot(...a),unit=a=>mul(a,1/(len(a)||1));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const mix=(a,b,t)=>add(a,mul(sub(b,a),t)),mv=(m,p)=>[dot(m,p),dot(m.slice(3),p),dot(m.slice(6),p)];
const angle=(a,b)=>Math.acos(clamp(dot(unit(a),unit(b)),-1,1))/rad;
const fmt=(x,n=1)=>x.toFixed(n).replace('.',',');
const gold='#ffbe78',teal='#7aead4',chalk='#edf3f9',subtle='#a8b8c8';
const state={clip:'leapLeft180',side:'R',time:89,mode:'wrist',strength:'mid',yaw:0,pitch:0,zoom:1,
  bones:true,solid:true,full:false,shot:false,play:false,orbit:false};
const titles={finish:'Пясть и веса',control:'Исходная поза',wrist:'Только пясть',toe:'Только пальцы',both:'Пясть и пальцы',weights:'Только веса'};
const clipTitles={leapLeft180:'Прыжок 180° влево',leapRight180:'Прыжок 180° вправо',leapLeft90:'Прыжок 90° влево',
 leapRight90:'Прыжок 90° вправо',leapLeft360:'Прыжок 360° влево',leapRight360:'Прыжок 360° вправо',
 run:'Бег',start:'Разгон',trotRun:'Рысь → бег',trot:'Рысь',runTrot:'Бег → рысь',stop:'Торможение',trotWalk:'Рысь → шаг',trotOut:'Выход из рыси'};
const scene=$('scene'),ctx=scene.getContext('2d',{alpha:false}),canvas=document.createElement('canvas');
const gl=canvas.getContext('webgl2',{alpha:true,antialias:true,premultipliedAlpha:true,preserveDrawingBuffer:true});
if(!gl){$('error').hidden=false;$('error').textContent='Для вращения нужен WebGL 2. Сравнение также записано в файле «Лапа.mp4».';throw Error('WebGL 2');}
function shader(type,source){
  let s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);
  if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
  return s;
}
let program=gl.createProgram();
gl.attachShader(program,shader(gl.VERTEX_SHADER,`#version 300 es
precision highp float;
layout(location=0) in vec3 position;
layout(location=1) in vec3 normal;
layout(location=2) in vec3 pigment;
uniform vec3 origin,rt,up,eye;
uniform vec2 scale;
out vec3 N,C,P;
void main(){
 vec3 d=position-origin;
 gl_Position=vec4((vec2(dot(d,rt),dot(d,up))*scale),-dot(d,eye)*0.46,1.);
 N=vec3(dot(normal,rt),dot(normal,up),dot(normal,eye));
 P=position; C=pigment;
}`));
gl.attachShader(program,shader(gl.FRAGMENT_SHADER,`#version 300 es
precision highp float;
in vec3 N,C,P;
out vec4 outColor;
void main(){
 vec3 n=normalize(N); if(n.z<0.) n=-n;
 vec3 key=normalize(vec3(-.48,.78,.62)), fill=normalize(vec3(.82,.22,-.3));
 float main=max(dot(n,key),0.), side=max(dot(n,fill),0.);
 float spec=pow(max(dot(n,normalize(key+vec3(0,0,1))),0.),30.);
 float fres=pow(max(1.-n.z,0.),3.);
 float ground=.7+.3*smoothstep(-.003,.045,P.z);
 vec3 light=vec3(.39,.425,.49)+vec3(.67,.66,.61)*main+vec3(.35,.38,.42)*side;
 vec3 color=ground*(light*C+spec*.115+vec3(.18,.22,.26)*fres);
 outColor=vec4(color,1.);
}`));
gl.linkProgram(program);
if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
gl.useProgram(program);
const U=Object.fromEntries(['origin','rt','up','eye','scale'].map(k=>[k,gl.getUniformLocation(program,k)]));
const vertexBuffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,vertexBuffer);
for(let i=0;i<3;i++){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,3,gl.FLOAT,false,36,i*12)}
gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());gl.enable(gl.DEPTH_TEST);
const vv=new Float32Array(9*24000),ii=new Uint16Array(140000);
let nv=0,ni=0;
function vertex(p,n,c){
 const j=9*nv++;vv.set(p,j);vv.set(n,j+3);vv.set(c,j+6);
}
function connect(start,n,m){
 for(let j=0;j<m-1;j++)for(let i=0;i<n;i++){
   const a=start+n*j+i,b=start+n*j+(i+1)%n;
   ii[ni++]=a;ii[ni++]=b;ii[ni++]=a+n;ii[ni++]=b;ii[ni++]=b+n;ii[ni++]=a+n;
 }
}
const circle=n=>Array.from({length:n},(_,i)=>[Math.cos(2*pi*i/n),Math.sin(2*pi*i/n)]);
const C32=circle(32),C20=circle(20);
const I=[1,0,0,0,1,0,0,0,1];
function ellipsoid(p,r,col,mat=I,n=12){
 let start=nv;
 for(let j=0;j<=n;j++){
  const a=pi*(j/n-.5),co=Math.cos(a),si=Math.sin(a);
  for(const [x,y] of C20){
   const q=[co*x,co*y,si];
   vertex(add(p,mv(mat,q.map((v,i)=>v*r[i]))),unit(mv(mat,q.map((v,i)=>v/r[i]))),col);
  }
 }
 connect(start,20,n+1);
}
function rod(a,b,r,s,col){
 const z=unit(sub(b,a)),x=unit(cross(z,Math.abs(z[0])<.9?[1,0,0]:[0,1,0])),y=cross(z,x);
 let start=nv;
 for(const [p,size] of [[a,r],[b,s]])for(const [i,j] of C20){
  const n=add(mul(x,i),mul(y,j));
  vertex(add(p,mul(n,size)),unit(add(n,mul(z,(r-s)/len(sub(b,a))))),col);
 }
 connect(start,20,2);
}
const clay=[.59,.66,.75],arm=[.435,.51,.60],pad=[.39,.45,.53],bone=[1,.88,.67];
function tube(p,r,rest,profile,accent){
 const start=nv;
 const sections=profile.map(([z,y,rx,ry,a,b])=>C32.map(([cx,cy])=>{
    const v=[rest[2][0]+cx*rx/1000,(y+cy*ry)/1000,z/1000];
    const on=i=>add(p[i],mv(r[i],sub(v,rest[i])));
    return add(add(mul(on(1),a),mul(on(2),1-a-b)),mul(on(3),b));
 }));
 for(let k=0;k<sections.length;k++)for(let j=0;j<32;j++){
   const row=sections[k],u=sub(row[(j+1)%32],row[(j+31)%32]);
   const v=sub(sections[Math.max(0,k-1)][j],sections[Math.min(k+1,sections.length-1)][j]);
   const c=mix(clay,accent,[0,0,0,0,0,0,0,.03,.35,.87,1,1,.43,.06,0,0,0][k]);
   vertex(row[j],unit(cross(u,v)),c);
 }
 connect(start,32,sections.length);
}
function pose(st,mode){
 const tick=Math.round(st.time),row=DATA.clips[st.clip].legs[st.side].data[tick];
 const p=Array.from({length:5},(_,i)=>row.slice(i*3,i*3+3));
 const r=Array.from({length:4},(_,i)=>row.slice(15+i*9,24+i*9));
 if(['both','wrist','finish'].includes(mode)){
  const variant=DATA.clips[st.clip].legs[st.side][st.strength];
  const correction=variant?variant[tick]:row.slice(51,84);
  p[1]=correction.slice(0,3);p[2]=correction.slice(3,6);
  for(let i=0;i<3;i++)r[i]=correction.slice(6+i*9,15+i*9);
 }
 if(['both','toe'].includes(mode)){p[4]=row.slice(84,87);r[3]=row.slice(87,96)}
 const v=p.slice(1).map((a,i)=>sub(a,p[i]));
 return {p,r,contact:!!row[row.length-1],wrist:angle(v[1],v[2]),toe:angle(v[2],v[3]),back:-100*v[2][1]};
}
function model(st,mode,obj,cam,w,h){
 const {p,r}=obj,accent=(mode==='control'||(mode==='wrist'&&st.mode==='finish'))?[1,.62,.255]:[.22,.84,.72];
 nv=ni=0;
 rod(p[0],p[1],.077,.056,arm);
 ellipsoid(p[0],[.082,.082,.082],arm);
 ellipsoid(p[1],[.061,.064,.063],clay);
 rod(p[1],mix(p[1],p[2],.2),.045,.039,clay);
 tube(p,r,DATA.rest[st.side],['weights','finish'].includes(mode)?DATA.wide:DATA.rings,accent);
 const foot=q=>add(p[3],mv(r[3],mul(q,.001)));
 DATA.balls.forEach((v,i)=>ellipsoid(foot(v.slice(0,3)),mul(v.slice(3),.001),i===0?clay:i===1?pad:[.525,.59,.68],r[3]));
 for(const v of DATA.claws)rod(foot(v.slice(0,3)),foot(v.slice(3)),.009,.00055,bone);
 if(nv*9>=vv.length||ni>=ii.length)throw Error('overflow');
 if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
 gl.viewport(0,0,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 gl.bufferData(gl.ARRAY_BUFFER,vv.subarray(0,nv*9),gl.DYNAMIC_DRAW);
 gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,ii.subarray(0,ni),gl.DYNAMIC_DRAW);
 for(const key of ['origin','rt','up','eye'])gl.uniform3fv(U[key],cam[key]);
 gl.uniform2f(U.scale,2*cam.ppm/w,2*cam.ppm/h);
 gl.drawElements(gl.TRIANGLES,ni,gl.UNSIGNED_SHORT,0);
}
function camera(st,p,w,h){
 const frame=DATA.clips[st.clip],yaw=st.shot?130*rad-frame.yaw[Math.min(Math.round(st.time),frame.n-1)]:st.yaw*rad;
 const pitch=(st.shot?31:st.pitch)*rad;
 const eye=[Math.cos(yaw)*Math.cos(pitch),Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch)];
 const rt=[-Math.sin(yaw),Math.cos(yaw),0],up=cross(eye,rt);
 let origin=add(p[3],[0,.008,.084]);
 let ppm=Math.min(h/.55,w/.49)*st.zoom;
 if(st.full){
   origin=mix(p[0],p[3],.53);
   const high=st.clip.endsWith('360')?1.12:st.clip.endsWith('180')?.94:st.clip.endsWith('90')?.87:.80;
   origin[2]=high*.5+.035;
   ppm=Math.min(h/(high+.37),w/1.09)*st.zoom;
 }
 const xy=v=>[w/2+ppm*dot(sub(v,origin),rt),h/2-ppm*dot(sub(v,origin),up)];
 return {origin,rt,up,eye,ppm,xy,full:st.full};
}
function line(c,a,b,width,col){
 c.beginPath();c.moveTo(...a);c.lineTo(...b);c.strokeStyle=col;c.lineWidth=width;c.stroke();
}
function point(c,x,y,r,col){
 c.beginPath();c.arc(x,y,r,0,2*pi);c.fillStyle=col;c.fill();
}
function label(c,txt,x,y,size,color=chalk,weight=500,align='left'){
 c.font=weight+' '+size+'px "Segoe UI",sans-serif';c.fillStyle=color;c.textAlign=align;c.textBaseline='middle';c.fillText(txt,x,y);
}
function background(c,w,h,cam,p){
 const g=c.createRadialGradient(w/2,h*.46,0,w/2,h*.48,Math.hypot(w,h)*.55);
 g.addColorStop(0,'#2b3d4d');g.addColorStop(1,'#141e2a');c.fillStyle=g;c.fillRect(0,0,w,h);
 if(cam.eye[2]<-.05)return;
 const opacity=cam.full?1:clamp((.24-p[3][2])/.14,0,1);
 if(!opacity)return;
 c.save();c.globalAlpha=opacity;
 const draw=(a,b)=>{
 const u=cam.xy(a),v=cam.xy(b);
 const f=c.createLinearGradient(...u,...v);
 f.addColorStop(0,'#a1c4d600');f.addColorStop(.4,'#a1c4d623');
 f.addColorStop(.6,'#a1c4d623');f.addColorStop(1,'#a1c4d600');
 line(c,u,v,1.3,f);
 };
 const x=p[3][0],y=p[3][1];
 for(let i=-32;i<=32;i++){
  if(Math.abs(cam.eye[2])<.025){draw([x-cam.rt[0]*2,y-cam.rt[1]*2,0],[x+cam.rt[0]*2,y+cam.rt[1]*2,0]);break}
  draw([x+i/10,y-4,0],[x+i/10,y+4,0]);draw([x-4,y+i/10,0],[x+4,y+i/10,0]);
 }
 const [a,b]=cam.xy([x,y+.02,0]);
 c.save();c.translate(a,b);c.scale(1,Math.max(.055,cam.eye[2]));
 const shadow=c.createRadialGradient(0,0,0,0,0,cam.ppm*.17);
 shadow.addColorStop(0,'rgba(4,9,15,'+clamp(.65-p[3][2],.06,.55)+')');
 shadow.addColorStop(1,'#04090f00');c.fillStyle=shadow;c.fillRect(-w,-h,2*w,2*h);c.restore();c.restore();
}
function axes(c,p,cam,col,z,solid){
 const a=p.map(cam.xy);
 c.lineCap='round';
 for(let i=0;i<4;i++){
   const t=i===2?col:i===3?'#fbf2da':'#daebfc';
   line(c,a[i],a[i+1],(solid?7:13)*z,'#0e1e2ad9');line(c,a[i],a[i+1],(solid?3:7)*z,t);
 }
 for(let i=0;i<5;i++){
   const [x,y]=a[i],r=(i===2||i===3?7:4)*z;
   point(c,x,y,r+2*z,'#0c1821');point(c,x,y,r,i===2||i===3?col:chalk);
   if(i===2||i===3)point(c,x,y,r*.44,'#19252c');
 }
}
function drawPair(c,w,h,st,scale,film=false){
 const half=Math.floor(w/2),narrow=half/scale<302;
 const z=scale*(narrow?.79:1);
 const control=st.mode==='finish'?'wrist':'control';
 const first=pose(st,control),second=pose(st,st.mode);
 const cam=camera(st,first.p,half,h);
 for(let i=0;i<2;i++){
   const mode=i?st.mode:control,o=i?second:first,col=i?teal:gold;
   c.save();c.translate(i*half,0);c.beginPath();c.rect(0,0,half,h);c.clip();
   background(c,half,h,cam,o.p);
   if(st.solid){
     model(st,mode,o,cam,half,h);c.drawImage(canvas,0,0);
   }
   if(st.bones)axes(c,o.p,cam,col,z,st.solid);
   const fade=c.createLinearGradient(0,0,0,h);
   fade.addColorStop(0,'#101922dd');fade.addColorStop(.17,'#121c2600');fade.addColorStop(.81,'#121c2600');fade.addColorStop(1,'#0e1821e8');
   c.fillStyle=fade;c.fillRect(0,0,half,h);
   let tx=narrow?10*z:21*z;
   const title=i?titles[mode]:control==='wrist'?'Только пясть':'Исходное движение';
   if(!narrow)point(c,tx+4*z,26*z,4*z,col);
   label(c,narrow&&!i&&control==='control'?'Исходная поза':title,tx+(narrow?0:17*z),26*z,narrow?16*z:19*z,col,600);
   if(half/scale>450){
     const x=half-tx;
     label(c,'Пясть',x,20*z,12*z,subtle,500,'right');
     const dir=Math.abs(o.back)<.05?'вертикально':fmt(Math.abs(o.back))+' см '+(o.back>=0?'назад':'вперёд');
     label(c,dir,x,40*z,16*z,chalk,600,'right');
   }
   const y=h-22*z;
   for(let j=0;j<2;j++){
    const x=j?half-tx:tx,align=j?'right':'left';
    label(c,j?'У пальцев':'Запястье',x,y-25*z,13*z,subtle,500,align);
    label(c,fmt(j?o.toe:o.wrist,0)+'°',x,y,23*z,chalk,600,align);
   }
   c.restore();
 }
 line(c,[half,0],[half,h],Math.max(1,scale),'#465565');
 return [first,second];
}
function sizeCanvas(c){
 const bounds=c.getBoundingClientRect(),z=clamp(window.devicePixelRatio,1,2);
 const w=2*Math.round(bounds.width*z/2),h=Math.round(bounds.height*z);
 if(c.width!==w||c.height!==h){c.width=w;c.height=h}
 return [w,h,z];
}
function drawTrack(c,w,h,st){
 const clip=DATA.clips[st.clip],row=clip.legs[st.side].data;
 c.clearRect(0,0,w,h);
 for(let i=0;i<row.length;i++){
  const x=i*w/row.length;
  c.fillStyle=row[i].at(-1)?'#487d7b':'#35475d';
  c.fillRect(Math.floor(x),h*.29,Math.ceil(w/row.length)+1,h*.42);
 }
 for(const i of [clip.events.takeoff,clip.events.apex,clip.events.touch]){
  if(i==null)continue;
  const x=i*w/(row.length-1);line(c,[x,h*.12],[x,h*.88],1.6,'#a6b8c8');
 }
}
const clip=()=>DATA.clips[state.clip],leg=()=>clip().legs[state.side];
function show(update=false){
 const [w,h,z]=sizeCanvas(scene);
 const [a,b]=drawPair(ctx,w,h,state,z);
 $('clock').textContent='Кадр '+fmt(Math.round(state.time)/4,2).replace(',00','')+' / '+(clip().n-1)/4;
 $('state').innerHTML=a.contact?'<b>Лапа на опоре</b>':'Лапа в воздухе';
 $('timeline').value=Math.round(state.time);
 if(!update)return;
 $('timeline').max=clip().n-1;
 $('strength').disabled=['toe','weights'].includes(state.mode);
 for(const id of ['clip','side','mode','strength'])$(id).value=state[id];
 for(const id of ['bones','solid','full','orbit','shot'])$(id).setAttribute('aria-pressed',String(state[id]));
 $('play').textContent=state.play?'Ⅱ Пауза':'▶ Пуск';
 for(const id of ['takeoff','apex','touch'])$(id).hidden=clip().events[id]==null;
 const track=$('track');const [tw,th]=sizeCanvas(track);
 drawTrack(track.getContext('2d'),tw,th,state);
 $('caption').textContent={
 wrist:'Пясть меньше уходит назад в воздухе. Локоть следует за запястьем. Положение и поворот пальцев сохранены.',
 toe:'Пальцы опускаются ниже. Запястье, пясть и локоть движутся как в исходной позе.',
 both:'К изменению пясти добавлен поворот пальцев вниз. Точка у их основания остаётся на месте.',
 finish:'С обеих сторон пясть уже поправлена. Справа сглажено распределение весов. Сравните внутреннюю складку запястья.',
 weights:'Поза костей сохранена. На оболочке плавнее распределено влияние соседних костей. Углы совпадают.'
 }[state.mode];
}
function pause(){state.play=false;state.orbit=false}
function seek(value){pause();state.time=clamp(value,0,clip().n-1);show(true)}
for(const [id,title] of Object.entries(clipTitles))$('clip').add(new Option(title,id));
$('clip').onchange=e=>{state.clip=e.target.value;state.shot=false;seek(leg().peak)};
$('side').onchange=e=>{state.side=e.target.value;show(true)};
$('strength').onchange=e=>{state.strength=e.target.value;show(true)};
$('mode').onchange=e=>{state.mode=e.target.value;show(true)};
$('timeline').oninput=e=>seek(+e.target.value);
$('play').onclick=()=>{state.play=!state.play;if(state.play&&state.time>=clip().n-1)state.time=0;show(true)};
$('next').onclick=()=>seek(Math.round(state.time)+4);$('back').onclick=()=>seek(Math.round(state.time)-4);
$('peak').onclick=()=>seek(leg().peak);
for(const id of ['takeoff','apex','touch'])$(id).onclick=()=>seek(clip().events[id]);
$('reset').onclick=()=>{Object.assign(state,{clip:'leapLeft180',side:'R',time:89,mode:'wrist',strength:'mid',yaw:0,pitch:0,zoom:1,
  bones:true,solid:true,full:false,shot:false,play:false,orbit:false});$('speed').value='.25';show(true)};
$('shot').onclick=()=>{pause();Object.assign(state,{shot:true,clip:'leapLeft180',side:'R',time:89,full:false,zoom:1});show(true)};
function releaseShot(){
 if(state.shot){state.yaw=130-clip().yaw[Math.round(state.time)]/rad;state.pitch=31;state.shot=false}
}
for(const id of ['profile','front'])$(id).onclick=()=>{
 Object.assign(state,{shot:false,yaw:id==='profile'?(state.side==='R'?0:180):90,pitch:0,orbit:false,zoom:1});show(true)
};
for(const id of ['full','bones','solid','orbit'])$(id).onclick=()=>{
 state[id]=!state[id];
 if(id==='orbit')releaseShot();
 if(id==='full')state.zoom=1;
 if(!state.bones&&!state.solid)state[id==='bones'?'solid':'bones']=true;
 show(true);
};
let drag;
scene.onpointerdown=e=>{
 releaseShot();state.orbit=false;
 drag=[e.clientX,e.clientY,state.yaw,state.pitch];scene.setPointerCapture(e.pointerId);show(true);
};
scene.onpointermove=e=>{
 if(!drag)return;
 state.yaw=drag[2]-(e.clientX-drag[0])*.48;
 state.pitch=clamp(drag[3]+(e.clientY-drag[1])*.4,-85,85);show();
};
scene.onlostpointercapture=()=>drag=null;
scene.addEventListener('wheel',e=>{e.preventDefault();state.zoom=clamp(state.zoom*Math.exp(-e.deltaY*.001),.5,2.4);show()},{passive:false});
window.onkeydown=e=>{
 if(e.target.tagName==='SELECT')return;
 if(e.code==='Space'){e.preventDefault();$('play').click()}
 if(e.code==='ArrowRight'||e.code==='ArrowLeft'){e.preventDefault();seek(Math.round(state.time)+(e.shiftKey?1:4)*(e.code==='ArrowLeft'?-1:1))}
};
let last=0;
function tick(now){
 const dt=Math.min(.09,(now-last)/1000);last=now;
 if(state.play)state.time=(state.time+dt*240*Number($('speed').value))%(clip().n-1);
 if(state.orbit)state.yaw=(state.yaw+dt*32)%360;
 if(state.play||state.orbit)show();
 requestAnimationFrame(tick);
}
window.onresize=()=>show(true);
show(true);requestAnimationFrame(tick);
