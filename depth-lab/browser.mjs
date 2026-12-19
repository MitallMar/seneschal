// Smoke test only for the freshly built local page in a new headless browser.
// Headless Chrome supplies its own temporary profile. Never attach to a live tab.
import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {once} from "node:events";
import {pathToFileURL} from "node:url";
import {resolve,dirname,join} from "node:path";
import {writeFileSync} from "node:fs";
const file=resolve(process.argv[2]??"Depth.html");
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
const timer=setTimeout(()=>{child.kill();throw Error("headless timeout");},25000);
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
    if(await js("!!document.querySelector('#verdict') && document.readyState==='complete'"))break;
    await new Promise(r=>setTimeout(r,40));
  }
  await resize(1440,1120);
  assert.deepEqual(errors,[]);
  assert.equal(await js("document.querySelector('#problem').textContent"),"");
  const val=(id,n)=>js("(()=>{const el=document.getElementById('"+id+"');el.value="+JSON.stringify(n)+";el.dispatchEvent(new Event('input',{bubbles:true}));return el.value;})()");
  const text=id=>js('document.getElementById("'+id+'").innerText');
  const click=selector=>js('document.querySelector('+JSON.stringify(selector)+').click()');
  assert.equal(await text("verdict"),"На полную смену запаса нет");
  assert.match(await text("times"),/10,44/);
  assert.match(await text("cutoff"),/139 ч/);
  assert.match(await text("explain"),/Дрожат пальцы/);
  await screenshot("desktop");
  for(const w of [1280,1024,851,810,575,390,320]){
    await resize(w,920);
    if(await js("document.documentElement.scrollWidth>innerWidth"))console.log(await js("[innerWidth,document.documentElement.scrollWidth,...[...document.body.querySelectorAll('*')].filter(e=>e.getBoundingClientRect().right>innerWidth).slice(0,10).map(e=>[e.id,e.getBoundingClientRect().right,e.getAttribute('style')])]"));
    assert.ok(await js("document.documentElement.scrollWidth <= innerWidth"),"overflow "+w);
    if(w===390)await screenshot("mobile");
  }
  await val("workDays",6);assert.match(await text("verdict"),/исчерпан/);
  await val("shift",4);assert.match(await text("verdict"),/остаться/);
  await val("preset","wound");assert.match(await text("times"),/20/);
  await val("preset","zero");assert.match(await text("ledger"),/0 сут/);
  await val("preset","near");assert.match(await text("summary"),/14 сут/);
  await val("preset","heavy");assert.match(await text("verdict"),/угрозой/);
  await click("#reset");await val("loop",10);assert.match(await text("repeat"),/Можно повторить/);
  await val("loop",7);assert.match(await text("repeat"),/Выйти можно/);
  await val("cursor",13*86400);assert.match(await text("live"),/ярус 8/);
  await val("aid","temple");assert.match(await text("times"),/9,49/);
  await click("#go");await click('[data-add="back"]');
  assert.match(await text("summary"),/31 сут/);
  await click('[data-drop="back,7"]');assert.match(await text("summary"),/30 сут/);
  await js("const hours=document.querySelector('[data-route=down] input:nth-child(3)');hours.value=36;hours.dispatchEvent(new Event('input',{bubbles:true}))");
  assert.match(await text("summary"),/30,5 сут/);
  await resize(1180,1060);await js("scrollTo(0,0)");await screenshot("route");
  await val("budget",20);assert.match(await text("why"),/не хватает/);await val("budget","");
  await val("target",16);assert.ok(await text("problem"));await val("target",8);
  // Capture the generated Blob in this test page without writing the user's Downloads.
  await js("let saved;HTMLAnchorElement.prototype.click=function(){};URL.createObjectURL=b=>{saved=b;return 'blob:test'};document.getElementById('save').click()");
  const before=await text("times");
  await click("#reset");
  const load="async b=>{const f=document.querySelector('#file');const t=new DataTransfer();t.items.add(new File([b],'depth.json'));f.files=t.files;await f.onchange({target:f})}";
  await js("("+load+")(saved)");
  assert.equal(await text("problem"),"");assert.equal(await text("times"),before);
  await js("("+load+")('{}')");assert.match(await text("problem"),/сверку/);
  assert.deepEqual(errors,[]);assert.deepEqual(externals,[]);
  console.log("PASS: 8 widths, local only, 6 presets, route, repeat, aid, budget, cursor, save, restore and invalid inputs");
}finally{
  clearTimeout(timer);
  if(channel?.readyState===1){channel.send(JSON.stringify({id:++seq,method:"Browser.close"}));channel.close();}
  else child.kill();
}
