"use strict";
const $=id=>document.getElementById(id);
const defs={
 K01:{name:"Осыпник",right:"Под коркой",middle:"Охра",rev:"DI-0004@slate01",old:"v01",height:"Размах 2,48 м · 19 672 треугольника · 4 движения",
 description:"У Осыпника взгляд спрятан под изломом плиты. На правой лопате я оставил тёмную корку снаружи и светлый скол между зубцами. Слева у зверя остаётся малая клешня.",
 study:"Осыпник в засаде",times:["Покой · 0 с","Взвод · 0,9 с","Удар · 1,4 с"],
 review:"В покое ищите тёмную дугу перед лопатой. На взводе следите за выносом всей руки. С тыла сама клешня закрывает скол, особенно на дальнем плане."},
 F03:{name:"Перевозчик",right:"Мокрый камень",middle:"Серый сланец",rev:"DI-0005@ford01",old:"F03_v01_ink",height:"Крюк 1,17 м · 19 686 треугольников · 3 движения",
 description:"У Перевозчика та же тяжёлая плита. Холодная зелень отличает её от бурой осыпи. Под высоким крюком виден светлый палец на тёмном шарнире.",
 study:"Перевозчик у стока",times:["Готовность · 0 с","Зажим · 0,70 с","Тяга · 1,17 с"],
 review:"Когда крюк повёрнут ребром, его просвет сужается. Ориентируйтесь по высоте серпа и светлому пальцу. Контрольный ремешок виден в фильме и на стенде."}
};
let kind="K01",fieldKind=kind,view="three",left="O",right="G",dist="16",light="day",angled="000",gain=false;
const views={three:"Весь зверь",head:"Морда",palm:"Клешня",pbr:"Сверху",study:"Скульптура",basis:"Рисунок"};
const names=k=>({O:"Исходник",B:"Светлые жилы",E:defs[k].middle,G:defs[k].right});
function activate(id,value){for(const b of $(id).querySelectorAll('button'))b.setAttribute("aria-pressed",b.dataset.v===value)}
function options(){for(let [id,v] of [['pickA',left],['pickB',right]]){
 const sel=$(id);sel.replaceChildren();
 for(const [code,n] of Object.entries(names(kind)))sel.add(new Option(n,code));
 sel.value=v
}}
function tabs(id,fn){$(id).onclick=e=>{if(e.target.dataset.v)fn(e.target.dataset.v)}}
for(const [v,label] of Object.entries(views)){const b=document.createElement('button');b.textContent=label;b.dataset.v=v;$('views').append(b)}
function pair(){
 const d=defs[kind],n=names(kind),fixed=view==="study"||view==="basis";
 activate('species',kind);activate('views',view);
 let a='Gallery/detail/'+kind+left+'-'+view+'.png', b='Gallery/detail/'+kind+right+'-'+view+'.png',ca=n[left],cb=n[right];
 $('note').textContent=d.description;
 if(view==='study'){
   a='Gallery/cycles/'+kind+'-master.png';b='Gallery/cycles/'+kind+'-game.png';
   ca='Мастер · '+(kind==='K01'?'2,58':'2,61')+' млн';cb='Игровая сетка';
   $('note').textContent="У мастера крупные сколы вылеплены на поверхности. На игровой сетке их передаёт карта нормалей. Здесь обе модели в исходной стойке, с картами 4096² и одной камерой Blender.";
 }
 if(view==='basis'){
   a='Gallery/'+kind+'.png'; b='Gallery/detail/'+kind+'G-pbr.png';ca='Рисунок';cb=d.right;
   $('note').textContent="Рисунок задаёт характер и фактуру. В 3D сохранены исходные размеры, стороны клешней и авторские движения. Ракурсы рисунка и модели различаются.";
   $('panes').className="panes side";$('mode').textContent="Наложить";
 }
 for (const [pos,id,img,label] of [['left','rawA',a,ca],['right','rawB',b,cb]]){
    $(pos+'Img').src=img;$(pos+'Img').alt=d.name+' · '+label;$(pos+'Note').textContent=label;$(id).href=img
 }
 for(const s of document.querySelectorAll('.actions label,#swap'))s.style.display=fixed?"none":"";
 $('mode').hidden=view==='basis';$('metrics').textContent=d.height;
 document.querySelector('.line span').textContent=view==='basis'?'Художественный ориентир':'Одна камера в каждой паре';
 $('pickA').value=left;$('pickB').value=right
}
tabs('species',v=>{kind=v;options();pair();fieldKind=v;field()});
tabs('views',v=>{view=v;pair()});
$('mode').onclick=()=>{const over=$('panes').classList.toggle('over');$('panes').classList.toggle('side',!over);$('mode').textContent=over?'Поставить рядом':'Наложить'};
$('wipe').oninput=e=>$('panes').style.setProperty('--split',e.target.value+'%');
$('swap').onclick=()=>{[left,right]=[right,left];pair()};
$('pickA').onchange=e=>{left=e.target.value;pair()};$('pickB').onchange=e=>{right=e.target.value;pair()};
function field(){
 const d=defs[fieldKind], list=$('fieldMatrix');list.replaceChildren();
 activate('fieldSpecies',fieldKind);activate('dist',dist);activate('lights',light);
 $('fieldTitle').textContent=d.study;
 for(let i=0;i<3;i++)for(const r of ['O','G']){
   let fig=document.createElement('figure'),img=new Image,tip=document.createElement('figcaption');
   img.src='Gallery/'+(dist==='02'?'close':'field')+'/'+fieldKind+r+'-'+i+'-'+angled+'-'+light+'-'+dist+'.png';
   tip.textContent=(r==='O'?'До':'После')+'  ·  '+d.times[i];img.alt=d.name+' · '+tip.textContent;
   if(gain||dist==='02')img.className="big";
   const a=document.createElement('a');a.target="_blank";a.href=img.src;a.style.display="contents";a.append(img);fig.append(a,tip);list.append(fig)
 }
 $('gain').hidden=dist==='02';$('gain').textContent=gain?'Исходный размер':'Увеличить';
 $('fieldInfo').textContent=dist==='02'?'Крупный план при поле 2,67 м. Нажмите на кадр, чтобы открыть его в полном размере.':
 'Середина кадра 1920 × 1080. Мерка человека ростом 1,75 м занимает '+(dist==='16'?'78':'35')+' пикселей по высоте. '+(gain?'Фрагменты увеличены.':'На узком экране кадры уменьшаются до ширины столбца.');
 $('fieldText').textContent=d.review
}
tabs('fieldSpecies',v=>{fieldKind=v;field()});tabs('dist',v=>{dist=v;field()});tabs('lights',v=>{light=v;field()});
$('angle').onchange=e=>{angled=e.target.value;field()};$('gain').onclick=()=>{gain=!gain;field()};
const movie=document.querySelector('video');
const sections=[[0,"Осыпник"],[5,"Под плитой"],[8.5,"Шаг и приём"],[12.5,"Зубцы лопаты"],[16.5,"Под осыпью"],[20.5,"Дуга взмаха"],[26.5,"Поле 16 м"],[30.5,"Поле 32 м"],[34.5,"Перевозчик"],[39.5,"Мокрый камень"],[43,"У стока"],[47,"Захват ремня"],[53.4,"Свет факела"],[57.4,"Оба зверя"]];
for(const [t,label] of sections){
 const b=document.createElement('button');const stamp=document.createElement('span');
 stamp.textContent='0:'+String(Math.floor(t)).padStart(2,'0');b.append(stamp,label);
 b.onclick=()=>{movie.currentTime=t;movie.play().catch(()=>{});if(innerWidth<900)movie.scrollIntoView({block:'center'})};
 $('chapters').append(b)
}
movie.ontimeupdate=()=>{const i=sections.filter(x=>x[0]<=movie.currentTime+.01).length-1;
 Array.from($('chapters').children).forEach((b,j)=>b.classList.toggle('current',j===i))};
for(const [code,d] of Object.entries(defs)){
 const card=document.createElement('article'),links=document.createElement('div'),stem='models/'+code+'/';
 links.className='links';card.innerHTML='<h3>'+d.name+'</h3><p>'+d.rev+' &nbsp; / &nbsp; '+d.right+'</p><img loading="lazy" src="Gallery/cycles/'+code+'-game.png" alt="'+d.name+' в Blender">';
 for(const [f,t] of [[code+'G.glb','Игровой GLB'],[code+'-master.blend','Мастер'],[code+'-game.blend','С анимацией'],['2k/albedo.png','Цвет'],['2k/normal.png','Нормали'],['2k/orm.png','ORM'],['feet.json','Опоры'],['motion.json','Путь'],[code==='K01'?'arc.json':'grip.json',code==='K01'?'Взмах':'Ремень']]){
 const a=document.createElement('a');a.href=stem+f;a.textContent=t;a.target="_blank";links.append(a)}
 card.append(links);$('deliverables').append(card)
}
options();pair();field();movie.ontimeupdate();
