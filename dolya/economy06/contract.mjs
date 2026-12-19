// Exercise the complete validator with synthetic records in memory before a paid job.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
const read=p=>readFileSync(p,'utf8');
const fake=`
function test(){return Array.from({length:22},(_,i)=>'check'+i)}
function run(o,p){
 const zeros=fields=>Object.fromEntries(fields.map(k=>[k,0]));
 const monthly=Array.from({length:240},()=>({...zeros(flows),teams:10,seekers:75,residents:42,
   services:p.sites.map(count=>({...zeros(fields),count}))}));
 const ledger=zeros(lk),items=p.goods.map(()=>zeros(ik)),examples=['synthetic'];
 const x=monthly[0]; CORRUPT
 return {monthly,ledger,items,examples};
}`;
const script=read('probe.mjs').replace("import {run} from './sim.mjs';",fake).replace("import {test} from './test.mjs';",'');
for(const [change,match] of [
 ['',''],['x.teams++','teams month'],['ledger.overweight++','overweight'],['ledger.earlySales++','earlySales'],
 ['ledger.partialKits++','partialKits'],['x.kg++','no delivery'],['x.cost++','team cash'],['x.services[2].missing++','forge loss'],
 ['items[2].raw++','hot mass'],['x.services[0].premium=4','site counts'],['ledger.businessError++','businessError']]){
 const r=spawnSync(process.execPath,['--permission','--allow-fs-read=.','--input-type=module','-'],{
 input:script.replace('CORRUPT',change),encoding:'utf8',maxBuffer:64*1024*1024});
 if(change){assert.notEqual(r.status,0);assert.ok(r.stderr.includes(match),r.stderr.slice(0,500));}
 else{assert.equal(r.status,0,r.stderr.slice(0,500));const v=JSON.parse(r.stdout);
 assert.equal(v.rows.length,320);assert.equal(v.snapshots.flat(2).length,28800);assert.equal(v.items.flat().length,6400);}
}
console.log('PASS 320 synthetic rows, 28800 service records, 6400 goods records, 10 rejected mutations');
