import assert from 'node:assert/strict';
import {base,plan,cases,services,seeds,variants} from './design.mjs';
import {run} from './sim.mjs';
import {test} from './test.mjs';
const tests=test(plan,base);
assert(Array.isArray(tests)&&new Set(tests).size>=18&&tests.every(t=>typeof t==='string'&&t.trim()&&t.length<350),'Expected 18 unique checks');
const sum=a=>a.reduce((x,y)=>x+y,0),mean=a=>sum(a)/a.length;
const fmt=x=>+x.toFixed(2),ratio=(a,b)=>b?fmt(100*a/b):0;
const times=[1,3,6,12,24,36,60,120,180,240];
const fiscal='harvested raw inputs exported wasted inventory localCash exportCash merchantNet fees expenses startCash entrantCash endCash stockError cashError businessError capHits'.split(' ');
const months='teams entered exited seekers residents peakBeds beds exports surplus localCash exportCash'.split(' ');
const fields='count premium staff capacity want served high highServed open close profit'.split(' ');
const rows=[],history=[],snapshots=[],stories=[],eps=.0001;
for(const o of cases()){
 const id=o.tag+' '+o.seed,ok=(v,k)=>assert(v,k+' '+id),eq=(a,b,k)=>ok(Math.abs(a-b)<eps,k+' '+a+' vs '+b);
 const read=(obj,keys)=>Object.fromEntries(keys.map(k=>{
  ok(Number.isFinite(obj[k])&&(k==='profit'||k==='endCash'||obj[k]>=-eps),'invalid '+k+' '+obj[k]);return [k,obj[k]];
 }));
 const p=plan(o),res=run({...o},plan(o)),r=read(res.metrics,fiscal);
 if(o.seed===1847&&['main','boom','bust'].includes(o.tag))assert.deepEqual(run({...o},plan(o)),res,'nonrepeatable '+id);
 const m=res.monthly.map(x=>read(x,months));
 ok(m.length===o.months&&res.snapshots.length===times.length,'history length');
 let teams=10;
 for(const [i,x] of m.entries()){
  ok(months.slice(0,7).every(k=>Number.isInteger(x[k])),'counts month '+(i+1));
  teams+=x.entered-x.exited;
  eq(x.teams,teams,'teams');
  ok((teams===0)===(x.seekers===0),'seekers');
  if(!o.entry)eq(x.entered,0,'entry');
  if(!o.local)eq(x.localCash,0,'city');
  if(i<o.lag||!o.exportRate||2000*(1-o.discount)<=o.freight||(o.shock&&i>=60&&i<72))eq(x.exports,0,'closed route');
  if(i>=o.lag)ok(x.exports<=o.exportRate*m[i-o.lag].surplus+eps,'lag month '+(i+1));
  ok(x.exports<=x.surplus+eps,'excess export');
  eq(x.exportCash,2000*o.discount*x.exports,'discount');
 }
 for(const k of ['exportCash','localCash'])eq(r[k],sum(m.map(x=>x[k])),k);
 eq(r.exported,sum(m.map(x=>x.exports)),'exported');
 eq(r.merchantNet,r.exported*(2000-o.freight)-r.exportCash,'merchant margin');
 eq(r.fees,.3*(r.exportCash+r.localCash),'levies');
 eq(r.endCash,r.startCash+r.entrantCash+r.exportCash+r.localCash-r.fees-r.expenses,'money');
 eq(r.harvested,r.raw+r.inputs+r.wasted+r.exported+r.inventory,'goods');
 if(!o.craft)eq(r.inputs,0,'craft');
 if(!o.store)eq(r.inventory,0,'store');
 for(const k of ['stockError','cashError','businessError'])eq(r[k],0,k);
 const snaps=res.snapshots.map(({month,services:ss},i)=>{
  ok(month===times[i]&&ss.length===8,'snapshot '+i);
  return ss.map((s,j)=>{
   const a=read(s,fields),code=month+' '+services[j];
   ok(['count','premium','staff','open','close'].every(k=>Number.isInteger(a[k])),code+' counts');
   ok(a.premium<=a.count&&a.served<=a.want+eps&&a.high<=a.want+eps&&a.highServed<=Math.min(a.served,a.high)+eps,code+' demand');
   eq(a.count,p.sites[j]+a.open-a.close,code+' openings');
   if(!o.taste)eq(a.premium+a.high,0,code+' simple');
   if(!o.dynamic){eq(a.open+a.close,0,code+' fixed');eq(a.capacity,p.sites[j]*p.caps[j],code+' capacity')}
   if(j===0)eq(a.capacity,m[month-1].beds,'inn beds');
   return a;
  });
 });
 for(let i=1;i<snaps.length;i++)for(let j=0;j<8;j++)for(const k of ['open','close'])ok(snaps[i][j][k]>=snaps[i-1][j][k],'cumulative '+k);
 const row={...o,...r,entered:sum(m.map(x=>x.entered)),exited:sum(m.map(x=>x.exited)),maxTeams:Math.max(...m.map(x=>x.teams)),maxBeds:Math.max(...m.map(x=>x.peakBeds)),residents:m.at(-1).residents};
 for(const n of times)row['t'+n]=m[n-1].teams;
 for(const [j,k] of services.entries())row[k]=snaps.at(-1)[j].count;
 row.points=sum(snaps.at(-1).map(s=>s.count));row.special=sum(snaps.at(-1).map(s=>s.premium));
 rows.push(row);history.push(m);snapshots.push(snaps);
 if(o.seed===1847&&['main','boom'].includes(o.tag)){
  ok(typeof res.story==='string'&&res.story.length>50&&res.story.length<=2000,'story');
  stories.push(o.tag+' '+res.story);
 }
}
assert.equal(rows.length,320);
for(const k of ['entered','exited','exported','inputs','localCash'])assert(rows.some(r=>r[k]>0),'Inactive '+k);
assert(snapshots.some(seq=>seq.at(-1).some(x=>x.open+x.close>0)),'no business movement');
const ids=tag=>rows.flatMap((r,i)=>r.tag===tag?[i]:[]);
const avg=(ix,f)=>fmt(mean(ix.map(f))),range=a=>Math.min(...a)+'-'+Math.max(...a);
const stats=(ix,f)=>[avg(ix,f),range(ix.map(f))].join('/');
const lines=['Month teams seekers residents peakBeds beds '+services.join(' ')+' special'];
for(const [i,n] of times.entries()){
 const ix=ids('main');
 lines.push([n,...['teams','seekers','residents','peakBeds','beds'].map(k=>avg(ix,j=>history[j][n-1][k])),
 ...services.map((_,k)=>avg(ix,j=>snapshots[j][i][k].count)),avg(ix,j=>sum(snapshots[j][i].map(x=>x.premium)))].join(' '));
}
lines.push('Variant. Means. teams12 36 60 120 240 finalRange maxTeams entered exited residents points special totalLocal totalExport merchantNet teamNet capHits final counts '+services.join(' '));
for(const tag in variants){
 const ix=ids(tag);assert.equal(ix.length,seeds.length);
 const a=k=>avg(ix,i=>rows[i][k]);
 lines.push([tag,...['t12','t36','t60','t120','t240'].map(a),range(ix.map(i=>rows[i].t240)),
 ...['maxTeams','entered','exited','residents','points','special','localCash','exportCash','merchantNet'].map(a),
 avg(ix,i=>rows[i].endCash-rows[i].startCash-rows[i].entrantCash),a('capHits'),...services.map(a)].join(' '));
}
lines.push('Service snapshots. mean/min-max count, mean premium staff capacity want served unmetPct high highServed profit opens closes. Flows trailing up to 12mo.');
for(const tag of ['main','boom','poor','fixed','boomFixed']){
 const ix=ids(tag);
 for(const [i,n] of times.entries()){
  if(!(tag==='main'?[12,36,60,120,240]:tag==='boom'?[60,120,240]:[240]).includes(n))continue;
  for(const [k,s] of services.entries()){
   const a=ix.map(j=>snapshots[j][i][k]),v=f=>fmt(mean(a.map(x=>x[f])));
   lines.push([tag,n,s,v('count')+'/'+range(a.map(x=>x.count)),...['premium','staff','capacity','want','served'].map(v),
    ratio(sum(a.map(x=>x.want-x.served)),sum(a.map(x=>x.want))),...['high','highServed','profit','open','close'].map(v)].join(' '));
  }
 }
}
lines.push('Variant minus main, paired final teams mean/min-max/wins, same for points. Inn unmetPct during year1 then final year.');
for(const tag in variants){
 const ix=ids(tag),b=ids('main');
 const diff=k=>{const a=ix.map((i,j)=>rows[i][k]-rows[b[j]][k]);return [fmt(mean(a)),range(a),a.filter(x=>x>0).length]};
 const unmet=i=>{const a=ix.map(j=>snapshots[j][i][0]);return ratio(sum(a.map(s=>s.want-s.served)),sum(a.map(s=>s.want)))};
 lines.push([tag,...diff('t240'),...diff('points'),unmet(3),unmet(9)].join(' '));
}
lines.push('Road shock vs main: monthly mean teams and exports');
for(const n of [60,61,66,72,73,75,78,84,96,120])lines.push([n,...['main','blockade'].flatMap(t=>['teams','exports'].map(k=>avg(ids(t),j=>history[j][n-1][k])))].join(' '));
lines.push(...stories);
process.stdout.write(JSON.stringify({tests,rows,history,snapshots,times,services,summary:lines.join('\n'),node:process.version}));
