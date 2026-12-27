'use strict';
const $=s=>document.querySelector(s);
const people={
 original:['Орк · исходный крой','A','125 × 200','114 × 65','1,76'],
 seat:['Орк · новый крой','Б','220 × 158','176 × 50','3,55'],
 crest:['Орк · широкая боковина','В','223 × 165','176 × 50','3,55'],
 human:['Женщина · образец','Г','130 × 95','119 × 34','3,53']
};
const sets=[
 ['До и после','original','seat','arm','Сравните центральный щиток и длину кожаной основы со стороны локтя.'],
 ['Два кроя','crest','seat','elbow','Справа боковина короче, а ремень проходит ближе к кисти. При сильном сгибе остаётся меньше воздуха под краем.'],
 ['Орк и человек','human','seat','arm','Разные обхваты, близкие пропорции щитков. Оба наруча сняты в одном масштабе.'],
 ['Подтяжка ремней','seat','seat','tension','Слева ремни закреплены жёстко. Справа включена поправка по движению. Передвиньте разделитель через застёжки.']
];
const poses={arm:'На руке',front:'Отдельно',back:'Застёжки',wrist:'Кисть',elbow:'Локоть',tension:'Ремни',profile:'Рука в профиль',flat:'Рука сбоку',left:'Левая рука',turn:'Поворот кистей',inside:'С внутренней стороны',tip:'Кисть на опоре',gear:'Со стороны запястья',high:'Сверху',side:'В профиль',guard:'Стойка',walk:'Ходьба',block:'Блок',step:'Уступ',field16:'Поле 16 м',field32:'Поле 32 м'};
const finishes={'':'Штатная отделка',clay:'Общий материал',old:'Отделка пилота',lod:'Походная сетка',off:'Снять наруч'};
const permitted={clay:'arm profile turn wrist elbow front back side gear',old:'arm front back gear wrist',lod:'arm front back gear wrist',off:'arm wrist elbow'};
const sheets=['arm','front','back','wrist','elbow'],moving=['tension','arm','wrist','elbow'];
const selection=['original','seat'];
let set=0,pose='arm',finish='',overlay=false,swap=false;
const views=[];
function opt(element,id,name){element.add(new Option(name,id))}
function btn(where,name,task){const b=document.createElement('button');b.textContent=name;b.onclick=task;$(where).append(b);return b}
function mark(button,on){button.setAttribute('aria-pressed',String(on))}
for(let i=0;i<2;i++){
 const a=document.createElement('article');
 a.innerHTML='<div class="name"><span class="letter"></span><select></select><span></span></div><a target="_blank"><img class="plate"></a><div class="size"></div>';
 $('#pair').append(a);
 const sel=a.querySelector('select');
 sel.setAttribute('aria-label',i?'Справа':'Слева');
 for(const [key,row] of Object.entries(people))opt(sel,key,row[0]);
 sel.onchange=()=>{selection[i]=sel.value;set=-1;swap=false;redraw()};
 const img=a.querySelector('img'),zoom=a.querySelector('a');
 zoom.onclick=e=>{e.preventDefault();openMedia(img.src,img.alt,false)};
 views.push({sel,img,zoom,mark:a.querySelector('.letter'),info:a.querySelector('.name span:last-child'),size:a.querySelector('.size')});
}
const tabs=sets.map(([text],i)=>btn('#presets',text,()=>preset(i)));
function preset(i){
 set=i;selection[0]=sets[i][1];selection[1]=sets[i][2];pose=sets[i][3];finish='';swap=false;
 overlay=i===3;$('#divider').value=50;redraw()
}
function choose(k){pose=k;redraw()}
const buttons=Object.fromEntries(Object.entries(poses).slice(0,6).map(([k,name])=>[k,btn('#shots',name,()=>choose(k))]));
function divider(){$('#slide').style.setProperty('--cut',$('#divider').value+'%')}
function redraw(){
 const straps=set===3;
 if(straps&&!moving.includes(pose))pose='tension';
 const available=Object.keys(finishes).filter(k=>!k||(!straps&&permitted[k].split(' ').includes(pose)));
 if(!available.includes(finish))finish='';
 const menu=$('#style');menu.replaceChildren();
 for(let k of available)opt(menu,k,finishes[k]);
 menu.value=finish;menu.hidden=available.length===1;
 tabs.forEach((b,j)=>mark(b,j===set));
 for(const [n,b] of Object.entries(buttons)){
   b.hidden=straps?!moving.includes(n):n==='tension';
   mark(b,n===pose)
 }
 const more=$('#more');more.hidden=straps;more.replaceChildren();opt(more,'','Другие виды');
 for(const [k,name] of Object.entries(poses))if(!sheets.includes(k))opt(more,k,name);
 more.value=sheets.includes(pose)?'':pose;
 mark($('#wipe'),overlay);$('#wipe').textContent=overlay?'Рядом':'Наложить';
 $('#slide').hidden=!overlay;$('#bench').classList.toggle('overlay',overlay);
 const wipes=$('#slide').querySelectorAll('img');
 views.forEach((v,i)=>{
    const who=selection[i],p=people[who];
    const rigid=straps&&(i===0)!==swap;
    const desc=straps?(rigid?'Без подтяжки':'С подтяжкой'):p[0];
    const src='frames/'+who+'_'+pose+(rigid?'_static':finish?'_'+finish:'')+'.png';
    v.sel.value=who;v.sel.disabled=straps;
    v.mark.textContent=straps?(rigid?'−':'+'):p[1];
    if(straps){v.sel.selectedOptions[0].textContent=desc}else{v.sel.options[1].textContent=people.seat[0]}
    v.img.src=wipes[i].src=src;v.img.alt=wipes[i].alt=desc+' · '+poses[pose];
    v.zoom.href=src;v.info.textContent=straps?'Уступ':'';
    v.size.innerHTML=['Основа, мм','Щиток, мм','Пропорция'].map((k,j)=>'<div><span>'+k+'</span><b>'+p[2+j]+'</b></div>').join('');
    v.size.hidden=straps;
 });
 $('#spot').textContent=poses[pose];
 let hint=set<0?'Выберите фигуры слева и справа. Нажмите на кадр, чтобы открыть его крупно.':sets[set][4];
 if(swap)hint=hint.replaceAll('Слева','TEMP').replaceAll('Справа','Слева').replaceAll('TEMP','Справа');
 if(finish==='off')hint='Открытое предплечье помогает проверить, что поза и положение камеры сохранились.';
 if(finish==='old')hint='На обеих сторонах применена палитра пилота. У нового кроя видны изменённые швы и крепления.';
 if(pose==='field32'||pose==='field16')hint='Облегчённая сетка на поле камеры. Этот ракурс показывает видимость снаряжения в масштабе фигуры.';
 $('#hint').textContent=hint;
 divider()
}
function openMedia(src,caption,movie){
 const el=document.createElement(movie?'video':'img');el.src=src;
 if(movie){el.controls=true;el.playsInline=true;el.autoplay=true;el.muted=true}else{el.alt=caption}
 $('#legend').textContent=caption;$('#content').replaceChildren(el);$('#media').showModal()
}
$('#style').onchange=e=>{finish=e.target.value;redraw()};
$('#more').onchange=e=>{if(e.target.value)choose(e.target.value)};
$('#swap').onclick=()=>{selection.reverse();swap=!swap;redraw()};
$('#wipe').onclick=()=>{overlay=!overlay;redraw()};
$('#divider').oninput=divider;
$('#film').onclick=()=>openMedia('comparison.mp4','«Гончая» в движении · Godot 4.8',true);
$('#media').onclose=()=>$('#content').replaceChildren();
$('#help').onclick=()=>$('#guide').showModal();
document.querySelectorAll('figure a').forEach(el=>{el.onclick=e=>{e.preventDefault();openMedia(el.href,el.querySelector('img').alt,false)}});
preset(0);
