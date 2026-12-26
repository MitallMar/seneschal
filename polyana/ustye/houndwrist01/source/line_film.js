/* Same kinematics and projection as the interactive display. No external images. */
const out=document.createElement('canvas'),fc=out.getContext('2d',{alpha:false});
out.width=1920;out.height=1080;
function ease(v){const x=clamp(v,0,1);return x*x*(3-2*x)}
const cuts=[
 [96,'Запястье в профиль','Слева пясть уходит назад. Справа она продолжает направление предплечья.',(s,t)=>{s.bones=t<2.1}],
 [96,'Ракурс снимка','Камеры движутся синхронно. Пальцы остаются на той же траектории.',(s,t)=>{s.bones=false;s.yaw=48.1*ease(t/2.5);s.pitch=31*ease(t/2.5)}],
 [120,'Вся передняя лапа','При отрыве сгиб сохраняется. К верхней точке запястье раскрывается.',(s,t)=>{s.full=true;s.time=Math.round(180*clamp((t-.5)/3,0,1));s.yaw=9;s.pitch=4}],
 [102,'Другая лапа','Та же фаза с противоположной стороны. Видны разные положения локтей.',(s,t)=>{s.side='L';s.yaw=180-22*ease(t/3);s.pitch=10*ease(t/3);s.bones=t<1.6;s.full=t>=2.2}],
 [90,'Два варианта','При 6° лапа почти прямая. При 12° сохраняется небольшой изгиб.',(s,t)=>{s.old='12';s.goal='6';s.bones=t<1.6;s.yaw=9}],
 [126,'На подъёме и посадке','Макет с одинаково сглаженными весами. Углы указаны для выбранной фазы.',(s,t)=>{s.time=Math.round(180*clamp((t-.4)/3.4,0,1));s.yaw=30-45*ease(t/3.8);s.pitch=11;s.bones=false}],
 [75,'Предложение','Сравнение с оригиналом. Ограничиваем сгиб запястья только в воздухе.',(s,t)=>{s.old='raw';s.yaw=0}]
];
function frameAt(index,asPNG=false){
 let i=index,cut;
 for(const part of cuts){cut=part;if(i<part[0])break;i-=part[0]}
 const st={...init};cut[3](st,i/30);
 const w=1920,h=1080,top=114,height=816;
 fc.fillStyle='#0f1721';fc.fillRect(0,0,w,h);
 fc.save();fc.translate(0,top);
 const [left,right]=drawPair(fc,w,height,st,1.55,true);
 fc.restore();
 const side=st.side==='R'?'правая':'левая';
 label(fc,'Гончая   /   '+cut[1],50,54,42,chalk,600);
 label(fc,'МАКЕТ    ·    ПРЫЖОК 180° ВЛЕВО    /    '+side.toUpperCase()+' ЛАПА',1870,35,23,subtle,550,'right');
 label(fc,'Кадр '+fmt(st.time/4,2).replace(',00','')+'    ·    '+(left.contact?'Опора':'Лапа в воздухе'),1870,77,26,left.contact?teal:chalk,500,'right');
 const samples=DATA.clips[st.clip].legs[st.side].on;
 const y=966,x=j=>50+1820*j/(samples.length-1);
 for(let j=0;j<samples.length-1;j++){
   fc.fillStyle=samples[j]?'#447b79':'#34465b';fc.fillRect(x(j),y-4,x(1)-49,8);
 }
 line(fc,[x(st.time),y-12],[x(st.time),y+12],5,chalk);
 label(fc,cut[2],50,1025,32,chalk,500);
 if(gl.getError()!==0)throw Error('WebGL');
 return asPNG?out.toDataURL():out.toDataURL('image/jpeg',.965);
}
window.frameAt=frameAt;
window.totalFrames=cuts.reduce((n,x)=>n+x[0],0);
