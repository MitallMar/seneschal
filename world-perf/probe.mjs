import assert from 'node:assert/strict';
import {create,advance,snapshot,restore} from './sim.mjs';
import {test} from './test.mjs';
const tests=test();
assert.ok(Array.isArray(tests)&&new Set(tests).size>=12&&tests.every(t=>typeof t==='string'&&t.trim()));
function checked(w,c,day){
  const s=snapshot(w);
  for(const [k,v] of Object.entries({day,teams:c.teams,members:c.teams*c.members,sites:c.sites,creatures:c.creatures}))
    assert.equal(s[k],v,k);
  for(const k of ['initial','grown','stock','cargo','delivered','moves'])
    assert.ok(Number.isSafeInteger(s[k])&&s[k]>=0,k);
  assert.equal(s.initial+s.grown,s.stock+s.cargo+s.delivered,'mass');
  assert.ok(s.initial>0);
  if(day>=365)assert.ok(s.moves>0 && s.delivered>0,'inactive');
  return s;
}
function compare(a,b,label){
 try{assert.deepStrictEqual(a,b)}catch(e){throw Error(label+' '+e.message.slice(0,1200))}
}
const config=(teams,seed=1847)=>({seed,levels:25,teams,members:10,sites:teams*100,creatures:teams*50});
for(const seed of [193,6743,8291]){
 const c=config(5,seed),a=create(c,'tick'),b=create(c,'event');
 for(const day of [0,1,7,31,365]){
   const x=create(c,'tick');advance(x,day);
   const y=create(c,'event');advance(y,day);
   compare(checked(x,c,day),checked(y,c,day),'methods day '+day);
 }
 advance(a,31);
 const r=restore(JSON.parse(JSON.stringify(snapshot(a))),'event');
 advance(r,334);advance(b,365);
 compare(snapshot(r),snapshot(b),'cross-method load');
}
assert.notDeepEqual(snapshot(create(config(5,7),'tick')),snapshot(create(config(5,8),'tick')));
const rows=[],ms=performance.now.bind(performance),round=v=>+v.toFixed(3);
function bench(c,method,days,n){
 const w=create(c,method);
 const cpu=process.cpuUsage(),start=ms();
 advance(w,days);
 const elapsed=ms()-start,used=process.cpuUsage(cpu);
 const t=ms(),s=checked(w,c,days),str=JSON.stringify(s),save=ms()-t;
 const l=ms(),copy=restore(JSON.parse(str),method),load=ms()-l;
 compare(snapshot(copy),s,'restore '+days);
 if(days>=10000){
   const half=create(c,method);advance(half,days/2);
   const next=restore(JSON.parse(JSON.stringify(snapshot(half))),method);
   advance(next,days/2);compare(snapshot(next),s,'long resume');
   assert.ok(s.moves>snapshot(half).moves,'no sustained activity');
 }
 const mem=process.memoryUsage();
 rows.push({teams:c.teams,days,method,rep:n,ms:round(elapsed),cpuMs:round((used.user+used.system)/1000),
   saveMs:round(save),loadMs:round(load),bytes:Buffer.byteLength(str),heapMiB:round(mem.heapUsed/1048576),
   rssMiB:round(mem.rss/1048576),peakMiB:round(process.resourceUsage().maxRSS/1024),moves:s.moves,delivered:s.delivered});
 return s;
}
for(const teams of [5,20,50,100]){
 const c=config(teams);
 for(const days of teams>=50?[1,30,365]:[365]){
   for(let i=1;i<=3;i++){
     const [a,b]=i%2?['tick','event']:['event','tick'];
     compare(bench(c,a,days,i),bench(c,b,days,i),'bench '+teams+' '+days);
   }
 }
}
for(const days of [3650,10000,100000])bench(config(days===3650?50:5),'event',days,1);
const lines=['teams days method n medianMs maxMs medianCPUms saveMs loadMs bytes moves delivered'];
for(const a of Object.values(Object.groupBy(rows,r=>[r.teams,r.days,r.method]))){
 const mid=k=>a.map(x=>x[k]).sort((x,y)=>x-y)[a.length>>1],r=a[0];
 lines.push([r.teams,r.days,r.method,a.length,mid('ms'),Math.max(...a.map(v=>v.ms)),mid('cpuMs'),mid('saveMs'),mid('loadMs'),r.bytes,r.moves,r.delivered].join(' '));
}
lines.push('Peak RSS MiB whole Node run including tests, snapshots and comparisons: '+rows.at(-1).peakMiB);
process.stdout.write(JSON.stringify({tests,rows,summary:lines.join('\n'),node:process.version}));
