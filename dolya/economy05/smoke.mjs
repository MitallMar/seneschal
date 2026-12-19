// Synthetic contract checks, not simulated outcomes.
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
const read=p=>readFileSync(p,'utf8');
const design=read('design.mjs').replaceAll('export ','');
const probe=read('probe.mjs').replace(/^import .* from '\.\/.*$/gm,'')
  .replace('tests,rows,history,snapshots,times,services,summary','tests,rows,times,services,summary');
const mock=`
function test(){return Array.from({length:18},(_,i)=>'stub'+i)}
function run(o,p){
 const r=Object.fromEntries(fiscal.map(k=>[k,0]));
 const monthly=[];
 const beds=p.caps[0]*p.sites[0];
 for(let i=0;i<o.months;i++){
  const x=Object.fromEntries(months.map(k=>[k,0]));
  x.teams=10;x.seekers=sum(p.sizes);x.beds=beds;
  x.entered=x.exited=o.entry?1:0;
  x.localCash=o.local?1:0;x.surplus=1;
  x.exports=i>=o.lag&&o.freight===200&&!o.shock?o.exportRate:0;
  x.exportCash=x.exports*2000*o.discount;
  r.exported+=x.exports;r.exportCash+=x.exportCash;r.localCash+=x.localCash;
  monthly.push(x);
 }
 r.inputs=o.craft?1:0;r.harvested=r.inputs+r.exported;
 r.merchantNet=r.exported*(2000-o.freight)-r.exportCash;
 r.fees=.3*(r.exportCash+r.localCash);r.endCash=r.exportCash+r.localCash-r.fees;
 const snapshots=times.map(month=>({month,services:p.sites.map((n,j)=>({
 count:n,premium:0,staff:n,capacity:p.caps[j]*n,want:2,served:1,high:0,highServed:0,profit:0,
 open:o.dynamic,close:o.dynamic}))}));
 return {metrics:r,monthly,snapshots,story:'example'.repeat(12)};
}`;
for(const [code,err] of [[mock,''],[mock.replace('x.teams=10','x.teams=11'),'teams'],[mock.replace('served:1','served:3'),'demand'],
 [mock.replace('premium:0','premium:99'),'demand'],[mock.replace('close:o.dynamic','close:0'),'openings'],
 [mock.replace('i>=o.lag','i>=0'),'closed route'],[mock.replace('r.endCash=r.exportCash','r.endCash=5+r.exportCash'),'money']]){
 const p=spawnSync(process.execPath,['--permission','--input-type=module'],{input:[design,code,probe].join('\n'),encoding:'utf8',maxBuffer:5e6});
 if(err)assert(p.status&&p.stderr.includes(err),p.stderr.slice(-500));
 else {
  assert.equal(p.status,0,p.stderr.slice(-500));
  const result=JSON.parse(p.stdout);
  assert.equal(result.rows.length,320);
  assert(!/NaN|undefined/.test(result.summary));
 }
}
console.log('PASS 320 synthetic cases and 6 invalid inputs');
