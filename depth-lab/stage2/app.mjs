import * as B from "./body.mjs";
import * as P from "./plans.mjs";
import * as C from "./career.mjs";
import * as R from "./rescue.mjs";
import * as T from "./trials.mjs";
import {cave,chart} from "./illustration.mjs";
// The builder embeds compact ensemble statistics, never other people's saves.
const measured=__MEASURED__;
const {D,H,inspect,need,round}=B;
const $=id=>document.getElementById(id);
const fmt=(n,d=1)=>n==null?"—":n.toLocaleString("ru-RU",{maximumFractionDigits:d});
const pct=x=>fmt(100*x)+"%";
const asDay=s=>s==null?"—":fmt(s/D,2)+" сут.";
const tone=x=>x>1?"danger":x>.93?"warning":"good";
const mobile=()=>window.innerWidth<590;
const tabs={council:"Совет капитана",rescue:"Просьба Дары",care:"Жизнь дома",depth:"След глубины",career:"Биографии"};
const names={dara:"Дара",gart:"Раненый",scout:"Связной",left:"Спасатель I",right:"Спасатель II"};
const drives={memory:"Два срока привыкания",off:"Тяга без влияния",legacy:"Тяга первой версии"};
const stopped={missing:"Нет связи",family:"Перерыв ради семьи",age:"Возраст",secure:"Накопления",
  overload:"Слишком частый риск",sleep:"Нарушенный сон","other-trade":"Смена занятия"};
const motives={debt:"Срок платежа",expenses:"Расходы",pull:"Тяга",invitation:"Приглашение",rest:"Остаться дома"};
const walk={walk:"Идёт сам",slow:"Медленный шаг",assisted:"Нужна опора",carry:"Нужны носилки",
  critical:"Критическое состояние",dead:"Погиб",disabled:"Утрачена подвижность"};
const labels={recover:"Обратимые",lasting:"Стойкие на год",permanent:"Необратимые",disability:"Инвалидность",fatal:"Возможна гибель"};
const phases={mine:"У жилы",dock:"После выхода",rest:"После отдыха",retired:"На покое",return:"Снова в деле",training:"Обучение"};
const choices={wait:"Подождать",short:"Идти на четвёртый",replace:"Взять замену",risk:"Идти на восьмой"};
const caseLabel={help:"Помочь",decline:"Отказать",ignore:"Не отвечать"};
const diagnoses={task:"Не сможет выполнить задачу",time:"Не хватит времени",rest:"Сначала отдохнуть",go:"Путь допустим",wait:"Отложить выход",uncertain:"Запаса может не хватить"};
const results={evacuated:"Группа вышла",unreached:"Встречи не было",blocked:"Движение остановилось",loss:"Потеря в отряде"};
const problem={magic:"Магическая нагрузка",fatigue:"Усталость",wound:"Рана",hands:"Не хватает носильщиков",critical:"Не выдержит переноски",
  "no-walk":"Нельзя идти с этой раной","no-contact":"Помощи нет к концу наблюдения",escort:"Нужен сопровождающий",
  death:"Гибель в эксперименте",casualty:"Пострадал сопровождающий",disability:"Потеря подвижности"};
const sampleNames={worker:"Тим",pro:"Гарт",debtor:"Дан",hunter:"Ирма",veteran:"Ольда",bound:"Яр",retired:"Рей"};
const light={none:"Отдых",light:"Лёгкое дело",heavy:"Тяжёлая работа"};
const aid={none:"Без помощи",temple:"Храм",healer:"Целитель",medicine:"Мази и травы",elixir:"Зелье"};
const defaults={
  tab:"council",truth:false,days:6,prior:24,delay:24,stockDays:14,escort:true,policy:"memory",finance:"normal",choice:"",compare:false,
  path:"detour",arrival:24,missed:false,pass:72,bandage:true,drop:true,split:false,carry:true,ambush:false,
  hands:2,woundDays:16,self:false,reply:"",clock:30,
  bed:"room",food:"normal",family:false,grant:false,care:"none",job:"none",wound:0,fee:0,wage:2,cash:44,bill:21,daily:3,due:10,mana:4,
  view:"course",age:24,folk:"human",native:true,fitness:50,resistance:50,talent:50,sensitivity:100,
  stage:6,episode:"recover",dose:16,kind:"retired",seed:3417,horizon:"50",drive:"memory",year:9,review:"log"
};
const enums={
  tab:tabs,policy:drives,choice:{"":"",...choices},finance:{normal:"Запас на дом",debt:"Платёж по долгу",bills:"Нечем платить за постой"},
  path:{detour:"Обход · 12,5 суток",quick:"Короткий · 6,75 суток"},reply:{"":"",...caseLabel},
  bed:{room:"Своя комната",house:"Свой дом",bunk:"Ночлежка"},food:{normal:"Обычное",poor:"Скудное",rich:"Усиленное"},
  care:aid,job:light,view:{course:"Походы и перерыв",person:"Сравнить людей",severe:"Превышение"},
  folk:{human:"Человек",orc:"Орк",issar:"Иссар"},episode:labels,drive:drives,
  kind:Object.fromEntries(Object.entries(C.jobs).map(([k,j])=>[k,j.name])),horizon:{"30":"30 лет","40":"40 лет","50":"50 лет"},
  review:{log:"История",statistics:"Все серии"}
};
const bounds={days:[0,28],prior:[0,50],delay:[0,96],stockDays:[0,21],arrival:[1,160],pass:[0,96],
  hands:[1,2],woundDays:[0,30],clock:[0,730],wound:[0,30],fee:[0,500],wage:[0,50],cash:[0,3000],bill:[0,3000],daily:[0,50],
  due:[1,30],mana:[0,4],age:[18,72],fitness:[0,100],resistance:[0,100],talent:[0,100],sensitivity:[0,200],
  stage:[1,100],dose:[1,25],seed:[0,2147483647],year:[1,50]};
const groups={
  council:"days prior delay stockDays escort policy finance choice compare",
  rescue:"path arrival missed pass bandage drop split hands carry ambush woundDays self reply clock",
  care:"bed food family grant care job wound fee wage cash bill daily due mana",
  depth:"view age folk native fitness resistance talent sensitivity stage episode dose",
  career:"kind seed horizon drive year review"
};
let cfg={...defaults}, imported=null, currentLife=null;
function checkConfig(c){
  B.fields(c,Object.keys(defaults));
  for(const [k,v] of Object.entries(defaults)){
    need(typeof c[k]===typeof v,k);
    if(enums[k])need(Object.hasOwn(enums[k],c[k]),k);
    if(bounds[k])B.count(c[k],bounds[k][1],bounds[k][0]);
  }
  return c;
}
function resetGroup(group){
  for(const key of groups[group].split(" "))cfg[key]=defaults[key];
  if(group==="care")imported=null;
}
const num=(k,t)=>`<label class="control">${t}<input required type="number" id="${k}" min="${bounds[k][0]}" max="${bounds[k][1]}" value="${cfg[k]}"></label>`;
const range=(k,t,unit="")=>`<label class="control"><span class="spread">${t}<output id="out-${k}">${cfg[k]}${unit}</output></span><input aria-label="${t}" type="range" id="${k}" data-unit="${unit}" min="${bounds[k][0]}" max="${bounds[k][1]}" value="${cfg[k]}"></label>`;
const checkbox=(k,t)=>`<label class="control"><input type="checkbox" id="${k}" ${cfg[k]?"checked":""}>${t}</label>`;
const select=(k,t)=>`<label class="control">${t}<select id="${k}">${Object.entries(enums[k]).map(([id,name])=>'<option value="'+id+'" '+(cfg[k]===id?"selected":"")+'>'+name+'</option>').join("")}</select></label>`;
const switches=k=>`<div class="switch">${Object.entries(enums[k]).map(([id,t])=>'<button data-switch="'+k+'" data-value="'+id+'" aria-pressed="'+(cfg[k]===id)+'">'+t+'</button>').join("")}</div>`;
const grid=(a,b)=>'<div class="twos">'+a+b+'</div>';
const group=(legend,body)=>'<fieldset><legend>'+legend+'</legend>'+body+'</fieldset>';
const hint=t=>'<p class="settings-note">'+t+'</p>';
const tip=t=>'<p class="small">'+t+'</p>';
const inset=(t,c="")=>'<div class="banner '+c+'">'+t+'</div>';
const badge=(t,c="")=>'<span class="badge '+c+'">'+t+'</span>';
const spread=(a,b)=>'<div class="spread">'+a+b+'</div>';
const heading=(t,r="")=>spread('<h3>'+t+'</h3>',r);
const info=(t,body,open=false)=>'<details '+(open?'open':'')+'><summary>'+t+'</summary>'+body+'</details>';
const section=(body,cl="")=>'<section class="'+cl+'">'+body+'</section>';
const metrics=arr=>'<div class="stats">'+arr.map(([k,v])=>'<div><small>'+k+'</small><div class="large">'+v+'</div></div>').join("")+'</div>';
const table=(cols,rows,sel=-1)=>'<div class="tablewrap" tabindex="0"><table><thead><tr>'+cols.map(t=>'<th scope="col">'+t+'</th>').join("")+'</tr></thead><tbody>'+
  rows.map((row,i)=>'<tr class="'+(sel===i?'chosen':'')+'">'+row.map(t=>'<td>'+t+'</td>').join("")+'</tr>').join("")+'</tbody></table></div>';
const hero=(k,t,p,scene="fork")=>section(cave(scene)+'<div class="copy"><div class="overline">'+k+'</div><h2>'+t+'</h2>'+p+'</div>',"hero");
const smallButton=(cmd,text)=>'<button class="tiny" data-cmd="'+cmd+'">'+text+'</button>';
const presets=pairs=>'<div class="row">'+pairs.map(([cmd,t])=>smallButton(cmd,t)).join("")+'</div>';
function controls(title,body){return heading(title,smallButton("reset","Сбросить"))+body;}
function pick(key,t,desc,active=false,danger=false,disabled=false){
  return `<button data-choice="${key}" aria-pressed="${active}" class="${danger?"risk":""}" ${disabled?"disabled":""}><b>${t}</b><small>${desc}</small></button>`;
}
const choicesBox=(s,c="")=>'<div class="choice-grid '+c+'">'+s+'</div>';
const kv=(line,name,color)=>({line,name,color});
const colours=["#087168","#b44d29","#785789","#96702d"];
const yes=x=>x?"Да":"Нет";
const fmtPoint=v=>v.dead?"Погиб":fmt(v.poison,2)+" сут.";
const moves=({walk:mode})=>walk[mode];
function councilControls(){
  return controls("Условия выхода",
    group("Перед приказом",range("days","Отдых к завтрашнему дню"," сут.")+range("prior","Прежних походов")+range("stockDays","Оберег с шестого"," сут.")+
      checkbox("escort","Товарищ подставит плечо"))+
    group("Мотивы Гарта",select("policy","Влияние тяги")+select("finance","Как идут дела дома"))+
    group("Что случится в пути",range("delay","Фактическая задержка"," ч")+
      hint("Врач закладывает 24 ч у жилы. Для проверки неожиданности задайте больше. Гарт и лекарь этого ещё не знают."))+
    group("Для сравнения",presets([["rookie","Первый поход"],["alone","Без опоры"],["delay","Три дня задержки"]]))+
    info("О контрольной дороге","<p>К восьмому ведут 11 суток пути, пять дней у жилы, 14 суток на обратную дорогу. К четвёртому — 3, 5 и 6 суток. Отравление накапливается в обе стороны. Выше часть следа вытесняется.</p>"));
}
let cacheG;
function captainInput(){
  if(!cacheG || cacheG.n!==cfg.prior)cacheG={n:cfg.prior,dock:P.gart({history:cfg.prior})};
  const quote=cfg.finance==="debt"?{cash:30,obligation:80,dueInS:5*D}:cfg.finance==="bills"?{cash:1}:{};
  const options={days:cfg.days,delayS:cfg.delay*H,wardS:cfg.stockDays*D,drive:cfg.policy,quote,escort:cfg.escort};
  const tomorrow=B.provision(B.home(cacheG.dock,cfg.days*D),{wardS:options.wardS});
  return {dock:cacheG.dock,options,tomorrow,view:P.brief(tomorrow,{intent:{drive:cfg.policy,quote}})};
}
function prognosis(name,op){
  const tone=op.advice==="go"?"good":op.advice==="uncertain"?"warning":"danger";
  const [a,b]=op.range??[0,0], max=Math.max(130,b);
  return '<div class="gauge '+tone+'">'+spread('<b>'+name+'</b>','<strong>'+(op.range?a+"–"+b+"%":"—")+'</strong>')+
    '<div class="rail"><span style="width:'+100*b/max+'%"></span><i style="left:'+10000/max+'%"></i></div>'+
    '<div class="verbal">'+diagnoses[op.advice]+'</div></div>';
}
function traces(v){
  return '<div class="observations"><span>'+walk[v.walking]+'</span><span>'+
    ({lost:"Нет связи",shake:"Дрожат пальцы",taste:"Пища кажется чужой",changed:"Меняется тело",none:"Дрожи нет"})[v.sign]+
    '</span><span>'+({short:"Сон короткий",quiet:"Спит спокойно",broken:"Сон прерывистый"})[v.sleep]+'</span></div>';
}
function captainResult(q){
  if(q.blocked)return section(heading("Приказ отложен")+inset(q.blocked==="not-fit"?
    "Гарт пока не может выйти. Желание вернуться не отменяет физического ограничения. Попробуйте дать ему время или взять замену.":
    "За 60 дней не нашлось даты с достаточным запасом. Сократите путь или увеличьте защиту.","danger"));
  const v=inspect(q.actual.state), a=q.actual;
  const title=!a.returned?"Отряд остановился на "+v.level+"-м":a.interrupted?"Добычу прервали":"Отряд вернулся";
  const observed=!a.returned?"Без помощи дальше не пройти. Оставшееся время дороги и восстановление дома не начислены.":
    v.pending?"По дороге "+(q.choice==="replace"?"сменщику":"Гарту")+" стало хуже. Через двое суток дома возвращаются слабость и дрожь. Лекарь задерживает следующий выход.":
      a.peak>1?"Запас в пути исчерпан. Удалось дойти без запоздалого ухудшения.":"Смена закончена. Тяжёлого ухудшения в пути не было.";
  const sub=q.choice==="replace"?" Гарт остаётся дома, в походе участвует свежий искатель.":"";
  const hours=Math.round(a.minedS/H);
  const statement=section(heading(title,badge(choices[q.choice],a.returned?"good":"danger"))+
    inset(observed+sub,!a.returned?"danger":a.peak>1?"warning":"good")+
    metrics([["Дней до выхода",q.departureDay],["В дороге",asDay(a.elapsedS)],["У жилы",hours+" ч"],
      ["Состояние",a.returned?walk[v.mobility]:"Нет связи"]])+
    (cfg.truth?metrics([["Пик прогноза",pct(q.expected.load)],["Пик в пути",pct(a.peak)],["Отравление",fmtPoint(v)],
      ["Ухудшение через 48 ч",v.pending?fmt(v.pending,2)+" сут.":"Нет"]]):"")+
    '<div class="row" style="margin-top:13px">'+smallButton("compare",cfg.compare?"Скрыть сравнение":"Сравнить четыре приказа")+smallButton("unchoose","Изменить решение")+'</div>');
  const examine=(a.returned?smallButton("home-return",q.choice==="replace"?"Сменщик после похода":"Гарт после похода"):"")+
    (q.choice==="replace"?smallButton("home-gart","Гарт за время подмены"):"");
  return statement+(examine?section(heading("Продолжить на поверхности")+'<div class="row">'+examine+'</div>'+
    tip("Переносит состояние в «Жизнь дома». Сохраняются рана, усталость, защита и возможное позднее ухудшение.")):"");
}
function council(){
  const {dock,options,tomorrow,view}=captainInput();
  const v=inspect(tomorrow), player=P.desire(tomorrow,{drive:cfg.policy,quote:options.quote});
  const header=hero("Книга отряда · После восьмого","Брать ли Гарта на восьмой?",'<blockquote>«'+view.words+'»</blockquote>'+
    '<span class="byline">Походов у Гарта — '+(cfg.prior+1)+'</span>');
  const doctor=section(heading("Заключение лекаря",badge("Завтра · "+cfg.days+" сут. отдыха"))+traces(view.signs)+
    '<div class="gauges">'+prognosis("Четвёртый ярус",view.short)+prognosis("Восьмой ярус",view.target)+'</div>'+
    tip("Черта — предел нагрузки. Лекарь учитывает обратную дорогу и сутки задержки. Полоса доходит до верхней границы оценки."));
  const cmd=section(heading("Приказ капитана")+
    choicesBox(Object.entries(choices).map(([k,t],i)=>pick(k,t,[
      "Дождаться запаса для восьмого","Сменить цель, сохранить состав",
      "Оставить Гарта дома","С Гартом завтра, если хватит сил"][i],cfg.choice===k,k==="risk")).join("")));
  let out=header+doctor+cmd;
  if(cfg.choice){
    const selected=P.captain(dock,{...options,choice:cfg.choice});
    out+=captainResult(selected);
    if(cfg.compare && !selected.blocked){
      const rows=Object.keys(choices).map(k=>{
        const q=P.captain(dock,{...options,choice:k});
        if(q.blocked)return [choices[k],"—","—","Отложен","—"];
        const v=inspect(q.actual.state);
        return [choices[k],q.departureDay,asDay(q.actual.elapsedS),!q.actual.returned?"Остановка":v.pending?"Ухудшение":"Вернулись",
          q.rest?asDay(q.rest.clearS):"—"];
      });
      out+=section(heading("Если приказать иначе")+table(["Действие","День выхода","Поход","Исход","Отдых участника"],rows,Object.keys(choices).indexOf(cfg.choice))+
        tip("При замене срок указан для подменного искателя. Показаны разные ветви одной ситуации с одинаковой задержкой."));
    }
  }
  if(cfg.truth){
    const full=forecastValue(tomorrow,P.route()), near=forecastValue(tomorrow,P.route(4));
    out+=section('<div class="kicker">Скрытые данные</div>'+heading("Наутро перед выходом",badge(motives[player.reason]))+
      metrics([["Отравление",fmtPoint(v)],["Тяга из 100",fmt(v.pull)],["Желание идти",yes(player.wants)],["Может выйти",yes(v.possible)]])+
      metrics([["Пик до IV",near],["Пик до VIII",full],["Привыкание",v.adapt+" / 10"],["Нарушение сна",fmt(v.poorSleep)+" / 100"]])+
      tip("Желание спутника и возможность выйти проверяются отдельно. Физический допуск требует зажившей раны и достаточно малого остатка. Лекарь видит округлённый диапазон.")+
      info("Слепая проверка решения",'<p>Из 594 сочетаний 396 допускали выход. Капитан, которому доступны только слова, признаки и оценка, выбрал восьмой в 148 случаях, четвёртый в 248. В пределах прогноза превышений не было. Он пропустил 14 допустимых походов на восьмой. Когда вместо суток пришлось ждать трое, все 148 дальних маршрутов превысили предел. Это проверка правила на расчётных примерах.</p>'),"research");
  }
  return out;
}
function forecastValue(a,p){return pct(P.forecast(a,p).load);}

function rescueControls(){
  return controls("Развилка на восьмом",
    group("При встрече",range("arrival","Помощь после приказа"," ч")+checkbox("missed","Помощь не пришла")+
      select("path","Путь эвакуации")+range("hands","Спасателей")+checkbox("split","Отправить одного вперёд")+
      checkbox("ambush","На коротком пути есть угроза"))+
    group("Решения Дары",range("pass","Передано из 96 ч защиты"," ч")+range("woundDays","Срок заживления"," сут.")+
      checkbox("bandage","Потратить 2 ч на помощь")+checkbox("carry","Использовать носилки")+
      checkbox("drop","Оставить груз")+checkbox("self","Уходить самим через 12 ч без встречи"))+
    hint("Связной уже ушёл. Эти условия задают разные варианты истории. До встречи капитан не знает, как поступила Дара.")+
    group("Сравнить",presets([["slow","Опоздание"],["nohands","С грузом"],["fork","Разведка"],["refusal","Без ответа"]])));
}
function rescueOptions(){
  const {path,bandage,carry,drop,split,self,ambush,woundDays}=cfg;
  return {path,bandage,carry,drop,split,self,ambush,woundDays,helpers:cfg.hands,transferH:cfg.pass};
}
function runDara(choice=cfg.reply||"help"){
  return R.rescue(R.request,R.order(R.request,choice,cfg.missed?null:cfg.arrival),rescueOptions());
}
const rescueH=t=>fmt(t/H,1)+" ч";
let cachedLimit;
function rescueLimit(options){
  const key=JSON.stringify(options);
  if(cachedLimit?.key!==key)cachedLimit={key,h:R.windowHours(R.request,options)};
  return cachedLimit.h;
}
function wardTable(){
  const rows=measured.wards;
  const best=rows.reduce((a,b)=>a.at24.max<=b.at24.max?a:b);
  const minGift=rows.find(x=>x.at24.withinReserve).transferH;
  const lateGift=rows.findLast(x=>x.last>=96).transferH;
  const selected=new Set([0,24,48,72,84,96,best.transferH,minGift,lateGift]);
  return info("Что даёт последний оберег",
    tip("Контрольный обход с двумя носильщиками, без груза и с раной на 16 суток. Проверены все 97 способов делить 96 часов защиты. Это отдельное сравнение с исходными условиями.")+
    table(["Отдано, ч","Без превышения","Смогут уйти","Пик Дары","Пик раненого"],
      rows.filter(x=>selected.has(x.transferH)).map(x=>[x.transferH,x.lastSafe+" ч",x.last+" ч",pct(x.at24.dara),pct(x.at24.gart)]))+
    tip("Оба срока от приказа до встречи. Пики для прибытия через сутки. Меньший риск для пары даёт передача "+best.transferH+" ч.")+
    inset("При встрече через сутки нужно передать хотя бы "+minGift+" ч, чтобы оба остались в пределах нагрузки. Если помощь задержится до 96 ч, отдать можно максимум "+lateGift+" ч, иначе Дара не сможет уйти."));
}
function rescue(){
  const e=R.request, t=cfg.clock*H;
  const r=runDara(), has=!!cfg.reply && t>=r.decision.decided_at_s, delivered=t>=e.delivered_at_s;
  const reported=has && r.report_at_s!==null && t>=r.report_at_s;
  const infoNow=R.information(r,t);
  const title=!delivered?t<e.due_at_s?"Ждём отряд Дары":"Дара не вернулась в срок":"Просьба о помощи";
  let out=hero("Развилка · Необязательная встреча",title,
    delivered?'<blockquote>«'+e.report+'»</blockquote><span class="byline">Связной Дары · Видел её на 25-м часу, дошёл на 30-м</span>':
      '<p>Бывшая наставница героя должна вернуться к исходу первых суток. Пока вестей нет.</p>',"rescue");
  out+=section(heading("Что известно капитану",badge("С начала "+cfg.clock+" ч"))+
    range("clock","Время наблюдения"," ч")+
    '<div class="row" style="margin-top:10px">'+smallButton("overdue","Срок · 24 ч")+smallButton("news","Весть · 30 ч")+
    (cfg.reply?smallButton("contact","Решение · 31 ч")+smallButton("outcome","Позднее"):"")+'</div>'+
    inset(!delivered?"О самой развилке сведений ещё нет.":!has?"Последнее известное место — развилка восьмого яруса. Весть шла пять часов. В каком состоянии люди сейчас, неизвестно.":
      reported?"Возвращение подтверждено. Раненый на поверхности.":infoNow.advance?"Передовой дошёл. Он видел группу на развилке, но исход ему неизвестен.":
      "Приказ отдан. Возвращение пока не подтверждено.",reported?"good":"warning")+
    (delivered?tip("Решение передаётся на 31-м часу. По расчёту отряду помощи нужен ещё день. В лагере усталость спадёт, но отравление продолжит расти. Для носилок нужны двое со свободными руками. Отсутствие вестей само по себе не доказывает гибель."):""));
  if(!delivered)return out;
  out+=section(heading("Ответ отряду Дары")+
    choicesBox(Object.entries(caseLabel).map(([k,t],i)=>pick(k,t,["Выслать людей","Сообщить об отказе","Оставить без ответа"][i],cfg.reply===k,k==="ignore")).join(""),"triple")+
    (has?inset("Ваш ответ — «"+caseLabel[cfg.reply]+"». "+(reported?"Переход окончен на отметке "+rescueH(r.report_at_s)+".":"Новые сведения появятся только со свидетелем.")):""));
  if(reported)out+=section(heading("Дома после спасения")+'<div class="row">'+
    Object.entries(r.participants).filter(([k,a])=>a.ready && a.last_at_s<=t).map(([k,a])=>smallButton("home-team-"+k,names[k])).join("")+'</div>'+
    tip("Выберите человека, чтобы продолжить с момента его собственного возвращения."));
  if(!cfg.truth){
    if(reported)out+=section(heading("После возвращения")+table(["Кто","Как дошёл","Острые последствия пройдут через"],
      Object.entries(r.participants).filter(([k,a])=>a.ready && a.last_at_s<=t).map(([k,a])=>[names[k],moves(a.end),asDay(a.ready.clearS)])));
    return out+section(heading("Граница сведений")+tip("Включите «Числа модели», чтобы сравнить прогноз спасения, реальное состояние на развилке и последствия решения, включая случаи, когда вестей не было."));
  }
  const opts=rescueOptions();
  const h=rescueLimit(opts);
  const estimate=r.forecast;
  const timeText=h.refused===null?"Не менее "+h.last+" ч":h.last?h.last+" ч":"Нет окна";
  const expired=h.reason?problem[h.reason]??h.reason:"В пределах пробы";
  const main=r.participants.gart;
  const explanation="Оба срока отсчитываются от приказа до встречи. В каждой пробе проверен весь путь. Первый предел учитывает нагрузку каждого участника. Второй показывает, пока люди способны выйти с помощью.";
  out+=section('<div class="kicker">Прогноз до решения · без неожиданной стычки</div>'+
    heading("План спасения",badge(results[estimate.outcome],estimate.outcome==="evacuated"?"good":"warning"))+
    metrics([["Прибытие от начала",estimate.eta_at_s===null?"Нет":rescueH(estimate.eta_at_s)],
      ["Без превышения",h.lastSafe?(h.firstUnsafe===null?"От ":"До ")+h.lastSafe+" ч":"Нет окна"],
      ["Смогут уйти",timeText],["Носилки",cfg.carry?"Да":"Нет"]])+
    inset((h.over.length?"При встрече через "+h.firstUnsafe+" ч предел нагрузки будет превышен у следующих участников — "+h.over.map(k=>names[k]).join(", ")+". ":"")+
      (h.refused===null?"":("Первый отказ через "+h.refused+" ч. "+expired+". "))+explanation)+
    tip("Окна рассчитаны для заданных условий, включая выбранную угрозу. План до решения исходит из отсутствия стычки.")+wardTable(),"research");
  if(!has)return out;
  const say=problem[r.reason]??"";
  const cells=Object.entries(r.participants);
  out+=section(heading("Что произошло на самом деле",badge(results[r.result.outcome],r.result.outcome==="evacuated"?"good":"danger"))+
    inset((r.reason?say+". ":"")+(r.cause?"Не смог продолжить путь участник «"+names[r.cause]+"». ":"")+
      "Расчёт остановлен на отметке "+rescueH(r.result.resolved_at_s)+". "+
      (r.hands.length?"Носилки взяли "+r.hands.map(k=>names[k]).join(" и ")+". ":"")+
      (r.result.outcome!=="evacuated"?"Судьба оставшихся под землёй через три месяца не домысливается.":""),r.reason?"warning":"good")+
    table(["Кто","Доза по плану","На старте","При отходе","Фактически","Пик","Состояние"],cells.map(([k,a])=>[
      names[k],fmt(estimate.people[k]?.end.poison,2),fmt(a.start.poison,2),fmt(a.departure.poison,2),fmt(a.end.poison,2),pct(a.peak),moves(a.end)]))+
    tip("Отравление в сутках отдыха. Пик — доля предела за всё время от отправки связного. Для не вернувшихся показан последний расчётный момент. Связной идёт с отдельным сопровождением.")+
    inset("За время привала усталость раненого изменилась с "+fmt(main.start.tired,2)+" до "+fmt(main.departure.tired,2)+" сут., отравление с "+
      fmt(main.start.poison,2)+" до "+fmt(main.departure.poison,2)+" сут.")+
    table(["Через 90 суток","Отдых до выхода","Полный отдых","Тяга из 100","Самочувствие"],
      cells.map(([k,a])=>[names[k],asDay(a.ready?.possibleS),asDay(a.ready?.clearS),fmt(a.day90?.pull),a.day90?moves(a.day90):"Нет данных"]))+
    info("Сверить ход событий",'<ul class="timeline">'+r.log.map(x=>'<li><time>'+rescueH(x.at_s)+'</time>'+
      ({"request":"Связной отправлен","delivered":"Весть доставлена",ward:"Передан оберег","first-aid":"Помощь на месте",decision:"Решение капитана",contact:"Встреча",
        "advance-scout":"Передовой ушёл вперёд","separate-route":"Передовой завершил переход",litter:"Подняли носилки","on-foot":"Выход пешком",
        obstacle:"Путь прерван угрозой",surface:"Пришли на поверхность","messenger-return":"Конвой связного"}[x.kind]??("Ярус "+x.kind.slice(6)))+
      " · "+x.who.map(k=>names[k]).join(", ")+"</li>").join("")+'</ul>'),"research");
  const controls=[["Вовремя",24,"help"],["Задержка",96,"help"],["Без встречи",null,"ignore"]];
  out+=section(heading("Другие варианты помощи")+
    table(["Вариант","Исход","Дара","Раненый","До восстановления"],controls.map(([label,delay,choice])=>{
      const other=R.rescue(e,R.order(e,choice,delay),opts);
      return [label,results[other.result.outcome],moves(other.participants.dara.end),moves(other.participants.gart.end),asDay(other.participants.gart.ready?.clearS)];
    }))+tip("Вовремя — 24 ч на подход, задержка — 96 ч, в третьем случае помощи извне нет. Решения Дары и состояние дороги те же."));
  return out;
}
function careControls(){
  return controls("Быт и помощь",
    group("После похода",imported?hint("Используется сохранённое состояние. Для исходного примера нажмите «Сбросить».")+
      checkbox("grant","Выделить запас ухода по предложению")+hint("При загрузке остаются запасы человека. Новое предложение заменит их. Цена задаётся ниже."):range("wound","Рана на выходе"," сут.")+range("mana","Личный запас"," сут."))+
    group("Дома",grid(select("bed","Жильё"),select("food","Питание"))+checkbox("family","Помогают близкие")+
      grid(select("care","Уход"),select("job","Занятие")))+
    group("Условия в медяках",grid(num("cash","В кошеле"),num("bill","Платёж"))+
      grid(num("daily","Траты за день"),num("wage","Плата за труд"))+
      grid(num("fee","Цена ухода"),num("due","Дней до срока"))+
      hint("Суммы задаёт внешний расчёт. Меняя условия жилья или помощь, укажите и предлагаемую цену."))+
    group("Пример условий",presets([["bunk","Ночлежка"],["family","Дом"],["medic","Целитель"],["labor","Работа"]]))+
    info("Открыть старый снимок","<p>Через «Открыть» можно прочитать снимок на поверхности из первой лаборатории. Если стаж неизвестен, долгую привычку считаем нулевой.</p>"));
}
const baseDock=P.mission(B.person(),P.route()).state;
const personName=id=>({"depth-gart":"Гарт","depth-replacement":"Сменщик",dara:"Дара","scout-1":"Связной",
  "depth-left":"Спасатель I","depth-right":"Спасатель II"})[id]??id;
function continueHome(a){
  const copy=B.restore(a);
  need(!copy.core.level && !copy.dead,"surface");
  resetGroup("care");imported=copy;loadTab("care");
}
function careInput(){
  const {bed,food,care,job:work,family,cash,fee,wage,daily,bill:obligation,due}=cfg;
  const opt={bed,food,family,work,care}, offer={cash,fee,wage,daily,obligation,due};
  const source=imported??B.injury(baseDock,cfg.wound*D);
  if(!imported)source.core.manaS=cfg.mana*D;
  const dock=imported && !cfg.grant?source:B.provision(source,{aidS:10*D,medicineS:6*D,elixirS:4*D});
  return {dock,opt,offer,trial:T.household(dock,opt,offer)};
}
function care(){
  const {dock,opt,offer,trial}=careInput();
  const {cash,wage,daily,obligation,due}=offer;
  const after=trial.end;
  const points=Array.from({length:due+1},(_,i)=>T.household(dock,opt,{...offer,due:i}).end);
  const max=Math.max(4,Math.ceil(Math.max(...points.flatMap(p=>[p.poison,p.wound,p.tired,p.after]))/4)*4);
  const ability=after.possible?"По силам выйти":"Выход пока закрыт";
  const why=trial.pressure?"До платежа не хватает "+fmt(-trial.balance)+" медяков. Есть причина проситься раньше срока.":"Расходы и платёж покрыты.";
  const state=B.provision(trial.after,{wardS:14*D});
  const safe=after.possible && P.forecast(state,P.route()).ok;
  const trend=chart([kv(points.map(v=>v.poison),"Отравление",colours[1]),kv(points.map(v=>v.tired),"Усталость",colours[0]),
    kv(points.map(v=>v.wound),"Рана",colours[2]),
    ...(points.some(v=>v.after>0)?[kv(points.map(v=>v.after),"Поздняя волна",colours[3])]:[])],{max,labels:[...new Set([0,Math.floor(due/2),due])].map(i=>[i,i+" д."]),title:"Остаток к дате платежа в сутках",mobile:mobile()});
  return hero("Поверхность · Внешние условия",ability,'<p>'+why+" "+(safe?"Запаса на восьмой хватит.":"На восьмой ещё рано.")+"</p>","home")+
    (imported?section(heading("Перенесённое состояние",badge(personName(dock.id)))+
      metrics([["Тяга в начале",fmt(trial.start.pull)],["После отдыха",fmt(after.pull)],["Сон хуже нормы",fmt(after.sleep)+" / 100"],["Движение",moves(after)]])+
      (dock.waveAt?inset("Ожидается ухудшение через "+fmt((dock.waveAt-dock.core.time)/H,1)+" ч. Сила второй волны — "+fmt(trial.start.pending,2)+" сут.","warning"):"")+
      tip("Запас ухода в начале — "+fmt(dock.stock.aidS/D,2)+" сут., мазей — "+fmt(dock.stock.medicineS/D,2)+", зелья — "+fmt(dock.stock.elixirS/D,2)+".")+
      tip("На дату платежа останется ухода на "+fmt(trial.stockLeft.aidS/D,2)+" сут., личной магии на "+fmt(trial.after.core.manaS/D,2)+" сут.")):"")+
    section(heading("День платежа",badge("Через "+due+" сут."))+
    metrics([["Остаток денег",fmt(trial.balance)],["Дней работы",trial.worked],["Первый выход",trial.first===null?"Позже":trial.first+" д."],
      ["До нуля",trial.clear===null?"Позже":trial.clear+" д."]])+
    inset("Из "+cash+" медяков вычтены "+trial.spent+" за проживание и помощь, ещё "+obligation+" за обязательство. Заработано "+(trial.worked*wage)+".",trial.pressure?"warning":"good")+
    tip("Оплата только за дни, когда хватило сил. Рана и плохой сон могут сорвать работу. Плюс в кошеле не означает готовность идти.")+
    trend+tip("Слева — сколько суток обычного отдыха ещё потребуется по каждой причине. Отравление, усталость и рана проходят одновременно.")+
      smallButton("export-person","Сохранить человека на дату платежа"))+
    section(heading("Как изменился бы результат")+
      table(["Вариант","Отравление","Рана","Заработок","Баланс","Выход"],[
        ["Ваш выбор",opt,offer],["Только отдых",{...opt,work:"none"},offer],["Без помощи",{...opt,care:"none"},{...offer,fee:0}],
        ["Лёгкое дело",{...opt,work:"light"},offer],["Тяжёлая работа",{...opt,work:"heavy"},offer],
        ["Дома с близкими",{...opt,family:true,bed:"house"},offer]
      ].map(([label,opts,o])=>{
        const r=T.household(dock,opts,o);return [label,fmt(r.end.poison,2),fmt(r.end.wound,2),r.worked*wage,r.balance,yes(r.end.possible)];
      }),0)+tip("Цены одинаковы для сравнения одного фактора. «Без помощи» также убирает плату за уход. Предложение при новом снабжении даёт уход на 10 суток, мази на 6, зелье на 4.")+
      info("Границы расчёта","<p>Обычная помощь в храме означает уход. Чудеса не разыгрываются. Целитель и зелье используют личный запас. Травы помогают ране. Расходы заданы для одного человека. Дальнейшие долги, проценты и доходы дома здесь не моделируются.</p>"));
}

function depthControls(){
  return controls("Цена глубины",group("Опыт",switches("view"))+
    (cfg.view==="course"?group("Тот же человек",range("stage","Номер выхода")+
      hint("30 суток на знакомой дороге, 11 дома. Опыт, защита и путь постоянны. Меняются привычка и возраст.")+
      presets([["first","Первый"],["six","Шестой"],["last","Сотый"]])):
    cfg.view==="person"?group("Профиль",select("folk","Народ")+(cfg.folk==="issar"?checkbox("native","Родной лабиринт"):"")+
      range("age","Возраст"," лет")+range("fitness","Подготовка")+range("resistance","Устойчивость")+
      range("talent","Магический талант")+range("sensitivity","Чувствительность","%")+
      hint("Остальные обстоятельства одинаковы. Внешний оберег поддерживает другой член отряда.")):
    group("Отдельная проба",select("episode","Последствия")+range("dose","На восьмом"," сут.")+
      hint("Группа оказалась отрезана на восьмом. В конце ждёт условный короткий выход на носилках. Здесь проверяется тяжесть состояния, без расчёта обычного пути."))));
}
let courseCache=null;
function depth(){
  if(cfg.view==="person"){
    const {age,folk,native,fitness,resistance,talent,sensitivity}=cfg;
    const profile={age,folk,native,fitness,resistance,talent,sensitivity};
    const sample=p=>{
      const a=B.person(p), initial=P.forecast(a,P.route()), outcome=P.mission(a,P.route(),{escort:true});
      const v=inspect(outcome.state);
      const heavy=B.travel(B.person(p),[P.leg(2,7*D,"rush")],{preview:true});
      const rest=outcome.returned?B.ready(outcome.state):null;
      const healed=outcome.returned?inspect(B.home(B.provision(outcome.state,{aidS:4*D}),4*D,{care:"healer"})):null;
      return [pct(initial.load),outcome.returned?"Дошёл":"Путь прерван",fmt(v.poison,2),fmt(v.tired,2),fmt(v.pull),
        rest?asDay(rest.clearS):"—",fmt(healed?.poison,2),pct(inspect(heavy.state).fatigue)];
    };
    const custom=sample(profile), human=sample({});
    const rows=["Прогноз с запасом","Финиш","Отравление, сут.","Усталость, сут.","Тяга на выходе","Острые последствия до нуля",
      "Отравление после 4 дней у целителя","Нагрузка за неделю рывка"].map((k,i)=>[k,human[i],custom[i]]);
    return hero("Личный след · Одна дорога","Кто выдержит путь?",'<p>Контроль — человек 24 лет. У каждого искателя одинаковая защита и одна задача на восьмом ярусе.</p>')+
      section(heading("Месяц с оберегом",badge(enums.folk[folk]))+
      table(["Показатель","Контроль","Ваш профиль"],rows)+
      tip("Если путь прерван, показано состояние в точке остановки. Неделя рывка по второму ярусу — отдельная проверка физической подготовки.")+
      inset("В каноне орки лучше выдерживают отравление, но магическое лечение слабее. У Иссаров сильнее тяга и слабее удар своей ступени. Все численные множители и влияние возраста пробные.")+
      info("Сравнить по одному признаку",table(["Отличие от контроля","До нуля, сут.","Повтор","Тяга через 6 д."],measured.factors.map((r,i)=>[
        ["Контроль","Устойчивость 15","Устойчивость 85","61 год","Орк","Иссар","Иссар вдали","Подготовка 85","Талант 85","Чувствительность 170%","24 прошлых выхода"][i],fmt(r.full,2),r.ready??"—",fmt(r.afterSix.pull)]))+
        tip("Прочерк — нет дня за 60 суток. Стаж меняет также возраст и накопленное привыкание.")));
  }
  if(cfg.view==="severe"){
    const rec=T.extreme(cfg.episode,cfg.dose),end=rec.occupancies.at(-1), survived=rec.evacuated;
    const cols=["Сутки","Отравление","Работа","Бой","Движение"];
    const row=(v,t)=>[t,fmt(v.poison,2),pct(v.work),pct(v.fight),moves(v)];
    const seq=rec.occupancies.filter((v,i)=>i===0 || i===rec.occupancies.length-1 || i%3===0 || i>9 && i<17);
    return hero("Эксперимент · Отдельный сценарий",end.dead?"Гибель в пробе":survived?"Успели вынести":"Эвакуация сорвалась",
      "<p>"+labels[cfg.episode]+". Последняя отметка на глубине — "+fmt(end.time,2)+" сут. При потере связи исход остаётся открытым.</p>","rescue")+
      section(heading("Развитие признаков")+table(cols,seq.map(v=>row(v,fmt(v.time,2))))+
        tip("Работа и бой — доли доступной способности по шкале пробы. Задержка в лагере даёт физический отдых, воздействие глубины продолжается.")+
        (survived?table(["Дома, д.","Доза","Поздний след","Стойкий, д.","Выход"],rec.follow.map(v=>[v.day,fmt(v.poison,2),fmt(v.after,2),v.lasting,yes(v.possible)])):
          inset("Срок отдыха не начисляется человеку, который не вернулся.","warning")))+
      section(heading("При тех же условиях")+table(["Опыт","Итог","На 90-й день","Через 2 года"],B.variants.map(mode=>{
        const r=T.extreme(mode,cfg.dose), v=r.follow.find(x=>x.day===90),last=r.follow.at(-1);
        return [labels[mode],r.occupancies.at(-1).dead?"Гибель":r.evacuated?"Вынесен":"Нет пути",
          !v?"Неизвестно":v.mark===2?"Нужна помощь":v.mark?"Стойкое изменение":v.lasting?"След остаётся":"Восстановился",
          !last?"—":last.mark===2?"Выход закрыт":last.mark?"Изменение осталось":"Без следа перегрузки"];
      }),B.variants.indexOf(cfg.episode))+tip("На 16 сутках видны различия после спасения. На 22 сутках в отдельном эксперименте возможна гибель. Ни один исход не установлен для игры."));
  }
  const course=courseCache??=T.lifeCourse(false);
  const docks=course.filter(x=>x.phase==="dock");
  const x=docks[cfg.stage-1],start=docks[0],mine=course.find(r=>r.phase==="mine"&&r.index===x.index);
  const follow=course.filter(r=>["retired","return"].includes(r.phase));
  const graph=chart([kv(docks.map(x=>x.pull),"Новая тяга",colours[0]),kv(docks.map(x=>x.legacy),"Первая версия",colours[1]),
    kv(docks.map(x=>x.adapt*10),"Привыкание × 10",colours[2])],{focus:cfg.stage-1,labels:[[0,"№1"],[24,"25"],[49,"50"],[74,"75"],[99,"100"]],title:"Тяга при выходе на поверхность",mobile:mobile()});
  return hero("Личный след · Один человек","Легче внизу, труднее дома","<p>Гарт снова на знакомом пути. Пока он всё лучше переносит глубину, на поверхности ему всё сильнее хочется вернуться.</p>")+
    section(heading("Сто выходов к восьмому",badge("Выбран №"+cfg.stage))+
      metrics([["Тяга у жилы",fmt(mine.pull)],["После выхода",fmt(x.pull)],["Нарушение сна",fmt(x.sleep)],["Отравление",fmt(x.poison,2)+" сут."]])+
      graph+inset("Первая шкала достигла "+fmt(docks[5].legacy)+" на шестом выходе. К сотому отравление меняется с "+fmt(start.poison,2)+" до "+fmt(docks[99].poison,2)+" суток, тяга с "+fmt(start.pull)+" до "+fmt(docks[99].pull)+".")+
      tip("Короткая память откликается на недавний поход, долгая — на повторяющийся ритм жизни. Спуск ослабляет ощущение тяги, накопленная память сохраняется."))+
    section(heading("Три года на поверхности")+
      table(["После 11 суток дома","Тяга","Привыкание","Отравление","Сон хуже нормы"],follow.map((v,i)=>[
        ["30 дней","90 дней","Полгода","Год","Два года","Три года","Вышел снова"][i],fmt(v.pull),v.adapt+" / 10",fmt(v.poison,2),fmt(v.sleep)]))+
      tip("Перерыв начинается после 11 суток очередного отдыха. Новая вылазка снова длится месяц. Нарушение сна показано в пунктах из 100.")+
      info("Что если постоянно выходить раньше",table(["Дома, сут.","Попыток","Чем закончилось"],measured.early.map(x=>{
        const y=x.rows.at(-1);return [x.days,x.rows.length,y.order==="physical-veto"?"Нет сил выйти":!y.returned?"Путь прерван":"Завершены все 16"];
      }))));
}
function careerControls(){
  return controls("Карьерная проба",group("Направление",switches("review"))+
    group("Условия",select("kind","Судьба")+select("drive","Поведение")+select("horizon","Наблюдать")+
      (cfg.review==="log"?num("seed","Зерно")+range("year","Год дневника")+
        presets([["seed3417","3417"],["seed1847","1847"],["seed2026","2026"]]):""))+
    hint("В паре совпадают календарь, фон и случайности каждой возможности. Меняется только влияние тяги на решение.")+
    info("Если связь потеряна","<p>История останавливается на последнем известном участке. Дни следующих лет не начисляются. Частота пропавших показывает незавершённые наблюдения, а не число погибших.</p>"));
}
function careerData(){
  const {kind,seed,drive,horizon}=cfg;
  const id=[kind,seed,drive,horizon].join("/");
  if(currentLife?.id===id)return currentLife;
  const events=[];
  const file=C.career(kind,seed,drive,+horizon,events);
  const list=T.drives.map(d=>C.summary(d===drive?file:C.career(kind,seed,d,+horizon)));
  return currentLife={id,file,events,list};
}
const spreadQ=vals=>vals[1]+' <small>('+vals[0]+'–'+vals[2]+')</small>';
function statsPanel(){
  const rows=measured.cohorts.filter(x=>x.horizon===+cfg.horizon && x.drive===cfg.drive);
  const row=rows.find(x=>x.name===cfg.kind),paired=measured.paired.find(x=>x.name===cfg.kind);
  return hero("Парные серии · 48 зёрен","Сколько лет в строю?","<p>Для каждого пути проверены одни и те же 48 наборов обстоятельств. В скобках — границы от 10-го до 90-го процентиля. В центре — медиана.</p>")+
    section(heading("За "+cfg.horizon+" лет",badge(drives[cfg.drive]))+
      table(["Судьба","Активные годы","Походы","Предел превышен","Без связи"],rows.map(x=>[
        C.jobs[x.name].name,spreadQ(x.active),spreadQ(x.trips),spreadQ(x.excess),x.missing+" / 48"
      ]),rows.indexOf(row))+
      tip("Активным считается год хотя бы с одним выходом. История с потерей связи может оказаться короткой. В число походов входят начатые.")+
      inset(C.jobs[row.name].name+". Начато "+fmt(row.sumTrips)+", спасены при эвакуации "+row.saved+". Превышений вопреки прогнозу "+row.surprise+
        ", опасных прогнозов без превышения "+row.unrealized+".")+
      table(["Судьба","До нуля, сут.","Дома, сут.","Сон хуже нормы","Пик тяги"],rows.map(x=>[
        C.jobs[x.name].name,...[x.need,x.wait,x.sleep,x.peakPull].map(v=>fmt(v[1],1))
      ]),rows.indexOf(row))+
      tip("Медианы по людям. До нуля — потребность в отдыхе после возвращения. Дома — фактический интервал до следующей вылазки, включая перерывы в карьере. Сон и тяга даны в пунктах из 100."))+
    section(heading("Влияние тяги за 50 лет",badge(C.jobs[cfg.kind].name))+
      table(["Против контроля","Выходов больше","Меньше","Без перемен","Разница в среднем"],["memory","legacy"].map(k=>[
        drives[k],paired[k].more,paired[k].fewer,paired[k].same,fmt(paired[k].meanTrips,2)]))+
      tip("В контроле тяга по-прежнему ощущается. Её убрали только из мотивации идти. Отрицательная разница возможна при раннем уходе из профессии.")+
      info("Четыре способа ходить при одинаковой подготовке",table(["Политика","У жилы, ч","Глубоких","Превышений","Без связи"],measured.strategies.map((x,i)=>[
        ["Только четвёртый","Обычный выбор","Без влияния тяги","Все приглашения"][i],fmt(x.workH[1]),x.deep[1],x.sumExcess,x.missing
      ]))+tip("За 50 лет у профессионала. Часы и число походов от восьмого даны медианами. Превышения и потери связи — суммы на 48 человек. Цена добычи извне.")));
}
const actions={unfit:"Нет сил",stay:"Дома",veto:"Отложен",go:"Выход",override:"Риск"};
function careerPanel(){
  if(cfg.review==="statistics")return statsPanel();
  const {file,events,list}=careerData();
  const v=C.summary(file),year=Math.min(file.year,cfg.year), ys=file.annual,selected=ys[year-1], slots=events.filter(x=>x.year===year);
  const end=({age:"Ушёл на покой по возрасту",family:"Взял перерыв ради семьи",secure:"Накопил на жизнь и оставил промысел",
    missing:"Связь с группой потеряна",overload:"Ушёл из-за частых перегрузок",sleep:"Ушёл из-за плохого сна",
    "other-trade":"Сменил занятие"})[v.reason]??"По-прежнему в строю";
  const cap=ys.length===1?[[0,"1"]]:[...new Set([0,Math.floor(ys.length/2),ys.length-1])].map(i=>[i,"Год "+(i+1)]);
  const graph=chart([kv(ys.map(y=>10*y.trips),"Походы × 10",colours[0]),kv(ys.map(y=>y.pull),"Тяга к концу года",colours[1]),
    kv(ys.map(y=>10*y.excess),"Превышения × 10",colours[2])],
    {focus:year-1,labels:cap,bands:ys.filter(y=>y.retired).map(y=>[Math.max(0,y.year-1.5),Math.min(ys.length-1,y.year-.5)]),
      title:"Походы, тяга и риск по годам",mobile:mobile()});
  const years=ys.filter((y,i)=>y.retired!==ys[i-1]?.retired && (y.retired || i>0));
  const leave=ys.findLast(y=>y.year<=year && y.leave)??ys.find(y=>y.leave);
  return hero("Дневник · Зерно "+cfg.seed,sampleNames[cfg.kind]+" · "+C.jobs[cfg.kind].name.toLowerCase(),
    "<p>"+end+". "+
    (v.missing?"Дальнейшая судьба неизвестна.":"Начато походов — "+v.trips+". Эвакуаций на носилках — "+v.saved+".")+"</p>")+
    section(heading("Путь в профессии",badge("Последний год · "+v.years))+
      metrics([["Активных лет",v.active],["Домой",v.events+" / "+v.trips],["Срывы",v.stops],["До восстановления",fmt(v.need,1)+" сут."]])+
      graph+tip("Светлая полоса отмечает уход или перерыв. Выберите год в условиях, чтобы открыть записи.")+
      (years.length?'<ul class="timeline">'+years.map(y=>'<li><time>Год '+y.year+'</time>'+(y.retired?stopped[y.retired]:"Снова в профессии")+
        " · тяга "+fmt(y.pull)+'</li>').join("")+"</ul>":"")+
      (cfg.year>file.year?inset("Последняя доступная запись относится к году "+year+". Продолжать историю без сведений нельзя.","warning"):""))+
    section(heading("Записи за год "+year,badge("Возраст "+selected.age))+
      (slots.length?table(["День","Ярус","Мотив","Приказ","Прогноз","Факт","Исход"],slots.map(x=>[
        1+Math.floor((x.at%B.YEAR)/D),x.level,motives[x.reason],actions[x.order],
        x.prediction==null?"—":pct(x.prediction),x.actual==null?"—":pct(x.actual),
        x.reportedAt==null?"—":!x.returned?"Нет связи":x.pickup?"Вынесли":x.interrupted?"Отошли":"Дома"
      ])):inset(stopped[selected.retired]??"В этот год предложений не было."))+
      tip("Прогноз учитывает сутки задержки. Фактическая дорога иногда занимает больше времени. Пропущенные из-за похода предложения в журнал не попадают.")+
      metrics([["Превышения",selected.excess],["С плохим сном",selected.poorSleep],["Привыкание",selected.skill+" / 10"],["Тяга",fmt(selected.pull)]]))+
    (leave?section(heading("Первый год дома",badge("Год "+leave.year+" · "+stopped[leave.retired]))+
      table(["Дома, д.","Тяга","Сон хуже нормы","Привыкание","Может выйти"],leave.leave.map(x=>[
        x.day,fmt(x.pull,2),fmt(x.sleep,2),x.adapt+" / 10",yes(x.fit)]))+
      tip("Отсчёт от дня ухода. Если перерывов несколько, показан последний к выбранному году или ближайший будущий. Возможность вернуться в строй не означает согласия.")):"")+
    section(heading("Если менять только привычку",badge("Зерно "+cfg.seed))+
      table(["Контроль","Лет в деле","Походы","Риск в прогнозе","Превышения","Итог"],list.map(x=>[
        drives[x.drive],x.active,x.trips,x.forecast,x.excess,stopped[x.reason]??"В строю"
      ]),T.drives.indexOf(cfg.drive))+
      tip("В трёх вариантах одинаковые предложения и внешние события. Изменяется вес тяги в решении спутника. Сравнение общих серий доступно в условиях."));
}

const controlFns={council:councilControls,rescue:rescueControls,care:careControls,depth:depthControls,career:careerControls};
const renderFns={council,rescue,care,depth,career:careerPanel};
function notice(message="",ok=false){
  $("alert").classList.toggle("ok",ok);
  $("alert").textContent=message;
}
function updateAside(){
  $("settings").innerHTML=controlFns[cfg.tab]();
  $("settings").insertAdjacentHTML("beforeend",'<div id="backbar">'+smallButton("hide","К журналу ↑")+'</div>');
}
function render(controls=true){
  checkConfig(cfg);
  const study=["career","depth","care"].includes(cfg.tab);
  $("mode-label").hidden=study;
  $("research").checked=cfg.truth;
  document.querySelectorAll("nav button").forEach(el=>el.setAttribute("aria-current",el.dataset.tab===cfg.tab?"page":"false"));
  if(controls)updateAside();
  $("journal").innerHTML=renderFns[cfg.tab]();
}
function toggled(){
  $("show-controls").textContent=$("settings").classList.contains("shown")?"К журналу ↑":"Условия опыта";
}
function focusLog(){
  $("settings").classList.remove("shown");toggled();
  window.scrollTo(0,0);
}
function action(cmd){
  if(cmd==="reset")resetGroup(cfg.tab);
  else if(cmd==="compare")cfg.compare=!cfg.compare;
  else if(cmd==="unchoose"){cfg.choice="";cfg.compare=false;}
  else if(cmd==="hide"){focusLog();return;}
  else if(cmd==="export-person"){
    const state=careInput().trial.after;
    download(state,"depth-"+state.id+"-"+state.core.time+".json");
    notice("Подготовлен снимок на дату платежа. Его можно открыть здесь или передать в расчёт отряда.",true);return;
  }
  else if(cmd==="home-return" || cmd==="home-gart"){
    const {dock,options}=captainInput();
    const result=P.captain(dock,{...options,choice:cfg.choice});
    continueHome(cmd==="home-gart"?result.original:result.actual.state);return;
  }
  else if(cmd.startsWith("home-team-")){continueHome(runDara().states[cmd.slice(10)]);return;}
  else if(cmd==="next"){cfg.year=Math.min(50,cfg.year+1);}
  else if(cmd==="previous"){cfg.year=Math.max(1,cfg.year-1);}
  else if(cmd==="outcome")cfg.clock=730;
  else if(cmd==="contact")cfg.clock=31;
  else if(cmd==="news")cfg.clock=30;
  else if(cmd==="overdue")cfg.clock=24;
  else if(cmd.startsWith("seed"))cfg.seed=Number(cmd.slice(4));
  else if(["first","six","last"].includes(cmd))cfg.stage={first:1,six:6,last:100}[cmd];
  else {
    const sets={rookie:{prior:0},alone:{escort:false},delay:{delay:72},
      slow:{arrival:96,truth:true,reply:"help",clock:730},nohands:{hands:1,drop:false,truth:true,reply:"help",clock:730},
      fork:{path:"quick",ambush:true,split:true,truth:true,reply:"help",clock:730},refusal:{reply:"ignore",clock:730},
      bunk:{bed:"bunk",daily:2},family:{bed:"house",family:true,fee:4},medic:{care:"healer",fee:16},
      labor:{job:"light"}};
    need(sets[cmd],"action");
    const state=imported, grant=cfg.grant;
    resetGroup(cfg.tab);Object.assign(cfg,sets[cmd]);
    if(cfg.tab==="care" && state){imported=state;cfg.grant=grant;}
  }
  render();
}
function loadTab(name){
  cfg.tab=name;render();focusLog();
  document.querySelector('[aria-current="page"]').scrollIntoView({inline:"nearest",block:"nearest"});
}
document.querySelector("nav").innerHTML=Object.entries(tabs).map(([id,t],i)=>
  '<button data-tab="'+id+'"><em>0'+(i+1)+'</em>'+t+'</button>').join("");
$("show-controls").onclick=()=>{
  $("settings").classList.toggle("shown");toggled();
  $("togglebar").scrollIntoView({block:"start"});
};
document.addEventListener("click",e=>{
  const button=e.target.closest("button");if(!button || button.disabled)return;
  const {tab,choice,cmd,switch:k,value}=button.dataset;
  if(!tab && !choice && !cmd && !k)return;
  notice();
  if(tab){loadTab(tab);return;}
  if(cmd){action(cmd);return;}
  if(k){cfg[k]=value;render();return;}
  if(cfg.tab==="rescue"){
    cfg.reply=choice;cfg.clock=730;
  }else{
    cfg.choice=choice;cfg.compare=false;
  }
  render(false);
  const selected=document.querySelector('[data-choice="'+choice+'"]');
  selected?.focus({preventScroll:true});
  if(selected && selected.getBoundingClientRect().bottom>innerHeight*.63)
    selected.closest("section").scrollIntoView({block:"start"});
});
function edit(el){
  const k=el.id;
  if(!Object.hasOwn(defaults,k))return;
  if(!el.validity.valid)return;
  const v=el.type==="checkbox"?el.checked:el.tagName==="SELECT"?el.value:el.valueAsNumber;
  cfg[k]=v;
  if(k==="horizon")cfg.year=Math.min(cfg.year,Number(v));
  if(el.type==="range")$("out-"+k).textContent=v+el.dataset.unit;
  if(cfg.tab==="council"){cfg.choice="";cfg.compare=false;}
  notice();
  render(k==="folk" || k==="horizon");
}
$("settings").oninput=e=>{
  if(e.target.type!=="number")edit(e.target);
};
$("settings").onchange=e=>{
  if(e.target.type==="number"){
    if(!e.target.validity.valid){e.target.value=cfg[e.target.id];notice("Число вне допустимого диапазона. Сохранено предыдущее значение.");}
    else edit(e.target);
  }
};
$("journal").oninput=e=>{
  if(e.target.id==="clock")$("out-clock").textContent=e.target.value+" ч";
};
$("journal").onchange=e=>{if(e.target.id==="clock")edit(e.target);};
$("research").onchange=e=>{cfg.truth=e.target.checked;render(false);};
function packet(){
  const {dock,options}=captainInput();
  const selected=cfg.choice?P.captain(dock,{...options,choice:cfg.choice}):null;
  const encounter=cfg.reply?runDara():null;
  const career=careerData().file;
  return {version:"depth.book.2",cfg,imported,checkpoint:{dock,career,afterCare:careInput().trial.after,
    gart:selected?.original??null,team:encounter?.states??null,decision:encounter?.decision??null,
    result:encounter?.result??null}};
}
function reload(json){
  const old=cfg,previous=imported;
  try{
    const content=JSON.parse(json);
    if(content.version==="depth.book.2"){
      cfg=checkConfig(content.cfg);
      imported=content.imported?B.restore(content.imported):null;
      if(imported)need(!imported.core.level && !imported.dead,"surface");
      const replay=packet();
      need(JSON.stringify(replay)===JSON.stringify(content),"replay");
      C.resumeCareer(content.checkpoint.career);
    }else{
      const data=content.dock??content.checkpoint??content;
      const x=data.version==="depth.v1"?B.migrate(data):B.restore(data);
      need(!x.core.level && !x.dead,"surface");
      resetGroup("care");imported=x;cfg.tab="care";
    }
    loadTab(cfg.tab);
    notice(imported?"Открыто состояние человека на поверхности. Внешние условия ухода задаются отдельно.":"Сохранение проверено. Расчёт воспроизведён.",true);
  }catch{
    cfg=old;imported=previous;currentLife=null;render();
    notice("Файл не прошёл проверку. Нужен журнал этой версии или снимок живого искателя на поверхности. Текущий журнал сохранён.");
  }
}
function download(value,name){
  const text=JSON.stringify(value,null,2);
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([text],{type:"application/json"}));
  a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
$("save").onclick=()=>{
  download(packet(),"depth-life-05.json");
  notice("Подготовлен журнал с состояниями людей и историей до выбранного года наблюдения.",true);
};
$("open").onclick=()=>$("file").click();
$("file").onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  if(file.size>2000000)notice("Файл больше 2 МБ. Выберите сохранение журнала.");
  else reload(await file.text());
  e.target.value="";
};
let narrow=mobile();
window.addEventListener("resize",()=>{if(narrow!==mobile()){narrow=mobile();render(false);}});
render();
