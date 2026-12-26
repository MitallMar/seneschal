function pose(st,mode){
 const tick=Math.round(st.time),leg=DATA.clips[st.clip].legs[st.side];
 const key=mode==='control'?st.old:st.goal;
 const base=leg.common[tick],a=leg[key][tick];
 const p=[base.slice(0,3),a.slice(0,3),a.slice(3,6),base.slice(3,6),base.slice(6,9)];
 const r=[a.slice(6,15),a.slice(15,24),a.slice(24,33),base.slice(9,18)];
 const v=p.slice(1).map((b,j)=>sub(b,p[j]));
 return {p,r,contact:leg.on[tick],wrist:angle(v[1],v[2]),toe:angle(v[2],v[3]),back:-100*v[2][1]};
}
function titleFor(key){
 return key==='old'?'Прежняя проба':key==='raw'?'Оригинал':'Проба · '+key+'°';
}
const clip=()=>DATA.clips[state.clip],leg=()=>clip().legs[state.side];
const chart=document.createElement('canvas'),curve=$('curve');
function chartBackground(){
 const [w,h,z]=sizeCanvas(curve);
 chart.width=w;chart.height=h;
 const c=chart.getContext('2d');
 const trace=['control','wrist'].map(mode=>leg().on.map((_,time)=>pose({...state,time},mode).wrist));
 const ceiling=Math.ceil(Math.max(...trace.flat())/10)*10;
 $('range').textContent='0–'+ceiling+'°';
 const n=clip().n,x=i=>w*i/(n-1),y=angle=>h-9*z-angle*(h-14*z)/ceiling;
 for(let a=0;a<=ceiling;a+=10)line(c,[0,y(a)],[w,y(a)],z,'#283542');
 for(let i=0;i<n;i++)if(leg().on[i]){c.fillStyle='#477d77';c.fillRect(x(i),h-4*z,w/n+1,4*z)}
 for(let j=0;j<2;j++){
   c.strokeStyle=j?teal:gold;c.lineWidth=(j?2:2.5)*z;c.beginPath();
   trace[j].forEach((a,i)=>c.lineTo(x(i),y(a)));
   c.stroke();
 }
}
function drawGraph(){
 const c=curve.getContext('2d'),x=curve.width*state.time/(clip().n-1);
 c.clearRect(0,0,curve.width,curve.height);c.drawImage(chart,0,0);
 line(c,[x,0],[x,curve.height],2,'#ffffff');
}
const init={clip:'leapLeft180',side:'R',time:89,mode:'wrist',old:'old',goal:'12',soft:true,
 yaw:0,pitch:0,zoom:1,bones:true,solid:true,full:false,shot:false,play:false,orbit:false};
Object.assign(state,init);
function show(update=false){
 const [w,h,z]=sizeCanvas(scene);
 const [a,b]=drawPair(ctx,w,h,state,z);
 $('clock').textContent='Кадр '+fmt(Math.round(state.time)/4,2).replace(',00','')+' / '+(clip().n-1)/4;
 $('state').innerHTML=a.contact?'<b>Лапа на опоре</b>':'Лапа в воздухе';
 if(update){
   $('timeline').max=clip().n-1;
   for(const id of ['clip','side','old'])$(id).value=state[id];
   for(const id of ['bones','solid','full','orbit','shot','soft'])$(id).setAttribute('aria-pressed',String(state[id]));
   for(const a of ['20','12','6'])$('a'+a).setAttribute('aria-pressed',String(a===state.goal));
   $('play').textContent=state.play?'Ⅱ Пауза':'▶ Пуск';
   $('caption').textContent=(state.goal===state.old?'Сейчас обе позы одинаковые. ':'Ориентир '+state.goal+'° выбран для макета. ')+
     (state.soft?'Сглаживание оболочки включено с обеих сторон.':'Виден исходный переход весов над пальцами.')+' Траектория пальцев сохранена.';
   chartBackground();
 }
 $('timeline').value=Math.round(state.time);drawGraph();
}
function pause(){state.play=false;state.orbit=false}
function seek(value){pause();state.time=clamp(value,0,clip().n-1);show(true)}
for(const [id,title] of Object.entries(clipTitles))if(DATA.clips[id])$('clip').add(new Option(title,id));
$('clip').onchange=e=>{state.clip=e.target.value;state.shot=false;seek(clip().events.apex)};
for(const id of ['side','old'])$(id).onchange=e=>{state[id]=e.target.value;show(true)};
for(const a of ['6','12','20'])$('a'+a).onclick=()=>{state.goal=a;show(true)};
$('soft').onclick=()=>{state.soft=!state.soft;show(true)};
$('timeline').oninput=e=>seek(+e.target.value);
curve.style.cursor='pointer';curve.onclick=e=>seek(Math.round(e.offsetX/curve.clientWidth*(clip().n-1)));
$('play').onclick=()=>{state.play=!state.play;if(state.play&&state.time>=clip().n-1)state.time=0;show(true)};
$('next').onclick=()=>seek(Math.round(state.time)+4);$('back').onclick=()=>seek(Math.round(state.time)-4);
for(const id of ['takeoff','apex','touch'])$(id).onclick=()=>seek(clip().events[id]);
$('reset').onclick=()=>{Object.assign(state,init);$('speed').value='.25';show(true)};
