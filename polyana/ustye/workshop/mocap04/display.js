"use strict";
const $=id=>document.getElementById(id), all=sel=>[...document.querySelectorAll(sel)];
const bytes=b=>Uint8Array.from(atob(b),c=>c.charCodeAt(0)), f32=b=>new Float32Array(bytes(b).buffer);
const num=(v,d=2)=>Number(v).toFixed(d).replace('.',','), mm=v=>num(v)+' мм';
const clamp=(v,l,h)=>Math.max(l,Math.min(v,h));
const tissue={F01:'DI-0028 · F01_v02_ink',F03:'DI-0005 · F03_v01_ink',K01:'DI-0004 · v01'};
const titles={Sidestep:'Боковой шаг',Brake:'Остановка',Sweep:'Взмах лопатой',Snatch:'Захват ремня',Ambush:'Засада'};
const methods={final:'Итог',shared:'Шаг F01 и свой захват',capture:'Три вида · первая проба',assembly:'Только правка опор',shape:'Без сети',direct:'Без поиска по цвету',pair:'Два вида',budget:'Три вида · 365',transfer:'Походка от F01',shell:'От F01 · только ноги и корпус'};
const descriptions={
 final:'Три вида по 448 × 448, контуры, проверка поворотов ног по снимкам, стыки и опоры. В засаде заменены ошибочные положения поджатых ног.',
 shared:'У Перевозчика весь шаг и остановка от Осыпника F01. Последние 40% торможения подводят к собственной позе захвата. Движения ходьбы F03 использовались только для проверки.',
 capture:'448 × 448 на вид. Сеть, кинематика, поиск деталей по цвету и уточнение по контурам.',
 assembly:'После оценки опор по полу и скорости площадки. Близкие края соседних состояний сведены вместе.',
 shape:'Сеть отключена. Расчёт начинает с нейтральной позы и ищет известные детали по цвету и контуру.',
 direct:'После сети и расчёта длин сразу применены контуры. Отдельный поиск центров цветных областей пропущен.',
 pair:'Два первых ракурса по 448 × 448. Точки за панцирем чаще приходится достраивать.',
 budget:'Три панели по 365 × 365 при суммарной площади почти как у двух по 448 × 448.',
 transfer:'Движение восстановлено на F01. Повороты относительно нейтрали перенесены на собственные оси и размеры F03. Кадры Перевозчика служат контролем.',
 shell:'Ноги и панцирь двигаются как у F01. Клешни Перевозчика сохраняют нейтральную позу относительно корпуса.'};
const order=['Snatch','Sweep','Ambush','Sidestep','Brake'];
const scene=$('scene'), over=$('over'), ctx=over.getContext('2d');
const gl=scene.getContext('webgl2',{alpha:false,antialias:true,stencil:true,preserveDrawingBuffer:true});
if(!gl){$('issue').hidden=false;$('issue').textContent='Для поворота моделей нужен WebGL 2. Откройте краткий ролик внизу страницы.'}
let tab='compare',frame=0,paint=0,form='F03',clip='',method='final',play=0,yaw=-.48,tilt=.46,mag=1,dir=null;
let original,current,ground,values={},pack={};
function program(vertex,fragment){
  const prog=gl.createProgram();
  for(const [type,src] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]){
    const sh=gl.createShader(type);
    gl.shaderSource(sh,'#version 300 es\nprecision highp float;\nprecision highp int;\n'+src);gl.compileShader(sh);
    if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));
    gl.attachShader(prog,sh);
  }
  gl.linkProgram(prog);
  if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
  return prog;
}
const floor=gl&&program(
`out vec2 uv;
void main(){
 vec2 a=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);
 uv=a;gl_Position=vec4(a,0.999,1.);
}`,
`in vec2 uv;
uniform vec3 center,eye,right,up;
uniform vec2 zoom;
uniform float path;
out vec4 color;
void main(){
 vec2 q=uv/zoom;
 vec3 p=center+right*q.x+up*q.y;
 p-=eye*(p.z/max(eye.z,.04));
 vec2 a=p.xy+vec2(path,0.);
 vec2 d=abs(fract(a*4.-.5)-.5)/max(fwidth(a*4.),vec2(.0001));
 float grid=1.-min(1.,min(d.x,d.y));
 float rad=length(a-vec2(path,0.));
 float ring=1.-smoothstep(.0,.004,abs(rad-1.0));
 float fall=smoothstep(.35,2.4,length(uv*vec2(.86,1.)));
 vec3 base=mix(vec3(.197,.267,.30),vec3(.074,.115,.14),.15+.72*fall);
 base+=vec3(.041,.052,.049)*(grid*.60+ring*.8)*exp(-rad*.5);
 base*=1.-.39*exp(-dot(p.xy,p.xy)*3.1);
 color=vec4(base,1.);
}`);
const object=gl&&program(
`layout(location=0) in vec3 point;
layout(location=1) in vec3 normal;
layout(location=2) in vec2 st;
layout(location=3) in float bone;
layout(location=4) in vec3 paint;
uniform vec4 q[34],q0[34];
uniform vec3 p[34],p0[34];
uniform vec3 center,eye,right,up;
uniform vec2 zoom;
uniform int shadow;
out vec3 n,tint;
out vec2 uv;
out float errorMM,h;
vec3 spin(vec4 a,vec3 v){return v+2.*cross(a.xyz,cross(a.xyz,v)+a.w*v);}
void main(){
 int j=int(bone+.5);
 vec3 a=p[j]+spin(q[j],point);
 vec3 b=p0[j]+spin(q0[j],point);
 n=spin(q[j],normal);tint=paint;uv=st;errorMM=length(a-b)*1000.;h=a.z;
 if(shadow==1){a.xy+=vec2(.36,.24)*a.z;a.z=.0001;}
 a-=center;
 gl_Position=vec4(vec2(dot(a,right),dot(a,up))*zoom,-dot(a,eye)*.15,1.);
}`,
`in vec3 n,tint;
in vec2 uv;
in float errorMM,h;
uniform sampler2D diffuse;
uniform int mode,shadow;
uniform vec3 eye;
out vec4 color;
void main(){
 if(shadow==1){color=vec4(.023,.042,.054,.4);return;}
 vec3 N=normalize(n);
 vec3 light=normalize(vec3(-.44,-.58,.81));
 float sun=max(0.,dot(N,light));
 float edge=pow(1.-max(0.,dot(N,eye)),3.);
 float rim=max(0.,dot(N,normalize(vec3(.4,.8,.6))));
 vec3 albedo=texture(diffuse,uv).rgb;
 if(mode==1)albedo=tint;
 if(mode==2)albedo=mix(mix(vec3(.32,.44,.49),vec3(.97,.72,.26),smoothstep(.15,4.,errorMM)),vec3(1.,.19,.095),smoothstep(4.,10.,errorMM));
 vec3 base=albedo*(vec3(.56,.59,.63)+sun*vec3(.65,.60,.53))+vec3(.19,.28,.33)*rim*(.25+.75*edge);
 base*=.74+.26*smoothstep(-.02,.08,h);
 if(h<-.004&&mode==2)base=vec3(1.,.07,.4);
 color=vec4(base,1.);
}`);
function mesh(key){
 if(pack[key])return pack[key];
 const m=window['mesh'+key],vao=gl.createVertexArray(),texture=gl.createTexture();
 const verts=f32(m.data),idx=new Uint16Array(bytes(m.indices).buffer);
 gl.bindVertexArray(vao);
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,verts,gl.STATIC_DRAW);
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,idx,gl.STATIC_DRAW);
 let off=0;
 [3,3,2,1,3].forEach((size,i)=>{gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,size,gl.FLOAT,false,48,off);off+=4*size});
 gl.bindTexture(gl.TEXTURE_2D,texture);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([180,165,126,255]));
 const img=new Image();
 img.onload=()=>{
   gl.bindTexture(gl.TEXTURE_2D,texture);
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
   gl.generateMipmap(gl.TEXTURE_2D);
   pack[key].ready=true;draw();
 };
 img.src=m.color;
 return pack[key]={vao,texture,count:idx.length,ready:false};
}
function options(id,rows,selected){
 const el=$(id);el.replaceChildren(...rows.map(([key,name])=>new Option(name,key)));
 if(rows.some(a=>a[0]==selected))el.value=selected;
 return el.value;
}
function decoded(item){
 if(typeof item.p==='string')for(const k of ['p','q','x','path','mesh','low','rot','centres'])item[k]=f32(item[k]);
 return item;
}
const triple=(a,k)=>a.subarray(3*k,3*k+3);
function selectForm(){
 form=$('form').value;
 const list=Object.keys(TAKES).filter(k=>TAKES[k].key===form).sort((a,b)=>order.indexOf(a.split('_')[1])-order.indexOf(b.split('_')[1]));
 clip=options('take',list.map(k=>[k,titles[k.split('_')[1]]]),list.find(k=>k.split('_')[1]===clip.split('_')[1]));
 if(form==='K01'&&clip.endsWith('Sweep'))clip=$('take').value=list[0];
 reset();selectTake();
}
function selectTake(){
 clip=$('take').value;
 const available=TAKES[clip].methods;
 const list=Object.entries(methods).filter(([k])=>k in available&&(k!=='assembly'||clip.endsWith('Ambush')));
 method=options('method',list,method);
 original=decoded(available.original);ground=bytes(TAKES[clip].ground);
 $('frame').max=original.n-1;
 const fraction=clip.endsWith('Ambush')?1.4/1.9:clip.endsWith('Snatch')?.5:clip.endsWith('Sweep')?.625:.25;
 frame=Math.round((original.n-1)*fraction/4)*4;
 selectMethod();
}
function selectMethod(){
 stop();
 method=$('method').value;
 current=decoded(TAKES[clip].methods[method]);
 $('which').textContent=methods[method];
 $('rev').textContent=tissue[form];
 $('quality').textContent='p95 центров '+mm(current.summary.p95);
 const tip=Float32Array.from({length:original.n},(_,i)=>{
   const j=i*12+8;
   return 1000*Math.hypot(...triple(current.x,j).map((a,k)=>a-original.x[j*3+k]));
 });
 values={tip,mesh:current.mesh,rot:current.rot,low:current.low};
 $('explain').textContent=descriptions[method]+' За опорную фазу наибольший сдвиг '+mm(current.summary.slip)+' при масштабе 1. В этюде ×'+num(current.summary.scale)+' он составит '+mm(current.summary.slip_world)+'.';
 $('source').textContent=clip+' · '+tissue[form]+' · '+window['mesh'+form].tri.toLocaleString('ru')+' треугольников. p95 показан по 33 центрам на всём движении. Оценка контактов относится только к ровному полу.';
 draw();
}

const pressed=id=>$(id).ariaPressed==='true';
function reset(){
 yaw=-.48;tilt=.46;mag=1;$('focus').ariaPressed='false';
}
function render(){
 if(!gl)return;
 const m=mesh(form),W=scene.width/2,H=scene.height;
 const eye=[Math.sin(yaw)*Math.cos(tilt),-Math.cos(yaw)*Math.cos(tilt),Math.sin(tilt)];
 const right=[Math.cos(yaw),Math.sin(yaw),0];
 const up=[-Math.sin(tilt)*right[1],Math.sin(tilt)*right[0],Math.cos(tilt)];
 const center=pressed('focus')?triple(original.x,frame*12+8):[0,-.094,form==='F03'?.354:.23];
 const s=mag*(pressed('focus')?2.36:1)*Math.min(W/2.09,H/(form==='F03'?1.54:1.28));
 const zoom=[s*2/W,s*2/H],path=current.path[frame];
 const cam=prog=>{
   gl.useProgram(prog);
   for(const [k,v] of Object.entries({center,right,up,eye}))gl.uniform3fv(gl.getUniformLocation(prog,k),v);
   gl.uniform2fv(gl.getUniformLocation(prog,'zoom'),zoom);
 };
 gl.clearColor(.12,.17,.19,1);gl.stencilMask(0xff);
 gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT|gl.STENCIL_BUFFER_BIT);
 ctx.clearRect(0,0,2*W,H);
 for(let i=0;i<2;i++){
   const take=i?current:original;
   gl.viewport(i*W,0,W,H);
   gl.disable(gl.DEPTH_TEST);
   cam(floor);
   gl.uniform1f(gl.getUniformLocation(floor,'path'),path);
   gl.bindVertexArray(null);gl.drawArrays(gl.TRIANGLES,0,3);
   cam(object);
   const loc=k=>gl.getUniformLocation(object,k);
   const slice=(a,count)=>a.subarray(frame*count,(frame+1)*count);
   gl.uniform4fv(loc('q[0]'),slice(take.q,136));gl.uniform3fv(loc('p[0]'),slice(take.p,102));
   gl.uniform4fv(loc('q0[0]'),slice(original.q,136));gl.uniform3fv(loc('p0[0]'),slice(original.p,102));
   gl.uniform1i(loc('mode'),i?paint:Math.min(1,paint===2?0:paint));
   gl.bindVertexArray(m.vao);gl.bindTexture(gl.TEXTURE_2D,m.texture);
   gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
   gl.enable(gl.STENCIL_TEST);gl.stencilFunc(gl.EQUAL,0,255);gl.stencilOp(gl.KEEP,gl.KEEP,gl.INCR);
   gl.uniform1i(loc('shadow'),1);
   gl.drawElements(gl.TRIANGLES,m.count,gl.UNSIGNED_SHORT,0);
   gl.disable(gl.STENCIL_TEST);gl.disable(gl.BLEND);gl.enable(gl.DEPTH_TEST);
   gl.uniform1i(loc('shadow'),0);
   gl.drawElements(gl.TRIANGLES,m.count,gl.UNSIGNED_SHORT,0);
   ctx.save();ctx.translate(i*W,0);ctx.beginPath();ctx.rect(0,0,W,H);ctx.clip();
   const pos=v=>{
     const dot=dir=>(v[0]-center[0])*dir[0]+(v[1]-center[1])*dir[1]+(v[2]-center[2])*dir[2];
     return [W*.5+s*dot(right),H*.5-s*dot(up)];
   };
   const dpr=over.width/over.clientWidth,ink=i?'#ffcd82':'#89eee1';
   const dot=(v,r,c)=>{ctx.beginPath();ctx.arc(...pos(v),r*dpr,0,Math.PI*2);ctx.fillStyle=c;ctx.fill()};
   if(pressed('bones')){
     const parent=window['mesh'+form].parents;
     const at=j=>triple(take.p,frame*34+j);
     const line=(a,b)=>{ctx.moveTo(...pos(a));ctx.lineTo(...pos(b))};
     ctx.lineWidth=1.5*dpr;ctx.strokeStyle='#e1eceda9';ctx.beginPath();
     for(let j=2;j<34;j++)line(at(j),at(parent[j]));
     [4,7,10,13,20,23,26,29,16,17,32,33].forEach((j,k)=>line(at(j),triple(take.x,frame*12+k)));
     ctx.stroke();
     for(let j=1;j<34;j++)dot(at(j),2.2,'#172326');
     for(let k=0;k<8;k++)dot(triple(take.x,frame*12+k),3.2,ground[frame*8+k]?'#82fff3':'#ec965e');
   }
   if(pressed('trail')){
     ctx.beginPath();
     for(let j=0;j<take.n;j++)ctx.lineTo(...pos(triple(take.x,12*j+8)));
     ctx.lineJoin='round';ctx.lineWidth=3.3*dpr;ctx.strokeStyle='#1522289c';ctx.stroke();
     ctx.lineWidth=1.4*dpr;ctx.strokeStyle=ink;ctx.stroke();
     const tip=triple(take.x,frame*12+8);
     dot(tip,5.2,'#0c1920');dot(tip,3.8,ink);dot(tip,1.8,'#0e2429');
   }
   if(W>310*dpr){
     const x=17*dpr,y=H-14*dpr,len=.2*s;
     ctx.lineWidth=dpr;ctx.strokeStyle='#d5e0dcaa';ctx.beginPath();
     ctx.moveTo(x,y-4*dpr);ctx.lineTo(x,y);ctx.lineTo(x+len,y);ctx.lineTo(x+len,y-4*dpr);ctx.stroke();
     ctx.font=11*dpr+'px Segoe UI';ctx.fillStyle='#c2d5d9';ctx.fillText('20 см',x,y-8*dpr);
   }
   ctx.restore();
 }
 ctx.fillStyle='#223137';ctx.fillRect(W-1,0,2,H);
}
function graph(id,data){
 const el=$(id+'Graph'),cx=el.getContext('2d');
 const w=el.width=Math.floor(2*el.clientWidth),h=el.height=70;
 const lo=Math.min(0,...data),range=Math.max(.001,Math.max(...data)-lo);
 const x=i=>3+(w-6)*i/(data.length-1),y=i=>h-7-(h-14)*(data[i]-lo)/range;
 cx.lineWidth=2;cx.strokeStyle='#4b6068';cx.beginPath();cx.moveTo(0,h-7+(h-14)*lo/range);cx.lineTo(w,h-7+(h-14)*lo/range);cx.stroke();
 cx.beginPath();for(let j=0;j<data.length;j++)cx.lineTo(x(j),y(j));
 cx.strokeStyle=id==='low'?'#6bcfc5':'#e0ad71';cx.lineWidth=2.6;cx.stroke();
 cx.beginPath();cx.moveTo(x(frame),0);cx.lineTo(x(frame),h);cx.strokeStyle='#d3e2e8';cx.lineWidth=2;cx.stroke();
 cx.fillStyle='#fff9e9';cx.beginPath();cx.arc(x(frame),y(frame),4.6,0,Math.PI*2);cx.fill();
 $(id+'Now').textContent=num(data[frame])+(id==='rot'?'°':' мм');
}
function draw(){
 if(tab!=='compare'||!current)return;
 render();
 $('frame').value=frame;
 $('time').textContent=num(frame/4,frame%4?2:0)+' к. · '+num(frame/120)+' с';
 for(const [key,data] of Object.entries(values))graph(key,data);
 const bits=[];
 for(let i=0;i<8;i++){
   if(i%4===0)bits.push('<span>'+(i?'Левые':'Правые')+'</span>');
   const z=current.x[(frame*12+i)*3+2]*1000;
   const down=Math.abs(z)<=4,inPhase=ground[8*frame+i];
   bits.push('<i title="'+(i<4?'R':'L')+(i%4+1)+' · '+mm(z)+'" class="foot '+(inPhase?'phase ':'')+(down?'down':(inPhase?'bad':''))+'"></i>');
 }
 bits.push('<span>Опора · '+ground.slice(frame*8,frame*8+8).reduce((a,b)=>a+b,0)+' из 8</span>');
 $('feetbar').innerHTML=bits.join('');
 eyeFrame();
}
function resize(){
 if(tab!=='compare')return;
 const size=$('space').getBoundingClientRect(),ratio=Math.min(2,window.devicePixelRatio||1);
 scene.width=over.width=2*Math.round(size.width*ratio/2);
 scene.height=over.height=Math.round(size.height*ratio);draw();
}
function stop(){
 cancelAnimationFrame(play);play=0;
 $('play').textContent=$('filmPlay').textContent='Пуск';
}
function go(k){stop();frame=clamp(Math.round(k),0,current.n-1);draw()}
function advance(s){
 if(tab==='film'){stop();$('filmFrame').value=Number($('filmFrame').value)+s;film();return}
 go(frame+s*Number($('step').value));
}
function toggle(){
 if(play){stop();return}
 const video=tab==='film',max=video?33:current.n,rate=video?8:120*Number($('rate').value);
 const start=performance.now(),from=video?Number($('filmFrame').value):frame;
 $(video?'filmPlay':'play').textContent='Пауза';
 const tick=t=>{
   const i=(from+Math.floor((t-start)*rate/1000))%max;
   if(video){if(i!==Number($('filmFrame').value)){$('filmFrame').value=i;film()}}
   else if(frame!==i){frame=i;draw()}
   play=requestAnimationFrame(tick);
 };
 play=requestAnimationFrame(tick);
}

function film(){
 const name=$('direction').value,k=$('trial').value,j=Number($('filmFrame').value);
 const rec=VIDEOS[k][name],dir='view/wan/',tail=name+'-'+j,mode=rec.mode;
 const raw=$('guide').value==='input',few=mode.startsWith('five');
 const absent=!raw&&few&&j%8!==0;
 const edges=!raw&&['edge','five','fixed'].includes(mode);
 const fixed=!raw&&mode==='fixed'&&j%8!==0;
 $('command').src=dir+(fixed?'fixed-'+name+'.png':edges?'edges-'+tail+'.png':'clean-input-'+tail+'.webp');
 $('command').style.visibility=absent?'hidden':'visible';
 $('command').parentElement.style.backgroundColor=absent?'#808080':'#222730';
 $('guideLabel').textContent=absent?'Нет подсказки':fixed?'Только неподвижная часть':edges?'Управляющий контур':'Заданный жест';
 $('movie').src=dir+k+'-'+tail+'.webp';
 $('runLabel').textContent=$('trial').selectedOptions[0].textContent;
 $('filmTime').textContent=j+' к. · '+num(j/16)+' с';
 if(mode==='five_local'){
   $('filmInfo').textContent='Расчёт рига по пяти позам занял '+num(rec.time,1)+' с. Без сети и генерации. Ошибка p95 на пяти позах '+mm(rec.seed_error)+', на остальных 28 кадрах после импорта в Godot '+mm(rec.gap_error)+'. Зафиксированы все звенья, кроме правой клешни.';
   return;
 }
 $('filmInfo').textContent='Ход на первом виде '+(rec.dx?num(rec.dx,1)+' px':'не прочитан')+' при команде '+num(rec.goal,1)+' px. Две камеры приняли конец клешни в '+rec.accepted+' из 33 кадров. '+(rec.p95?'Прямая ошибка p95 '+mm(rec.p95)+'. ':'')+(+rec.passed?'Прошёл пробные условия чтения.':'Пробные условия чтения не выполнены.');
}
function field(){
 const k=$('subject').value,angle=$('view').value,light=$('light').value;
 const files=FIELD[k].files;
 $('fieldImages').replaceChildren();
 for(const span of [16,32]){
   const label=document.createElement('div');label.className='eyebrow';
   label.textContent='Поле '+span+' м · '+num(FIELD[k].time)+' с';
   const row=document.createElement('div');row.className='distance';
   for(const mode of ['original',$('fieldMethod').value]){
     const img=new Image();img.src='field/frames/'+files[[mode,span,angle,light].join('-')];
     img.alt=(mode==='original'?'Исходник':methods[mode])+' · '+span+' м';row.appendChild(img);
   }
   $('fieldImages').append(label,row);
 }
}
function changeTab(k){
 stop();tab=k;all('nav button').forEach(b=>b.classList.toggle('selected',b.dataset.tab===k));
 for(const id of ['compare','film','field'])$(id).hidden=k!==id;
 if(k==='compare')resize();else if(k==='film')film();else field();
}
all('nav button').forEach(b=>b.onclick=()=>changeTab(b.dataset.tab));
$('form').onchange=selectForm;$('take').onchange=selectTake;$('method').onchange=selectMethod;
$('prev').onclick=$('filmPrev').onclick=()=>advance(-1);$('next').onclick=$('filmNext').onclick=()=>advance(1);
$('play').onclick=$('filmPlay').onclick=toggle;
$('frame').oninput=e=>go(+e.target.value);
$('rate').onchange=()=>{if(play){stop();toggle()}};
$('filmFrame').oninput=()=>{stop();film()};
$('apex').onclick=()=>{stop();$('filmFrame').value=16;film()};
for(const k of ['trial','direction','guide'])$(k).onchange=()=>{stop();film()};
for(const k of ['subject','view','light','fieldMethod'])$(k).onchange=field;
for(const k of ['trail','bones','focus'])$(k).onclick=()=>{$(k).ariaPressed=String(!pressed(k));draw()};
for(const b of all('[data-paint]'))b.onclick=()=>{
  paint=Number(b.dataset.paint);all('[data-paint]').forEach(x=>x.classList.toggle('selected',x===b));draw();
};
for(const b of all('[data-jump]'))b.onclick=()=>{
  const k=b.dataset.jump,v=values[k];go(v.indexOf(k==='low'?Math.min(...v):Math.max(...v)));
};
$('reset').onclick=over.ondblclick=()=>{reset();draw()};
over.onpointerdown=e=>{dir=[e.clientX,e.clientY,yaw,tilt];over.setPointerCapture(e.pointerId)};
over.onpointermove=e=>{if(dir){yaw=dir[2]-(e.clientX-dir[0])*.009;tilt=clamp(dir[3]+(e.clientY-dir[1])*.009,.06,1.53);draw()}};
over.onlostpointercapture=over.onpointerup=()=>{dir=null};
over.addEventListener('wheel',e=>{e.preventDefault();mag=clamp(mag*Math.exp(-e.deltaY*.0012),.5,4);draw()},{passive:false});
window.addEventListener('resize',resize);
window.addEventListener('keydown',e=>{
 if(e.target.tagName==='SELECT'||e.target.tagName==='INPUT'||tab==='field')return;
 if(e.code==='Space'){e.preventDefault();toggle()}
 if(e.code==='ArrowRight'||e.code==='ArrowLeft'){e.preventDefault();advance(e.code==='ArrowRight'?1:-1)}
});
const labels={input:'Контрольный рендер',codec:'Только кодек',edge:'Wan · полный контур',five:'Wan · пять контуров',five_rgb:'Wan · пять цветных поз',colour:'Wan · цвет на каждом кадре',fixed:'Wan · пять поз и неподвижный контур'};
labels.five_local='Пять поз · напрямую на риге';
const videoKeys=Object.entries(VIDEOS).map(([k,v])=>[k,labels[v.out.mode]+(v.out.run==='repeat'?' · повтор':'')]);
options('trial',videoKeys,videoKeys.find(x=>x[0].endsWith('-edge'))?.[0]);
options('subject',Object.entries(FIELD).map(([k,v])=>[k,v.title]));
const landmarks=['Нога R1','Нога R2','Нога R3','Нога R4','Нога L1','Нога L2','Нога L3','Нога L4','Конец правой клешни','Правый палец','Конец левой клешни','Левый палец'];
options('point',landmarks.map((x,i)=>[String(i),x]),'8');
function eyeFrame(){
 if($('eyePanel').hidden)return;
 const item=EYES.clips[clip],weights=item[$('version').value],i=Math.round(frame/4),k=Number($('point').value);
 const img=$('filmstrip'),src='view/shots/'+item.tag+'-'+i+'.png';
 if(img.getAttribute('src')!==src)img.src=src;
 if(typeof item.uv==='string'){item.uv=f32(item.uv);item.visible=bytes(item.visible)}
 if(typeof weights.uv==='string'){weights.uv=f32(weights.uv);weights.conf=f32(weights.conf)}
 const c=$('marks').getContext('2d');c.clearRect(0,0,1344,448);
 let count=0;const words=[];
 for(let v=0;v<3;v++){
   const j=(i*3+v)*12+k,good=weights.conf[j]>=EYES.cut;
   const x0=item.uv[j*2],y0=item.uv[j*2+1],x=weights.uv[j*2],y=weights.uv[j*2+1];
   c.save();c.translate(v*448,0);c.beginPath();c.rect(0,0,448,448);c.clip();
   c.fillStyle='#c9dadd';c.font='600 15px Segoe UI';
   c.fillText(['Спереди','Справа','Сверху сзади'][v],18,27);
   if(!item.visible[j])c.setLineDash([6,3]);
   c.beginPath();c.arc(x0,y0,12,0,Math.PI*2);c.strokeStyle='#142328';c.lineWidth=5;c.stroke();
   c.strokeStyle='#80f4ec';c.lineWidth=2.5;c.stroke();c.setLineDash([]);
   if(good){
     count++;
     c.beginPath();c.moveTo(x-7,y);c.lineTo(x+7,y);c.moveTo(x,y-7);c.lineTo(x,y+7);
     c.strokeStyle='#142328';c.lineWidth=5;c.stroke();c.strokeStyle='#ffd38f';c.lineWidth=2.5;c.stroke();
   }
   const msg=good?'ошибка '+num(Math.hypot(x0-x,y0-y),1)+' px':'пропуск';
   words.push(['Спереди','Справа','Сверху'][v]+' — '+msg);
   c.fillStyle=good?'#ffcf88':'#a6bbc4';c.fillText(msg,18,428);c.restore();
 }
 $('found').textContent='Кадр '+i+' · принято '+count+' из 3';
 $('cameraNote').textContent=words.join('   ·   ');
}
$('showEyes').onclick=()=>{
 $('eyePanel').hidden=!$('eyePanel').hidden;
 $('showEyes').setAttribute('aria-expanded',String(!$('eyePanel').hidden));
 $('showEyes').textContent=$('eyePanel').hidden?'Что видит сеть':'Скрыть снимки';eyeFrame();
};
$('point').onchange=$('version').onchange=eyeFrame;
function example(asset,key,mode,idx,point,yw,pitch){
 $('form').value=asset;selectForm();$('take').value=asset+'-'+key;selectTake();
 $('method').value=mode;selectMethod();
 yaw=yw;tilt=pitch;$('point').value=point;$('version').value='base';$('bones').ariaPressed='false';
 $('trail').ariaPressed=String(point===8);go(4*idx);document.querySelector('[data-paint="2"]').click();
}
$('hook').onclick=()=>example('F03','F03_Snatch','shape',37,8,-.94,.37);
$('double').onclick=()=>example('F03','F03_Snatch','pair',17,4,.86,.27);
$('fold').onclick=()=>example('K01','K01_Ambush','capture',9,7,1.81,.12);
$('corrected').onclick=()=>{$('method').value='final';selectMethod()};
selectForm();resize();
