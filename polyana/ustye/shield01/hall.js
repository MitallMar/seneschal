import {openView,stopView,setAngle,toggleSpin,setSpread} from './turntable.js';
const $=s=>document.querySelector(s), db=window.SHIELDS, cards=db.cards;
const list=Object.keys(cards), actors=['Орк · мужчина','Человек · мужчина','Человек · женщина','Орк · женщина','Сайвэ · мужчина','Сайвэ · женщина'];
const pieces=['orc_m','human_m','human_f','orc_f','saive_m','saive_f'];
let tab='shelf',piece='E12',alt=false,mode='face',holder=0,low=false,blend=false,blind=false,shuffled=[...list],warm=false,exploded=false,spread=28;
const pressed=x=>x?'true':'false';
const flag=(k,txt,s,extra='')=>`<button data-flag="${k}" aria-pressed="${pressed(s)}" ${extra}>${txt}</button>`;
const leaf=(id,k)=>`<a href="../../Library/index.html#${db.versions[id]}">${k||db.versions[id].split('@')[0]} ↗</a>`;
const icon=(k,special=alt)=>k==='E11'?'../Gear26/studio/E11.png':`items/${k}/coat/${special?'special':'steel'}.png`;
function switchTab(to) {
    tab=to;blind=false;shuffled=[...list];
    document.querySelectorAll('#tabs button').forEach(b=>b.setAttribute('aria-pressed',pressed(b.dataset.tab===tab)));
    $('#compare').hidden=tab==='look';$('#studio').hidden=tab!=='look';
    document.querySelectorAll('.lib a').forEach(l=>l.hidden=false);
    if(tab==='look') studio();
    else {stopView();display();}
}
$('#tabs').onclick=e=>{if(e.target.dataset.tab)switchTab(e.target.dataset.tab)};
$('#go').onclick=e=>{e.preventDefault();switchTab('look')};
$('#blind').onclick=()=>{
    blind=!blind;
    if(blind){
        const prev=shuffled.join();
        do {
            for(let i=shuffled.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[shuffled[i],shuffled[j]]=[shuffled[j],shuffled[i]];}
        }while(shuffled.join()===prev);
    }
    display();
};
function display(){
    const worn=tab==='wear',far=tab==='field';
    $('h1').textContent=worn?'На дозорном':far?'На ярусе':'Щиты Устья';
    $('#note').textContent=worn?'Одна поза в Godot 4.8  ·  С молотом и ранцем, без плаща':far?'Кадры 1920 × 1080  ·  Фрагменты без увеличения  ·  Орк с походным снаряжением':mode==='face'?'Четыре щита в одном масштабе  ·  Выберите любой для осмотра':mode==='clay'?'Один материал и одинаковая камера  ·  Вид спереди':'Ракурс со стороны рукояти  ·  Каждый щит крупным планом';
    $('#hint').textContent=blind?'Попробуйте узнать щиты по силуэту.':far?'Нажмите на щит, чтобы открыть полный кадр.':'';
    $('#blind').textContent=blind?'Открыть названия':'Скрыть названия и перемешать';
    $('#go').hidden=blind;
    document.querySelectorAll('.lib a').forEach(l=>l.hidden=blind);
    $('#options').innerHTML=far?flag('torch','Тёплый свет',warm):worn?
       `<select id="body" aria-label="Фигура">${actors.map((s,i)=>`<option value="${i}" ${holder===i?'selected':''}>${s}</option>`).join('')}</select>`+flag('march','Походная сетка',low)+flag('alt','Вторая отделка',alt):
       flag('face','Лицо',mode==='face')+flag('rear','Изнанка',mode==='rear')+flag('clay','Без цвета',mode==='clay')+(mode==='face'?flag('alt','Вторая отделка',alt):'');
    if(worn)$('#body').onchange=e=>{holder=Number(e.target.value);display()};
    $('#rack').innerHTML=shuffled.map((k,i)=>{
        const c=cards[k], f=`frames/${k}_orc_m`;
        const chosen=alt&&k!=='E11';
        let photo=icon(k),cls='studio-icon',bg='',caption=c.w+' × '+c.h+' мм';
        if(worn){photo=`frames/${k}_${pieces[holder]}${low?'_lod':''}${chosen?'_alt':''}.png`;cls='';bg='wearing';caption=(chosen?c.labels[1]:c.labels[0]);}
        else if(mode!=='face'){photo=f+(mode==='rear'?'_back.png':'_matte.png');cls='';bg='flat';}
        const name=blind?'Образец '+(i+1):c.title;
        const image=`<button class="plinth ${bg}" data-open="${k}" aria-label="Осмотреть · ${name}" style="--size:${(c.h/1040*96).toFixed(2)}%"><img class="${cls}" src="${photo}" alt="${name}"></button>`;
        const stub=`<div class="meta"><strong>${blind?'0'+(i+1):k}</strong><span>${blind?'':c.kind}</span></div>`;
        const fields=[16,32].map((n,j)=>{
            const src=`${f}_lod_field${n}${warm?'_sun':''}.png`;
            return `<a class="plinth field" target="_blank" rel="noopener" ${blind?'':'href="'+src+'"'}><img src="${src}" alt="${name} · ${n} м"><span>${n} м</span></a>`;
        }).join('');
        if(far)caption=c.area.join(' / ')+' пикс.';
        return `<article class="card">${far?fields:stub+image}<div class="caption"><h2>${name}</h2><div class="subline">${blind?'Без подписи':`<span>${caption}</span>${leaf(k)}`}</div></div></article>`;
    }).join('');
    document.querySelectorAll('[data-open]').forEach(n=>{n.disabled=blind;n.onclick=()=>{
        piece=n.dataset.open;exploded=false;blend=mode==='clay'&&!worn;const back=!worn&&mode==='rear';
        switchTab('look');if(back)setAngle('rear');
    }});
}
$('#options').onclick=e=>{
    const f=e.target.dataset.flag;if(!f)return;
    if(f==='alt')alt=!alt;else if(f==='march')low=!low;else if(f==='torch')warm=!warm;else mode=f;
    display()
};
function studio(){
    const c=cards[piece],old=piece==='E11',variant=alt&&!old,dir=`items/${piece}/coat/`;
    if(old)exploded=false;
    const model=(exploded?'raw':variant?'special':'steel')+(low?'_lod':'');
    const glb=old?`../Gear26/arms/E11${low?'_lod':''}.glb`:exploded?`items/${piece}/${model}.glb`:dir+model+'.glb';
    $('#rail').innerHTML=list.map((k,i)=>`<button data-choice="${k}" aria-pressed="${pressed(k===piece)}" title="${cards[k].title}"><img alt="" src="${icon(k)}">${k}</button>`).join('');
    $('#info').innerHTML=`<div class="over">${piece}  /  ${c.kind}</div><h2>${c.title}</h2><p>${c.note}</p>
    <div class="block">${flag('detail','Подробно',!low)}${flag('lod','В походе',low)}</div>
    <h3 class="mini">Поверхность</h3>
    <div class="block">${c.labels.map((t,i)=>flag('finish'+i,t,!blend&&!exploded&&variant===Boolean(i))).join('')}${flag('plain','Глина',blend&&!exploded)}${old?'':flag('parts','Sculta',exploded)}</div>
    ${exploded?`<h3 class="mini">Разнести детали</h3><input id="spread" aria-label="Разнести детали" type="range" min="0" max="90" value="${spread}"><div class="dim" id="part">Щёлкните по детали, чтобы увидеть её имя</div>`:''}
    <hr><div class="facts"><div><span>Ширина × высота</span>${c.w} × ${c.h} мм</div><div><span>Наклон рукояти</span>${c.angle}°</div>
    <div><span>Треугольники</span>${c.tris[+low].toLocaleString('ru-RU')}</div>${old?'':`<div><span>Детали Sculta</span>${c.parts[+low]}</div>`}</div>
    <div class="files">${leaf(piece,db.versions[piece])}<a href="${glb}" download>GLB ↓</a>${old?'':`<a href="${dir}edit.blend" download>Blender ↓</a><a href="items/${piece}/recipe.json" target="_blank">Рецепт ↗</a>`}</div>
    <hr><p class="small">Для примерки в движении откройте ярлык «Щиты в Godot» в папке коллекции. Для новой формы — «Конструктор щитов».</p>
    <button id="take">Примерить на фигуре</button>`;
    $('#take').onclick=()=>switchTab('wear');
    if($('#spread'))$('#spread').oninput=e=>{spread=+e.target.value;setSpread(spread)};
    openView(piece,model,blend||exploded,exploded,spread,db.assets[piece][model]);
}
$('#rail').onclick=e=>{const b=e.target.closest('button');if(b){piece=b.dataset.choice;studio()}};
$('#info').onclick=e=>{
    const f=e.target.dataset.flag;if(!f)return;
    if(f==='detail'||f==='lod')low=f==='lod';
    else if(f==='parts'){exploded=true;blend=false;}
    else if(f==='plain'){blend=true;exploded=false;}
    else if(f.startsWith('finish')){blend=exploded=false;alt=f.endsWith('1')}
    studio();
};
for(const id of ['front','rear','side'])$('#'+id).onclick=()=>setAngle(id);
$('#spin').onclick=()=>$('#spin').setAttribute('aria-pressed',pressed(toggleSpin()));
window.addEventListener('keydown',e=>{
    if(e.target.matches('input,select'))return;
    if(e.key==='Escape')switchTab('shelf');
    if(e.key>='1'&&e.key<='4'&&!blind){piece=list[Number(e.key)-1];switchTab('look');}
});
switchTab('shelf');
