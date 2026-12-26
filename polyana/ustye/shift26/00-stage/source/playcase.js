"use strict";
const el=x=>document.getElementById(x);
let s=visit(),camera=0;
const skillNames=["Новичок","Следопыт","Знаток"];
const siteNames=["Пустой отвал","Левая россыпь","Средняя россыпь","Правая россыпь"];
function btn(where,text,enabled,cb){
 const b=document.createElement("button");
 b.textContent=text;
 b.setAttribute("aria-pressed",enabled);
 b.onclick=cb;
 el(where).append(b);return b;
}
function restart(newSite=false) {
 let p=s.place,sign=s.sign;
 if(newSite){
  const u=Math.floor(Math.random()*39);
  const old=10*p+sign;
  const r=u>=old?u+1:u;
  p=Math.floor(r/10);sign=r%10;
 }
 s=visit(p,sign,s.skill);
 camera=0;render();
}
function render(){
 const state=describe(s);
 const key="p"+s.place;
 const frames=POSITIONS[key];
 const type=state[0];
 const next=choices(s);
 const close=s.phase!=="path"&&!!frames[type+"_detail"];
 if(camera===2&&!close)camera=0;
 const scene=type+["","_32","_detail"][camera];
 const where=frames[scene];
 el("shot").src="00-stage/frames/"+FIELD+"/"+key+"_"+scene+".png";
 el("shot").alt="Вид на тропу. "+state[1];
 el("shot").onload=()=>el("photo").classList.add("ready");
 el("status").textContent=({path:"Исследование",bait:"Ваш ход",caught:"Реакция",opening:"Ваш ход",end:"Развязка"})[s.phase];
 el("name").textContent=state[1];el("reason").textContent=state[2];
 el("sight").replaceChildren();
 skillNames.forEach((v,i)=>btn("sight",v,i===s.skill,()=>{s=visit(s.place,s.sign,i);camera=0;render()}));
 el("zoom").replaceChildren();
 ["16 м","32 м","Вблизи"].forEach((v,i)=>{
  if(i<2||close)btn("zoom",v,camera===i,()=>{camera=i;render()});
 });
 el("choices").replaceChildren();
 for(const [id,title,note] of next){
  const b=document.createElement("button");
  b.dataset.choice=id;
  b.innerHTML="<b>"+title+"</b><span>"+note+"</span>";
  b.onclick=()=>{
    s=resolve(s,id);
    if(s.phase==="caught"||s.phase==="bait"||s.phase==="opening"||["flank","finish","wound"].includes(s.result))camera=2;
    if(["escape","clear","detour"].includes(s.result))camera=0;
    render();
  };
  el("choices").append(b);
 }
 if(!next.length){
  const b=document.createElement("button");b.className="again";b.innerHTML="<b>Повторить встречу</b><span>Та же осыпь и тот же след</span>";
  b.onclick=()=>restart(false);el("choices").append(b);
 }
 el("history").textContent=s.history.length?s.history.join("  →  "):"Подход к развилке";
 el("detail").textContent=s.initiative?("Инициатива у "+(s.initiative==="party"?"отряда":"Осыпника")):(s.scouted?"Потрачено деление времени":"Осмотр доступен один раз");
 el("signal").hidden=true;
 if(state[3]==="target"||state[3]==="trace"){
   const exact=state[3]==="target";
   const [x,y]=where[exact?"shield":"track"];
   el("signal").hidden=false;
   el("signal").className=exact?"target":"trace";
   el("signal").style.left=x+"%";el("signal").style.top=y+"%";
   el("signal").style.width=(camera===2?34:camera===1?4:8)*(exact?1:1.75)+"%";
 }
 el("unit").textContent=camera===2?"Крупный план":camera===0?"Человек 78 px":"Человек 35 px";
 el("answer").hidden=s.phase!=="end";
 el("reveal").textContent=s.phase==="end"?siteNames[s.place]+" · след "+s.sign+" из 9 · "+(s.time?"осмотр +1":"без осмотра")+(s.metres?" · обход +8 м":""):"";
 el("info").textContent=s.phase==="end"?"Измените навык и повторите ту же встречу.":"Смена навыка возвращает вас к началу той же встречи.";
}
el("reset").onclick=()=>restart(false);
el("reroll").onclick=()=>restart(true);
render();
