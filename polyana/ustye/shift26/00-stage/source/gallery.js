"use strict";
const byId=id=>document.getElementById(id);
function tabs(row,values,selected,onpick){
  row.replaceChildren();
  values.forEach((value,i)=>{
    const b=document.createElement("button");
    b.type="button";
    b.innerHTML=value;
    b.setAttribute("aria-pressed",i===selected);
    b.addEventListener("click",()=>{
      Array.from(row.children).forEach(n=>n.setAttribute("aria-pressed",n===b));
      onpick(i);
    });
    row.append(b);
  });
}
function pauseOthers(e){document.querySelectorAll("video").forEach(v=>{if(v!==e.target)v.pause()})}
document.addEventListener("play",pauseOthers,true);
function a(text,path){return '<a target="_blank" rel="noopener" href="'+path+'">'+text+'</a>'}
const views=["Анфас","Нос влево","Со спины","Нос вправо"];
function show(i){
  const f=ANIMALS[i],hasMovie=!!f.clip;
  byId("entry").innerHTML='<small>'+f.id+' &nbsp; / &nbsp; '+f.name+'</small><h3>'+f.title+'</h3><p>'+f.desc+'</p><p class="note">'+f.note+'</p><div class="measure">'+f.size+(f.cost?" &nbsp; · &nbsp; "+f.cost:"")+'</div><div class="links">'+f.links.map(([t,p])=>a(t,p)).join("")+'</div>';
  function pick(k){
    if(k===4){
      byId("plate").innerHTML='<video playsinline controls muted loop preload="none" poster="'+f.poster+'" src="'+f.clip+'"></video>';
      byId("filehint").innerHTML='<span>Godot 4.8 · 1920 × 1080 · 30 кадров/с</span>'+a("Открыть MP4",f.clip);
    }else{
      const zoom=i===3?1.03:i===0||i===2?1.73:(k%2?1.66:1.55);
      byId("plate").innerHTML='<a href="'+f.pics[k]+'" target="_blank"><img style="--zoom:'+zoom+'" src="'+f.pics[k]+'" alt="'+f.name+' · '+views[k]+'"></a>';
      byId("filehint").innerHTML='<span>PNG · 1536 × 1536</span>'+a("Открыть рисунок",f.pics[k])+(f.pics[k]!==f.sources[k]?a("Версия для объёма",f.sources[k]):"");
    }
  }
  const first=hasMovie?4:1;
  tabs(byId("views"),hasMovie?[...views,"В движении"]:views,first,pick);
  pick(first);
}
tabs(byId("species"),ANIMALS.map(f=>"<span>"+f.id+"</span>"+f.name),0,show);
show(0);
const knobs=[["16 м","32 м"],["0°","90°","180°","270°"],["Походный свет","Нейтральный"],["Шаг","Замах","Удар"]];
const params=[0,0,0,1];
function refresh(){
  const [scale,angle,light,action]=params;
  const path='00-stage/frames/'+MATRIX+'/'+["camp","studio"][light]+'_'+[16,32][scale]+'_'+["000","090","180","270"][angle]+'_'+["walk","coil","strike"][action]+'.png';
  byId("shot").src=byId("raw").href=path;
  byId("scale").textContent=scale?"32 м по вертикали · наклон 54° · мерка человека 35 пикселей. Для Скребка надёжнее ориентироваться по направлению бега.":"16 м по вертикали · наклон 49° · мерка человека 77,5 пикселя. Нажмите на кадр для просмотра в полном разрешении.";
}
knobs.forEach((values,j)=>{
  const div=document.createElement("div");
  div.className="tabs";
  byId("knobs").append(div);
  tabs(div,values,params[j],i=>{params[j]=i;refresh()});
});
refresh();
function panel(j){
  const page=SHEETS[j];
  byId("spread").href=byId("page").src=page.pic;
  byId("page").alt=page.title;
  byId("sheetLinks").innerHTML=a("Лист целиком",page.pic)+(page.alternate?a("Силуэты",page.alternate):"");
  byId("legend").innerHTML=page.legend.split(/\r?\n/).map(x=>{
    if(!x.trim())return "";
    x=x.replace(/\*\*(.+?)\*\*/g,"<strong>$1</strong>").replace(/\[(.+?)\]\(.+?\)/g,"$1");
    return x.startsWith("#")?"<h3>"+x.replace(/^#+ /,"")+"</h3>":"<p>"+x+"</p>";
  }).join("");
}
tabs(byId("sheets"),SHEETS.map(f=>f.title),0,panel);
panel(0);
for(const item of STORIES){
  const div=document.createElement("div");
  div.className="story";
  byId("stories").append(div);
  div.innerHTML="<h3>"+item.title+"</h3><p>"+item.description+'</p><div class="tabs"></div><a target="_blank"><img loading="lazy" alt="'+item.title+'"></a>'+(item.reveal?"<details><summary>Показать различия</summary><p>"+item.reveal+"</p></details>":"");
  const reveal=i=>div.querySelector("a").href=div.querySelector("img").src=item.frames[i][1];
  tabs(div.querySelector(".tabs"),item.frames.map(t=>t[0]),0,reveal);
  reveal(0);
}
