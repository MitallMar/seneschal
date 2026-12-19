// Synthetic contract checks only. These rows have no economic meaning.
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
const read=p=>readFileSync(p,'utf8');
const design=read('design.mjs').replaceAll('export ','');
const probe=read('probe.mjs').replace(/^import .* from '\.\/.*$/gm,'')
  .replace('tests,rows,history,summary','tests,rows,summary');
const mock=`
function test(){return Array.from({length:16},(_,i)=>'stub'+i)}
function run(o){
 const r=Object.fromEntries(fields.map(k=>[k,0]));
 const monthly=[];
 let alive=o.teams;
 for(let i=0;i<o.months;i++){
  const x=Object.fromEntries(flows.map(k=>[k,0]));
  r.teamMonths+=alive;
  x.upkeep=alive*o.living;
  if(!o.budget){x.broke=alive;alive=0}
  if(alive){
   x.rawCash=10;x.inputCash=o.shop?2:0;x.finalCash=2*x.inputCash;
   x.exported=i>=o.lag?o.exportRate:0;x.exportCash=5*x.exported;x.surplus=1;
  }
  for(const k of flows)r[k]+=x[k];
  monthly.push({...x,alive,inventory:0});
 }
 r.raw=r.rawCash/10;r.inputs=r.goods=r.inputCash/2;
 r.wasted=r.raw;r.harvested=r.raw+r.inputs+r.wasted+r.exported;
 r.alive=alive;r.agedSold=o.store?r.raw/2:0;
 r.balance=o.teams*(o.reserve*o.living+30)+net(r);
 return {metrics:r,monthly,story:'example'.repeat(12)};
}`;
for(const [code,err] of [[mock,''],[mock.replace('+net(r)','+net(r)+10'),'cash'],[mock.replace('i>=o.lag','i>=0'),'early export'],[mock.replace('+r.wasted+r.exported','+r.exported'),'mass']]){
 const p=spawnSync(process.execPath,['--permission','--input-type=module'],{input:[design,code,probe].join('\n'),encoding:'utf8',maxBuffer:5e6});
 if(err)assert(p.status&&p.stderr.includes(err),p.stderr.slice(-500));
 else {
  assert.equal(p.status,0,p.stderr.slice(-500));
  const result=JSON.parse(p.stdout);
  assert.equal(result.rows.length,550);
  assert(!result.summary.includes('NaN'));
 }
}
console.log('PASS 550 synthetic cases, cash violation, early export, missing goods');
