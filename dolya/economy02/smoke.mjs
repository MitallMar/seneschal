// Run from this directory. Synthetic rows test the checker, never the economy.
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
const read=p=>readFileSync(p,'utf8');
const design=read('design.mjs').replaceAll('export ','');
const probe=read('probe.mjs').replace(/^import .* from '\.\/.*$/gm,'');
const mock=`
function test(){return Array.from({length:12},(_,i)=>'stub'+i)}
function run(o,w){
 const data=Object.fromEntries(fields.map(k=>[k,0]));
 const city=w.orders.reduce((a,b)=>a+b)*24*o.years;
 return {...data,trips:2,short:1,unsold:1,deep:1,scouts:1,orders:city+o.local,
 localOrders:o.local,localSold:o.local,sold:1,requested:2,extracted:1.5,discarded:.5};
}`;
for(const [code,err] of [[mock,''],[mock.replace('discarded:.5','discarded:.4'),'goods'],[mock.replace('trips:2','trips:o.k'),'full substitution']]){
 const p=spawnSync(process.execPath,['--permission','--input-type=module'],{input:[design,code,probe].join('\n'),encoding:'utf8',maxBuffer:4e6});
 if(err)assert(p.status&&p.stderr.includes(err),p.stderr.slice(-500));
 else {
  assert.equal(p.status,0,p.stderr.slice(-500));
  const result=JSON.parse(p.stdout);
  assert.equal(result.rows.length,775);
  assert(!result.summary.includes('NaN'));
 }
}
console.log('PASS synthetic grid, goods violation, substitution violation');
