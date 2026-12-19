// Smoke test only for the freshly built local page in a new headless browser.
// Headless Chrome supplies its own temporary profile. Never attach to a live tab.
import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {once} from "node:events";
import {pathToFileURL} from "node:url";
import {resolve,dirname,join} from "node:path";
import {writeFileSync} from "node:fs";
const file=resolve(process.argv[2]??"Life.html");
const url=pathToFileURL(file).href;
const child=spawn(process.env.CHROME??"C:/Program Files/Google/Chrome/Application/chrome.exe",
  ["--headless","--disable-background-networking","--disable-extensions","--no-first-run",
   "--remote-debugging-port=0","about:blank"],{windowsHide:true,stdio:["ignore","ignore","pipe"]});
let channel,seq=0;
const pending=new Map(), errors=[], externals=[];
function send(method,params={},sessionId=undefined){
  const id=++seq;
  return new Promise((ok,fail)=>{
    pending.set(id,{ok,fail});
    channel.send(JSON.stringify({id,method,params,sessionId}));
  });
}
const timer=setTimeout(()=>{child.kill();throw Error("headless timeout");},55000);
try{
  const ws=await new Promise((ok,fail)=>{
    child.once("error",fail);child.once("exit",()=>fail(Error("headless did not start")));
    child.stderr.on("data",b=>{const m=b.toString().match(/DevTools listening on (ws:\/\/127\.0\.0\.1:\d+\/devtools\/browser\/[a-f0-9-]+)/);if(m)ok(m[1]);});
  });
  channel=new WebSocket(ws);await once(channel,"open");
  channel.onmessage=({data})=>{
    const v=JSON.parse(data);
    if(v.method==="Runtime.exceptionThrown")errors.push(v.params.exceptionDetails.exception?.description??v.params.exceptionDetails.text);
    if(v.method==="Network.requestWillBeSent" && /^https?:/.test(v.params.request.url))externals.push(v.params.request.url);
    const p=pending.get(v.id);if(!p)return;
    pending.delete(v.id);if(v.error)p.fail(Error(v.error.message));else p.ok(v.result);
  };
  const {targetId}=await send("Target.createTarget",{url:"about:blank"});
  const {sessionId}=await send("Target.attachToTarget",{targetId,flatten:true});
  const tab=(name,args)=>send(name,args,sessionId);
  async function js(expression){
    const value=await tab("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
    if(value.exceptionDetails)throw Error(value.exceptionDetails.exception.description);
    return value.result.value;
  }
  async function resize(width,height){
    await tab("Emulation.setDeviceMetricsOverride",{width,height,deviceScaleFactor:1,mobile:false});
    await js("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))");
  }
  async function screenshot(name) {
    const {data}=await tab("Page.captureScreenshot",{format:"png"});
    writeFileSync(join(dirname(file),name+".png"),Buffer.from(data,"base64"));
  }
  await tab("Runtime.enable");await tab("Network.enable");await tab("Page.enable");
  await tab("Page.navigate",{url});
  for(let n=0;n<50;n++) {
    if(await js("!!document.querySelector('#journal h2') && document.readyState==='complete'"))break;
    await new Promise(r=>setTimeout(r,40));
  }
  await resize(1440,1120);
  assert.deepEqual(errors,[]);
  assert.equal(await js("document.querySelector('#alert').textContent"),"");
  const val=(id,n)=>js("(()=>{const el=document.getElementById('"+id+"');el.value="+JSON.stringify(n)+";el.dispatchEvent(new Event('input',{bubbles:true}));return el.value;})()");
  const text=id=>js('document.getElementById("'+id+'").innerText');
  const click=selector=>js('document.querySelector('+JSON.stringify(selector)+').click()');
  const jump=(k)=>click('[data-tab="'+k+'"]');
  const pick=(k)=>click('[data-choice="'+k+'"]');
  const cmd=(k)=>click('[data-cmd="'+k+'"]');
  const press=(k)=>click('[data-value="'+k+'"]');
  const edit=async(id,value)=>{
    await val(id,value);
    await js('document.getElementById("'+id+'").dispatchEvent(new Event("change",{bubbles:true}))');
  };
  const page=()=>text("journal");
  const checkWidth=async()=>{
    assert.ok(await js("document.documentElement.scrollWidth <= innerWidth"),"page overflow");
    assert.ok(await js("[...document.querySelectorAll('nav button')].every(b=>b.scrollWidth<=b.clientWidth+1)"),"nav label overflow");
    assert.ok(await js("document.querySelector('nav').scrollWidth<=document.querySelector('nav').clientWidth+1"),"nav width");
    assert.equal(await js("document.querySelectorAll('.graph').length && [...document.querySelectorAll('.graph')].some(s=>s.innerHTML.includes('NaN'))?1:0"),0);
    assert.deepEqual(errors,[]);
  };
  const screen=async(name,w=1440,h=1024)=>{
    await resize(w,h);await js("scrollTo(0,0)");
    await checkWidth();await screenshot(name);
  };
  assert.match(await page(),/Гарта на восьмой/);
  assert.match(await page(),/105–115%/);
  assert.doesNotMatch(await page(),/Скрытые данные/i);
  await screen("council");
  await screen("narrow",390,935);
  await pick("risk");assert.match(await page(),/Через двое суток/);
  await cmd("compare");assert.match(await page(),/Если приказать иначе/);
  await cmd("home-return");assert.match(await page(),/Ожидается ухудшение через 48 ч/);
  assert.match(await page(),/Запас ухода в начале — 0/);
  await cmd("medic");assert.match(await page(),/Ожидается ухудшение/);
  await click("#grant");assert.match(await page(),/Запас ухода в начале — 10/);
  await cmd("reset");await jump("council");
  await click("#research");assert.match(await page(),/Скрытые данные/i);
  await pick("short");assert.match(await page(),/Тяжёлого ухудшения/);
  await pick("replace");assert.match(await page(),/свежий искатель/);
  await cmd("home-return");assert.match(await page(),/Сменщик/i);
  await jump("council");await cmd("home-gart");assert.match(await page(),/Гарт/i);
  await cmd("reset");await jump("council");
  await pick("wait");assert.match(await page(),/Дней до выхода/);
  await cmd("alone");await pick("risk");assert.match(await page(),/остановился/);
  await val("days",1);await pick("risk");assert.match(await page(),/Приказ отложен/);
  await cmd("reset");
  await jump("rescue");await cmd("overdue");assert.doesNotMatch(await page(),/Обратный путь перекрыт/);
  await cmd("news");assert.match(await page(),/Обратный путь перекрыт/);
  await pick("help");assert.match(await page(),/Возвращение подтверждено/);
  assert.match(await page(),/До 25 ч/i);
  assert.match(await page(),/88 ч/);
  await val("pass",0);assert.match(await page(),/До 14 ч/i);assert.match(await page(),/102 ч/);
  await val("pass",72);
  await screen("rescue",1280,1220);
  await cmd("home-team-dara");assert.match(await page(),/Дара/i);
  await jump("rescue");await cmd("home-team-gart");assert.match(await page(),/Перенесённое состояние/i);
  await cmd("reset");await jump("rescue");
  await cmd("slow");assert.match(await page(),/Движение остановилось/);
  await cmd("fork");assert.match(await page(),/Возвращение подтверждено/);
  await cmd("nohands");assert.match(await page(),/Не хватает носильщиков/);
  await pick("decline");assert.match(await page(),/Встречи не было/);
  await pick("ignore");await click("#research");assert.doesNotMatch(await page(),/Что произошло на самом деле/);
  await jump("care");await cmd("labor");assert.match(await page(),/Расходы и платёж покрыты/);
  await edit("wound",20);await edit("bill",70);await val("care","medicine");await screen("home",1170,990);
  await jump("depth");await cmd("last");await screen("curve",1320,1090);
  await press("person");await val("folk","issar");await click("#native");assert.match(await page(),/Сравнить по одному/);
  await press("severe");await val("episode","fatal");await val("dose",22);assert.match(await page(),/Гибель в пробе/);
  await jump("career");assert.match(await page(),/Первый год дома/);await screen("career",1440,1260);
  await cmd("seed1847");await val("kind","hunter");await val("drive","off");
  await press("statistics");assert.match(await page(),/48 зёрен/i);
  await screen("cohorts",1150,990);
  await press("log");await edit("seed",1234);await val("year",5);
  await js("let saved;HTMLAnchorElement.prototype.click=function(){};URL.createObjectURL=b=>{saved=b;return 'blob:test'};document.getElementById('save').click()");
  const before=await page();
  const load="async b=>{const f=document.querySelector('#file');const t=new DataTransfer();t.items.add(new File([b],'depth.json'));f.files=t.files;await f.onchange({target:f})}";
  await cmd("reset");await js("("+load+")(saved)");
  assert.match(await text("alert"),/проверено/);
  assert.equal(await page(),before);
  await js("(async()=>{const v=JSON.parse(await saved.text());v.checkpoint.career.body.core.wardS++;await ("+load+")(JSON.stringify(v))})()");
  assert.match(await text("alert"),/не прошёл/);assert.equal(await page(),before);
  const old=await import("../depth.mjs");
  const data=old.forecast(old.create(),old.month()).state;
  await js("("+load+")("+JSON.stringify(JSON.stringify({dock:data}))+")");
  assert.match(await text("alert"),/Открыто состояние/);
  assert.match(await text("settings"),/сохранённое/);
  await val("care","healer");await edit("due",2);await cmd("export-person");
  const kept=await js("saved.text().then(JSON.parse)");
  assert.equal(kept.version,"depth.v2");assert.equal(kept.core.time,data.time+2*old.DAY);
  assert.equal(kept.stock.aidS,0);assert.equal(kept.core.manaS,4*old.DAY);
  await click("#grant");await cmd("export-person");
  const paid=await js("saved.text().then(JSON.parse)");
  assert.equal(paid.stock.aidS,8*old.DAY);assert.equal(paid.core.manaS,2*old.DAY);
  await js("("+load+")(saved)");
  assert.match(await page(),/Запас ухода в начале — 8/);
  await val("care","healer");await edit("due",1);await cmd("export-person");
  const follow=await js("saved.text().then(JSON.parse)");
  assert.equal(follow.stock.aidS,7*old.DAY);assert.equal(follow.core.manaS,old.DAY);
  await click("#save");await cmd("reset");await js("("+load+")(saved)");
  assert.match(await page(),/Запас ухода в начале — 8/);
  for(const w of [320,375,410,590,768,866,1024,1440]){
    await resize(w,920);
    for(const k of ["council","rescue","care","depth","career"]){
      await jump(k);await checkWidth();
      if(w<=865){await click("#show-controls");await checkWidth();await click("#show-controls");}
    }
  }
  assert.deepEqual(errors,[]);assert.deepEqual(externals,[]);
  console.log("PASS: 5 chapters at 8 widths, orders, clock, rescue, care, individual, severe, careers, save + tamper + v1/v2, order to home, stock carry-over, no network");
}finally{
  clearTimeout(timer);
  if(channel?.readyState===1){channel.send(JSON.stringify({id:++seq,method:"Browser.close"}));channel.close();}
  else child.kill();
}
