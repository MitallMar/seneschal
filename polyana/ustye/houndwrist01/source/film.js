/* Loaded by the local capture harness only. All drawing uses the same scene as the viewer. */
const out=document.createElement('canvas'),fc=out.getContext('2d',{alpha:false});
out.width=1920;out.height=1080;
function ease(v){const x=clamp(v,0,1);return x*x*(3-2*x)}
const still={clip:'leapLeft180',side:'R',time:89,mode:'wrist',yaw:0,pitch:0,zoom:1,
  bones:true,solid:true,full:false,shot:false};
const cuts=[
 [3.6,'Ракурс снимка','Пясть выделена цветом. Обе камеры поворачиваются вместе.',(s,t)=>{s.yaw=48.1*(1-ease((t-.8)/2.5));s.pitch=31*(1-ease((t-.8)/2.5));s.bones=t>2.7}],
 [3.2,'Сбоку','Справа запястье меньше выступает вперёд. Пальцы остаются на том же месте.',()=>{}],
 [3.8,'Вся лапа','Локоть следует за запястьем. Когда лапа опирается на землю, позы совпадают.',(s,t)=>{s.full=true;s.time=Math.round(180*clamp((t-.3)/3,0,1));s.yaw=10;s.pitch=4}],
 [3.8,'Полёт крупно','Вид со стороны правой лапы. Подъём, группировка и выход на опору.',(s,t)=>{s.time=Math.round(36+104*clamp((t-.25)/3.2,0,1));s.yaw=42-68*ease(t/3.8);s.pitch=17;s.bones=false}],
 [2.8,'Проверка весов','Распределение весов меняет складку на оболочке. Изгиб костей остаётся.',(s,t)=>{s.mode='weights';s.bones=t>1.3;s.yaw=14;s.pitch=8}],
 [2.8,'Проверка пальцев','Если опустить только пальцы, выступ у запястья сохраняется.',(s,t)=>{s.mode='toe';s.yaw=8;s.pitch=2}],
 [3.6,'Обратная сторона','Левая лапа при полном обороте. В конце группировки сохраняется небольшой изгиб.',(s,t)=>{s.side='L';s.clip='leapLeft360';s.time=Math.round(72+92*clamp((t-.3)/3,0,1));s.yaw=158+40*ease(t/3.3);s.pitch=10}],
 [3.5,'Контроль на беге','Та же проба на старом беге. Для сравнения сохранены начало и конец цикла.',(s,t)=>{s.clip='run';s.time=Math.round(136*clamp((t-.2)/3,0,1));s.yaw=12;s.pitch=5}],
 [3.1,'Предложение','Смягчить уход пясти назад только в воздухе. Поворот пальцев оставить прежним.',(s,t)=>{s.yaw=30*(1-ease(t/2));s.pitch=12*(1-ease(t/2));s.bones=t>1.25}]
];
function frameAt(index,asPNG=false){
 let t=index/30,cut;
 for(const part of cuts){cut=part;if(t<part[0]-1e-6)break;t-=part[0]}
 const st={...still};cut[3](st,t);
 const w=1920,h=1080,top=114,height=816;
 fc.fillStyle='#0f1721';fc.fillRect(0,0,w,h);
 fc.save();fc.translate(0,top);
 const [left,right]=drawPair(fc,w,height,st,1.55,true);
 fc.restore();
 const side=st.side==='R'?'правая':'левая';
 label(fc,'Гончая   /   '+cut[1],50,54,42,chalk,600);
 label(fc,'МАКЕТ    ·    '+clipTitles[st.clip].toUpperCase()+'    /    '+side.toUpperCase()+' ЛАПА',1870,35,23,subtle,550,'right');
 label(fc,'Кадр '+fmt(st.time/4,2).replace(',00','')+'    ·    '+(left.contact?'Опора':'Лапа в воздухе'),1870,77,26,left.contact?teal:chalk,500,'right');
 const g=DATA.clips[st.clip],samples=g.legs[st.side].data;
 const y=966;
 const x=i=>50+1820*i/(samples.length-1);
 for(let i=0;i<samples.length-1;i++){
   fc.fillStyle=samples[i].at(-1)?'#447b79':'#34465b';fc.fillRect(x(i),y-4,x(1)-49,8);
 }
 line(fc,[x(st.time),y-12],[x(st.time),y+12],5,chalk);
 label(fc,cut[2],50,1025,32,chalk,500);
 if(gl.getError()!==0)throw Error('WebGL');
 return asPNG?out.toDataURL():out.toDataURL('image/jpeg',.965);
}
window.frameAt=frameAt;
window.totalFrames=cuts.reduce((n,x)=>n+Math.round(x[0]*30),0);
