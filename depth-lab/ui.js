import {DAY,HOUR,create,status,month,decision,forecast,rest,recovery,injure,equip,restore,run,workWindow,signs} from "./depth.mjs";
const $=id=>document.getElementById(id);
const fmt=(n,d=2)=>n.toLocaleString("ru-RU",{maximumFractionDigits:d});
const dayText=s=>fmt(s/DAY);
const percent=v=>v<1 && v>.9995?"&lt;100%":v>1 && v<1.0005?"&gt;100%":fmt(v*100,1)+"%";
const set=(id,html)=>{$(id).innerHTML=html;};
const get=id=>$(id).valueAsNumber;
const sec=(value,scale=DAY)=>Math.round(value*scale);
const titles={march:"Переход",camp:"Привал",rush:"Рывок",work:"Добыча"};
const reason={magic:"магическая нагрузка",fatigue:"усталость",time:"лимит времени",wound:"рана"};
const message={work:"Можно остаться ещё на сутки",return:"На полную смену запаса нет",reserve:"Запас на задержку исчерпан",assist:"Обратный путь под угрозой"};
let active,routeRows,selected="base";
for(let k=0;k<16;k++){
  const n=k*10;
  $("strata").innerHTML+='<path d="M'+(118-n)+' 265 243 '+(152-n)+' '+(290+n)+' '+(170-n)+' 346 '+(100-n)+' 460 '+(64-n)+'"/>';
}
function template(name) {
  const p=month();
  if(name==="near"){
    p.down=p.down.slice(0,3);p.work.level=4;p.back=p.back.slice(-3);
  }
  if(name==="extra") p.work.seconds=6*DAY;
  if(name==="heavy") p.work.seconds=9*DAY;
  return {preset:name,target:p.work.level,workDays:p.work.seconds/DAY,delay:24,budget:null,
    skill:50,fieldPct:name==="zero"?0:100,wardPct:20,wardDays:name==="heavy"?4:14,
    aid:"none",wound:name==="wound"?20:0,reliefPct:100,manaDays:4,loop:7,
    down:p.down,back:p.back};
}
function drawRows(){
  let html="";
  for(const key of ["down","back"]){
    const title=key==="down"?"Туда":"Обратно";
    html+='<p><b>'+title+'</b></p><div class="entry"><span>Ярус</span><span>Занятие</span><span>Часы</span></div>';
    routeRows[key].forEach((l,i)=>{
      const label=title+", участок "+(i+1);
      const opts=Object.entries(titles).map(([v,t])=>'<option value="'+v+'" '+(l.activity===v?'selected':'')+'>'+t+'</option>').join("");
      html+='<div class="entry" data-route="'+key+'" data-idx="'+i+'">'+
        '<input type="number" aria-label="'+label+', ярус" min="1" max="15" value="'+l.level+'" required>'+
        '<select aria-label="'+label+', занятие">'+opts+'</select>'+
        '<input type="number" aria-label="'+label+', часы" min="0" max="1440" step="any" value="'+(l.seconds/HOUR)+'" required>'+
        '<button aria-label="Убрать участок '+label+'" data-drop="'+key+','+i+'">×</button></div>';
    });
    html+='<button data-add="'+key+'">+ Участок</button>';
  }
  set("legs",html);
}
function apply(c){
  selected=c.preset;
  routeRows={down:structuredClone(c.down),back:structuredClone(c.back)};
  for(const [id,val] of Object.entries(c)) if(id!=="down" && id!=="back") $(id).value=val??"";
  drawRows();refresh();
}
function readSettings(){
  const c=template(selected);
  if($("controls").querySelector(":invalid")) throw Error("Проверьте выделенные поля. Значение за пределами шкалы или пропущено.");
  for(const el of document.querySelectorAll(".entry[data-route]")){
    const [level,mode,hours]=el.children;
    routeRows[el.dataset.route][+el.dataset.idx]={level:level.valueAsNumber,activity:mode.value,seconds:sec(hours.valueAsNumber,HOUR)};
  }
  for(const key of Object.keys(c)) {
    if(["down","back"].includes(key)) c[key]=structuredClone(routeRows[key]);
    else if(key==="budget" && !$(key).value) c[key]=null;
    else if(["aid","preset"].includes(key)) c[key]=$(key).value;
    else c[key]=get(key);
  }
  return c;
}
function compute(c){
  const s=create({skill:c.skill,wardS:sec(c.wardDays),fieldPct:c.fieldPct,
    wardPct:c.wardPct,manaS:sec(c.manaDays),reliefPct:c.reliefPct});
  if(!c.back.some(l=>l.seconds>0)) throw Error("Для оценки отхода добавьте хотя бы один участок обратной дороги с ненулевым временем.");
  const p={down:c.down,back:c.back,work:{level:c.target,activity:"work",seconds:sec(c.workDays)},delayS:sec(c.delay,HOUR)};
  if(c.budget!==null) p.availableS=sec(c.budget);
  const a=decision(s,p), trip=forecast(s,p,{trace:true});
  const dock=injure(trip.state,sec(c.wound));
  const times=recovery(dock,p,{aid:c.aid,wardS:s.wardS});
  const land=trip.state.time, total=land+Math.max(14*DAY,Math.ceil(times.fullS/DAY)*DAY);
  return {s,p,c,a,trip,dock,times,land,total};
}
function metric(label,value,suffix,hint){
  return '<div><small>'+label+'</small><div class="big">'+value+' <span class="small">'+suffix+'</span></div><small>'+hint+'</small></div>';
}
const fig=(caption,value)=>'<div><small>'+caption+'</small><b>'+value+'</b></div>';
function overview(){
  const {p,c,a,trip,times,land}=active;
  $("shift").max=Math.max(12,c.workDays);$("shift").value=c.workDays;
  const length=ls=>ls.reduce((n,l)=>n+l.seconds,0);
  const down=length(p.down), back=length(p.back);
  const maxLevel=Math.max(p.work.level,...[...p.down,...p.back].filter(l=>l.seconds).map(l=>l.level));
  const skip=[0,...p.down.filter(l=>l.seconds).map(l=>l.level),p.work.level,...p.back.filter(l=>l.seconds).map(l=>l.level),0]
    .some((v,i,arr)=>i>0 && Math.abs(arr[i-1]-v)>1);
  set("summary",'<b>'+dayText(land)+' сут. в пути</b><br>'+dayText(down)+' туда · '+dayText(p.work.seconds)+' у жилы · '+dayText(back)+' обратно'+
    (skip?'<br>Есть скачок между ярусами. Время на пропущенных ярусах равно нулю.':'')+
    (maxLevel>8?'<br>Ниже восьмого действуют пробные ставки перегрузки.':''));
  $("where").textContent="Ярус "+p.work.level+"  ·  Работа "+dayText(p.work.seconds)+" сут.  ·  Запас "+fmt(c.delay)+" ч";
  $("verdict").textContent=message[a.action];
  const risk=a.action==="assist"?a.now.normal:(a.now.ok?a.next:a.now).worst;
  const location=risk.peak.level?" на "+risk.peak.level+"-м ярусе":" при выходе";
  const issue=risk.reason==="time"?"До выхода не хватает "+fmt(-risk.slackS/HOUR)+" ч.":
    "Предел превышен"+location+". Причина — "+reason[risk.reason]+".";
  const delay=c.delay?" и на "+fmt(c.delay)+" ч задержки":"";
  $("why").textContent=({
    work:"Запаса хватит ещё на сутки работы"+delay+". После этого снова оцените дорогу.",
    return:(a.next.normal.ok?"Ещё сутки допустимы только без расчётной задержки. ":"Следующие сутки выводят за предел даже без задержки. ")+issue,
    reserve:"Прямая дорога ещё оставляет запас. При задержке на "+fmt(c.delay)+" ч он исчезает. "+issue,
    assist:"Даже немедленный отход по плану требует пересмотра. "+issue+" Ищите более короткий путь или помощь."
  })[a.action];
  const limit=workWindow(active.s,p);
  $("cutoff").textContent=limit.hours===null?"Даже без добычи запаса на отход нет.":
    (limit.firstRejected===null?"Проверено до "+limit.hours+" ч работы.":"Предел работы у жилы — "+limit.hours+
      " ч. В плане "+fmt(p.work.seconds/HOUR,1)+" ч."+
      (sec(c.workDays)<=limit.hours*HOUR?" В запасе "+fmt(limit.hours-p.work.seconds/HOUR,1)+" ч.":" Сократите работу на "+fmt(p.work.seconds/HOUR-limit.hours,1)+" ч."));
  const top=Math.max(1.15,a.now.worst.peak.load,a.next.worst.peak.load);
  function bar(title,q){
    const v=q.worst;
    return '<div class="'+(q.ok?'':'danger')+'"><div class="split">'+title+'<b>'+percent(v.peak.load)+'</b></div>'+
      '<div class="rail"><span style="width:'+100*v.peak.load/top+'%"></span><i style="left:'+100/top+'%"></i></div>'+
      '<small>'+(v.reason==="time"?"Превышен лимит пути":reason[v.reason]+" · "+(v.peak.level?"ярус "+v.peak.level:"поверхность"))+'</small></div>';
  }
  set("bars",bar("Уйти по плану",a.now)+bar("Ещё сутки работы",a.next));
  $("limit").textContent="Черта — 100% допустимой нагрузки. Учтён худший вариант дороги.";
  set("times",metric("Можно выйти",dayText(times.possibleS),"сут.","Физический минимум")+
    metric("Повтор",times.readyDay??"—",times.readyDay===null?"":"сут.",times.readyDay===null?"Нет дня за 90 суток":"Тот же путь с запасом")+
    metric("Полный отдых",dayText(times.fullS),"сут.","Отравление, усталость и рана"));
  $("duration").textContent=dayText(land)+" сут. под землёй";
  $("injuryKey").hidden=!c.wound;
  set("ledger",fig("Воздействие за поход",fmt(trip.gross)+" сут.")+fig("Вытеснено при подъёме","−"+fmt(trip.relief)+" сут.")+
    fig("Отравление на выходе",fmt(trip.end.poison)+" сут.")+fig("Остаток оберега",fmt(trip.end.wardS/HOUR)+" ч"));
  $("recovery").textContent="До снятия отравления "+dayText(times.poisonS)+" сут., до снятия усталости "+dayText(times.fatigueS)+
    " сут., до заживления раны "+dayText(times.woundS)+" сут. Эти сроки идут одновременно.";
  $("loop").max=Math.max(30,Math.ceil(times.fullS/DAY)+3,c.loop);
}
function repeat(){
  const {c,s,p,dock}=active, days=get("loop");
  c.loop=days;
  const candidate=equip(rest(dock,days*DAY,c.aid),s.wardS);
  const v=status(candidate),q=decision(candidate,p).now;
  const ok=v.possible && q.ok;
  $("loopDay").textContent=fmt(days)+" сут. дома";
  $("repeat").className="note "+(ok?"good":"bad");
  const why=v.wound?"Ещё не зажила рана.":v.fatigue>.75?"Осталась усталость.":"Слишком много отравления.";
  const text=!v.possible?"Выход пока закрыт. "+why:
    q.ok?"Можно повторить маршрут с запасом.":"Выйти можно. Для повторения маршрута мешает "+reason[q.worst.reason]+".";
  set("repeat","<b>"+text+"</b> Остаток отравления "+fmt(v.poison)+" сут., тяга "+fmt(v.pull,1)+" из 100.");
  const other=month();other.down=other.down.slice(0,3);other.back=other.back.slice(-3);other.work.level=4;
  if(p.availableS!==undefined)other.availableS=p.availableS;
  const alt=decision(candidate,other).now;
  const msg=x=>!v.possible?"Выход закрыт":x.ok?"В пределах":"Выше предела";
  set("comparison",fig("Ваш путь · "+msg(q),percent(q.worst.peak.load))+
    fig("Четвёртый · "+msg(alt),percent(alt.worst.peak.load)));

}
function graph(){
  const {trip,dock,land,c,times,total}=active;
  const points=[...trip.points];
  const ticks=new Set([0,total-land,times.poisonS,times.fatigueS,times.woundS,times.fullS,Math.min(dock.manaS,total-land)]);
  for(let i=1;i<72;i++) ticks.add(Math.round((total-land)*i/72));
  for(const t of [...ticks].sort((a,b)=>a-b)) points.push(status(rest(dock,t,c.aid)));
  const W=Math.max(240,$("chart").clientWidth), H=W<460?250:284;
  const right=W-34, left=30, top=28, bottom=H-62;
  const max=Math.ceil(Math.max(13,...points.map(v=>Math.max(v.poison,v.fatigue,v.wound)))/3)*3;
  const x=t=>left+(right-left)*t/total, y=n=>bottom-n*(bottom-top)/max;
  active.x=x;active.offset=left;active.width=right-left;
  const line=(x1,y1,x2,y2,stroke,more="")=>'<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="'+stroke+'" '+more+'/>';
  const label=(x,y,text,align="middle",color="#526964")=>'<text x="'+x+'" y="'+y+'" text-anchor="'+align+'" fill="'+color+'" font-size="11">'+text+'</text>';
  const trace=f=>points.map((v,i)=>(i?"L":"M")+x(v.time)+","+y(f(v))).join(" ");
  let svg='<rect x="'+x(land)+'" y="'+top+'" width="'+(right-x(land))+'" height="'+(bottom-top+32)+'" fill="#edf3ed"/>';
  for(let i=0;i<=4;i++){
    const Y=y(i*max/4);
    svg+=line(left,Y,right,Y,"#dbded3")+label(left-6,Y+4,fmt(i*max/4,1),"end")+label(right+5,Y+4,i*25,"start","#735681");
  }
  svg+=label(left,15,"сут.","start")+label(right,15,"тяга","end","#735681");
  if(right-x(land)>56) svg+=label((x(land)+right)/2,top+14,"Дом");
  const endWork=active.p.down.reduce((n,l)=>n+l.seconds,0)+active.p.work.seconds;
  const startWork=endWork-active.p.work.seconds;
  svg+='<rect x="'+x(startWork)+'" y="'+top+'" width="'+(x(endWork)-x(startWork))+'" height="'+(bottom-top)+'" fill="#deb770" opacity=".14"/>';
  if(x(endWork)-x(startWork)>47)svg+=label((x(startWork)+x(endWork))/2,top+14,"Жила","middle","#96652a");
  svg+='<path fill="#af4322" opacity=".075" d="'+trace(v=>v.poison)+' L'+right+','+bottom+' L'+left+','+bottom+'Z"/>';
  for(const [color,f] of [["#af4322",v=>v.poison],["#086f67",v=>v.fatigue],["#735681",v=>v.pull*max/100],["#936322",v=>v.wound]]){
    if(color==="#936322" && !c.wound)continue;
    svg+='<path fill="none" stroke="'+color+'" stroke-width="2.3" stroke-linejoin="round" d="'+trace(f)+'"/>';
  }
  const depth=Math.max(1,...points.map(v=>v.level));
  for(let i=1;i<points.length;i++){
    const v=points[i-1];
    if(v.level)svg+='<rect x="'+x(v.time)+'" y="'+(bottom+4)+'" width="'+(x(points[i].time)-x(v.time))+'" height="'+(30*v.level/depth)+'" fill="#2b5a56"/>';
  }
  const step=Math.max(1,Math.ceil(total/DAY/(W<470?5:9)));
  for(let n=0;n<total/DAY;n+=step)svg+=label(x(n*DAY),H-8,n);
  svg+=line(x(land),top,x(land),bottom+34,"#536965",'stroke-dasharray="3 4"')+
    line(0,top-5,0,bottom+36,"#172f30",'id="guide" stroke-width="1.5"');
  $("chart").setAttribute("viewBox","0 0 "+W+" "+H);
  set("chart",svg); $("cursor").max=total;
  cursor();
}
function cursor(){
  const {s,dock,p,land,c,x}=active;
  const t=get("cursor");
  let state;
  if(t>=land) state=rest(dock,t-land,c.aid);
  else {
    let n=t;const legs=[];
    for(const l of [...p.down,p.work,...p.back]){
      legs.push({...l,seconds:Math.min(n,l.seconds)});
      n-=legs.at(-1).seconds;if(!n)break;
    }
    state=run(s,legs).state;
  }
  const v=status(state), seen=signs(state);
  const sign={changed:"Проступают чужие правила. ",tremor:"Дрожат пальцы. ",taste:"Изменился вкус. ",none:""};
  $("guide").setAttribute("transform","translate("+x(t)+" 0)");
  set("live",'<div class="split"><strong>Прошло '+dayText(t)+' сут. · '+(v.level?"ярус "+v.level:"поверхность")+
    '</strong><small>Привыкание '+v.tier+' / 10</small></div>'+
    fig("Отравление",fmt(v.poison)+" сут.")+fig("Усталость",fmt(v.fatigue)+" сут.")+
    fig("Тяга",fmt(v.pull,1)+" / 100")+fig("Рана",fmt(v.wound)+" сут."));
  $("explain").textContent=sign[seen.magic]+(v.wound?"Рана удерживает дома. ":v.level?"Воздействие продолжается. ":v.clear?"Острые последствия прошли. ":v.possible?"По силам выйти. Нужно оценить цель. ":"Сил для выхода пока мало. ")+
    (seen.pull==="insistent"?"Не терпится спуститься снова. ":seen.pull==="noticeable"?"Тянет обратно. ":"")+(v.wear?"Долгий след добавляет "+fmt(v.wear)+" сут. к нагрузке. ":"")+
    "Оберега осталось на "+fmt(v.wardS/HOUR,1)+" ч.";
}
function error(text){
  $("problem").textContent=text;
  $("mainContent").setAttribute("aria-busy",String(!!text));
  $("save").disabled=!!text;
}
function refresh(){
  try{
    active=compute(readSettings());
    error("");overview();repeat();
    $("cursor").max=active.total;$("cursor").value=active.land;
    graph();
  }catch(e){error(e.message);}
}
$("controls").oninput=e=>{
  if(e.target.id==="preset") {apply(template(e.target.value));return;}
  if(e.target.id==="shift")$("workDays").value=e.target.value;
  refresh();
};
$("legs").onclick=e=>{
  const {add,drop}=e.target.dataset;
  if(!add && !drop)return;
  if(add){
    if(routeRows[add].length>=32){error("До 32 участков в каждом направлении.");return;}
    routeRows[add].push({level:1,seconds:DAY,activity:"march"});
  } else{
    const [key,i]=drop.split(",");routeRows[key].splice(+i,1);
  }
  drawRows();refresh();
};
$("go").onclick=()=>{$("route").open=true;$("controls").scrollIntoView();$("target").focus({preventScroll:true});};
$("reset").onclick=()=>apply(template("base"));
$("loop").oninput=repeat;
$("cursor").oninput=cursor;
function locate(e){
  const {offset,width,total}=active;
  $("cursor").value=Math.round(total*(e.clientX-$("chart").getBoundingClientRect().left-offset)/width);
  cursor();
}
$("chart").onpointerdown=locate;
$("chart").onpointermove=e=>{if(e.buttons===1) locate(e);};
window.addEventListener("resize",()=>{if(active)graph();});
$("save").onclick=()=>{
  const text=JSON.stringify({settings:active.c,dock:active.dock},null,2);
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([text],{type:"application/json"}));
  a.download="depth-05.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
$("load").onclick=()=>$("file").click();
$("file").onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{
    if(file.size>100000) throw Error();
    const raw=JSON.parse(await file.text()), c=raw.settings;
    const exact=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
    if(!exact(Object.keys(c).sort(),Object.keys(template("base")).sort()))throw Error();
    if(![...$("preset").options].some(o=>o.value===c.preset))throw Error();
    for(const k of Object.keys(c)){
      if(k==="back" || k==="down"){
        if(!Array.isArray(c[k]) || c[k].length>32 || c[k].some(l=>!Number.isInteger(l.seconds) ||
          l.seconds<0 || l.seconds>1440*HOUR || !Number.isInteger(l.level) || !Object.hasOwn(titles,l.activity) ||
          typeof l.activity!=="string"))throw Error();
      }else if(!["preset","aid"].includes(k) && !(k==="budget" && c[k]===null)){
        if(!Number.isFinite(c[k]) || c[k]<0 || (k!=="loop" && c[k]>+$(k).max) || (k==="loop" && !Number.isInteger(c[k])))throw Error();
      }
    }
    const a=compute(c);
    if(!exact(a.dock,restore(raw.dock)) || c.loop>Math.max(30,Math.ceil(a.times.fullS/DAY)+3))throw Error();
    $("loop").max=Math.max(30,c.loop);apply(c);
  }catch{error("Сохранение не прошло сверку. Исходный расчёт сохранён. Измените поле или откройте другой файл.");}
  e.target.value="";
};
apply(template("base"));
