"use strict";
const $=id=>document.getElementById(id);
const families=BOOK.families;
const titles=["I","II","III","IV","V","VI"];
const paintings=new Map();
const modes=[78,35];
const names=["Светлая бумага","Тёмный камень"];
function add(container,kind,text){
 const el=document.createElement(kind);if(text)el.textContent=text;container.append(el);return el
}
function anchor(caption,path){
 const a=add($("links"),"a",caption);a.href=path;a.target="_blank";a.rel="noopener";return a
}
function loadImage(pic){
 if(!paintings.has(pic.src)){
  const im=new Image();im.src=pic.src;paintings.set(pic.src,im)
 }
 return paintings.get(pic.src)
}
function button(container,label,active,cb){
 const b=add($(container),"button");b.type="button";b.setAttribute("aria-pressed",active);
 if(typeof label==="string")b.textContent=label;else label(b);
 b.onclick=cb;return b
}
function choices(id,labels,current,fn){
 $(id).replaceChildren();
 labels.forEach((v,i)=>button(id,v,i===current,()=>{fn(i);for(let n=0;n<$(id).children.length;n++)$(id).children[n].setAttribute("aria-pressed",n===i)}))
}
let focus=0,variant=0,scale=0,ink=0,ground=0,serial=0;
const selected=families.map(f=>f.image);
const all=[BOOK.human,...families.flatMap(g=>g.pics)];
const byCode=code=>families.findIndex(o=>o.id===code);
function setAnimal(index,which=selected[index]){
 if(index<0)return;
 const f=families[index];
 focus=index;
 variant=(which+f.kinds.length)%f.kinds.length;
 selected[index]=variant;
 const kind=f.kinds[variant],pic=f.pics[variant];
 $("figNo").textContent="Лист "+titles[index]+"  ·  "+(variant+1)+" / "+f.kinds.length;
 $("place").textContent=f.home;
 $("portrait").src=pic.src;
 $("zoom").href=pic.src;
 $("portrait").alt=kind[0]+" в изометрии";
 $("trait").textContent=f.name+"  /  "+f.mark;
 $("name").textContent=kind[0];
 $("size").textContent=kind[1];
 $("tell").textContent=kind[2];$("threat").textContent=kind[3];$("answer").textContent=kind[4];
 $("family").textContent=f.name+" в лабиринте";
 $("nature").textContent=f.nature+" "+f.read;
 $("group").textContent=f.group;
 $("links").replaceChildren();
 if(f.id==="M1"&&variant===0)anchor("Сыграть засаду ↗","ambush.html");
 const model=BOOK.roles?.[f.id+"-"+(variant+1)];
 if(model?.movie)anchor("Движение ↗",model.movie);
 if(model?.file)anchor("Модель GLB",model.file);
 anchor("Рисунок PNG",pic.src);anchor("Источники",f.readme);
 for(const [j,b] of Array.from($("familynav").children).entries())b.setAttribute("aria-pressed",index===j);
 choices("variants",f.kinds.map(v=>v[0]),variant,n=>setAnimal(index,n));
 $("prev").onclick=()=>setAnimal(focus,variant-1);
 $("next").onclick=()=>setAnimal(focus,variant+1);
 drawScale()
}
function familyLink(el,f){
 const thumb=add(el,"img");thumb.src=f.pics[f.image].src;thumb.alt="";
 add(el,"span",f.name)
}
function renderRoutes(){
 const journeys=[
 ["upper",[["M2",1,"Развилка","Следы расходятся. Прикрыть замыкающего."],["M1",0,"Сухой отвал","Осмотреть борозду перед работой у камня."],["M3",0,"Соляная арка","Оставить свободным боковой карман."],["M6",0,"Старая жила","Различить пасть и настоящий выход руды."]]],
 ["lower",[["M1",1,"Кромка настила","Убрать длинные ремни на спуске к воде."],["M5",2,"Сухое русло","Пройти одной стороной от петли."],["M4",1,"Открытый зал","Разойтись из-под расширяющейся тени."],["M6",1,"Оборотная сторона жилы","Подойти за прикрытием скального зуба."]]]
 ];
 for(const [row,stops] of journeys)for(const [id,k,place,tip] of stops){
  const n=byCode(id);if(n<0)continue;const f=families[n];
  const b=add($(row),"button");
  const img=add(b,"img");img.loading="lazy";img.src=f.pics[k].src;img.alt="";
  const label=add(b,"div");add(label,"b",place);add(label,"span",f.kinds[k][0]+". "+tip);
  b.onclick=()=>{setAnimal(n,k);$("families").scrollIntoView()}
 }
}
const axis=(height)=>height/(1.75*Math.cos((height===78?49:54)*Math.PI/180));
function measure(p,h){
 const [x,y,z,t]=p.box;
 const factor=p===BOOK.human?h/(t-y):axis(h)*p.canvas/1536;
 return {w:Math.round((z-x)*factor),h:Math.round((t-y)*factor),factor};
}
function drawAnimal(ctx,img,p,cx,baseline,h,flatten=false,night=false){
 const box=p.box,[x,y,z,t]=box,m=measure(p,h);
 const left=Math.round(cx-m.w/2),top=Math.round(baseline-m.h);
 ctx.save();
 ctx.imageSmoothingQuality='high';
 if(flatten)ctx.filter=night?"brightness(0) invert(93%)":"brightness(0)";
 ctx.drawImage(img,x,y,z-x,t-y,left,top,m.w,m.h);
 ctx.restore();
 return [left,top,m.w,m.h];
}
async function drawScale(){
 const sequence=++serial;
 const height=modes[scale],night=!!ground;
 const pics=[BOOK.human,...families.map((f,i)=>f.pics[selected[i]])];
 const words=["Искательница",...families.map((f,i)=>f.kinds[selected[i]][0])];
 const widths=pics.map(p=>Math.max(145,measure(p,height).w+26));
 const images=pics.map(loadImage);await Promise.all(images.map(p=>p.decode()));
 if(sequence!==serial)return;
 const min=widths.reduce((a,b)=>a+b,0),w=Math.max(min,$("measure").clientWidth);
 const space=(w-min)/widths.length;
 const base=Math.max(...pics.map(p=>measure(p,height).h))+24;
 const sheet=$("ruler");sheet.width=w;sheet.height=base+58;
 const ctx=sheet.getContext("2d");
 ctx.fillStyle=night?"#243030":"#ebe1c9";ctx.fillRect(0,0,w,sheet.height);
 ctx.fillStyle=night?"#627271":"#c3b79d";ctx.fillRect(0,base+6,w,1);
 ctx.fillStyle=night?"#fbefd8":"#3e3a32";ctx.font='16px "Segoe UI"';ctx.textAlign='center';
 let x0=0;
 for(const [i,p] of pics.entries()){
   let part=widths[i]+space,where=x0+part/2;
   drawAnimal(ctx,images[i],p,where,base,height,ink===1,night);
   ctx.fillText(words[i],where,base+33,part-10);x0+=part;
 }
 $("measureNote").textContent="Эскизы с общей меркой. Ширина оценена по исходным видам. В строке показана последняя выбранная форма каждого семейства. "+(min>$("measure").clientWidth?"Прокрутите ряд вправо, чтобы сохранить размер.":"")
}
function showBook(){
 families.forEach((f,i)=>button("familynav",b=>familyLink(b,f),!i,()=>setAnimal(i)));
 choices("scales",["16 м · 78 px","32 м · 35 px"],scale,i=>{scale=i;drawScale()});
 choices("inks",["Цвет","Силуэт"],ink,i=>{ink=i;drawScale()});
 choices("grounds",names,ground,i=>{ground=i;drawScale()});
 renderRoutes();setAnimal(0);
 window.addEventListener("resize",drawScale)
}
async function poster(mode){
 document.body.replaceChildren();
 const canvas=add(document.body,"canvas");
 const comparison=mode==="scale";
 const W=comparison?2050:3200,H=comparison?2110:2360;
 canvas.width=W;canvas.height=H;
 canvas.style.display='block';
 const g=canvas.getContext("2d");
 const paper="#f5efdf",ink="#233530",edge="#bcae93",sub="#645844",umber="#8f4628";
 g.fillStyle=paper;g.fillRect(0,0,W,H);
 const print=(s,x,y,pt,font="Georgia",col=ink,weight="400",align="left")=>{
   g.font=weight+" "+pt+"px "+font;g.textAlign=align;g.fillStyle=col;g.fillText(s,x,y)
 };
 const line=(x,y,len)=>{g.fillStyle=edge;g.fillRect(x,y,len,2)};
 const margin=comparison?58:91;
 print("Д О Л Я   И С К А Т Е Л Я     /     I   Я Р У С",margin,comparison?55:80,comparison?18:28,"Segoe UI",umber,"600");
 print(comparison?"Силуэты в масштабе игровой камеры":"Бестиарий Старых озёр",margin,comparison?122:187,comparison?54:91);
 print(comparison?"В каждом ряду человек слева высотой 78 пикселей, справа — 35. Смотреть при масштабе 100%.":"Шесть семейств и девятнадцать боевых форм. Для сравнения размеров откройте лист силуэтов.",margin,comparison?165:252,comparison?24:36,"Segoe UI",sub);
 await Promise.all(all.map(p=>loadImage(p).decode()));
 for(let i=0;i<families.length;i++){
    const f=families[i],n=f.kinds.length;
    if(comparison){
      const base=213+i*315;
      line(margin,base-22,W-2*margin);
      print(titles[i]+"   "+f.name,margin,base+15,24,"Georgia",umber);
      const pics=[BOOK.human,...f.pics];
      for(const [start,h,span] of [[margin,78,1120],[1274,35,702]]){
         let widths=pics.map((p,j)=>Math.max(j===0?78:125,measure(p,h).w+13));
         let left=start;
         const extra=(span-widths.reduce((a,b)=>a+b,0))/pics.length;
         for(const [j,p] of pics.entries()){
            const wide=widths[j]+extra;
            const x=left+wide/2;
            drawAnimal(g,loadImage(p),p,x,base+252,h,true,false);
            print(j?f.kinds[j-1][0]:h+" px",x,base+283,18,"Segoe UI",sub,"400","center");
            left+=wide;
         }
      }
      g.fillStyle=edge;g.fillRect(1224,base+13,1,265);
    }else{
      const width=1466,x=margin+(i%2)*1553,y=316+Math.floor(i/2)*663;
      line(x,y,width);
      print(titles[i]+"    "+f.name,x,y+76,54);
      print(f.home.toUpperCase(),x+width,y+73,24,"Segoe UI",umber,"600","right");
      for(let j=0;j<n;j++){
         const pic=f.pics[j],[l,u,right,down]=pic.box;
         const step=width/n;
         const ratio=Math.min((step-29)/(right-l),350/(down-u));
         const center=x+(j+.5)*step;
         const ww=ratio*(right-l),hh=ratio*(down-u);
         g.save();g.shadowColor="#432f1d28";g.shadowBlur=15;g.shadowOffsetY=12;
         g.drawImage(loadImage(pic),l,u,right-l,down-u,center-ww*.5,y+286-hh*.48,ww,hh);g.restore();
         print(f.kinds[j][0],center,y+533,39,"Georgia",ink,"400","center");
         print(f.kinds[j][1].split(" · ")[0],center,y+576,25,"Segoe UI",sub,"400","center");
      }
    }
 }
 if(!comparison){line(margin,2307,W-margin*2);print("ПОЛЕВОЙ АТЛАС    /    ХУДОЖЕСТВЕННАЯ ПРОБА",margin,2342,20,"Segoe UI",umber,"600");print("26.12.2026",W-margin,2342,21,"Segoe UI",sub,"400","right")}
 canvas.id="finished"
}
const output=new URLSearchParams(location.search).get("sheet");
if(output)poster(output);else showBook();

function openRole(i){
  const items=Object.values(BOOK.roles);
  const a=items[i];
  $("actname").textContent=a.name;
  $("actnote").textContent=a.note;
  const shot=(distance,t)=>"00-stage/frames/"+a.folder+"/"+a.code+"_"+distance+"_"+t+".png";
  const poster="00-stage/frames/"+a.folder+"/"+a.code+"_1.png";
  let scale=0,instant=1;
  function refreshFilm(){
    $("footage").innerHTML=scale===0?'<video src="'+a.movie+'" poster="'+poster+'" muted controls loop playsinline preload="none"></video>':'<a target="_blank" href="'+shot(scale===1?16:32,instant)+'"><img alt="'+a.name+'" src="'+shot(scale===1?16:32,instant)+'"></a>';
    $("actlinks").innerHTML='<a href="'+a.movie+'" target="_blank">Ролик MP4 ↗</a><a href="'+a.file+'" target="_blank">'+(a.code==='M2'?'Архив GLB':'Модель GLB')+'</a><span>'+a.cost+'</span>';
  }
  function changeScale(k){
    scale=k;
    if(scale===0)$("instants").replaceChildren();
    else choices("instants",["Покой","Замах","Приём"],instant,t=>{instant=t;refreshFilm()});
    refreshFilm();
  }
  choices("quality",["Ролик","16 м","32 м"],0,changeScale);
  changeScale(0)
}
if(!output&&BOOK.roles){choices("actors",Object.values(BOOK.roles).map(a=>a.name),0,openRole);openRole(0)}
