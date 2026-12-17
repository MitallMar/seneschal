// Перебор всех планов. Запуск из любой папки, без внешних пакетов.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {runInNewContext} from 'node:vm'
const script=readFileSync(new URL('model.js',import.meta.url),'utf8')
const game=runInNewContext(script+'\n;game',{})
const plan=x=>({...game.defaults(),...x})
let total=0,noCash=0,noTeam=0,open=0,deeps=0,cases=0,sure=0,both=0,wound=0
let low=1e9,high=-1e9
const complete=[]
for(const deep of [false,true])for(const guide of [0,1])for(const cart of [0,1,2,3])
for(const deal of [0,1,2,3])for(const charm of [false,true]){
 const z=Object.freeze({deep,guide,cart,deal,charm})
 const a=game.analyze(z)
 total++
 const spent=[0,6,12,8][cart]+[0,0,2,4][deal]+4*guide+4*Number(charm)
 const held=deal===1?8:0
 assert.equal(a.free,20-spent-held)
 if(a.stop){
   if(a.free<0)noCash++
   else {noTeam++;assert.ok(a.base.some((v,i)=>v<a.need[i]))}
   assert.equal(game.run(z,0,0).blocked,a.stop)
   continue
 }
 assert.equal(a.outcomes.length,25)
 open++;if(deep)deeps++
 let pass=0,seal=0,inj=0
 for(let e=0;e<5;e++)for(let j=0;j<5;j++){
   const o=game.run(z,e,j)
   cases++
   assert.deepEqual(o,a.outcomes[e*5+j])
   const v=o.harvest+o.reported
   assert.equal(o.owner+o.main+o.local+o.keep,v)
   assert.equal(4*o.hiredShare+2*o.freeShare,o.keep)
   assert.equal(4*o.hiredShare,o.harvest*70/100)
   assert.equal(2*o.freeShare,o.reported*70/100)
   for(const k of ['hiredShare','freeShare'])assert.ok(o[k]>=a[k][0]&&o[k]<=a[k][1])
   assert.equal(o.local+o.main,v/10)
   assert.equal(o.progress,88+v/25)
   assert.equal(o.ok,v>=300)
   assert.equal(o.balance,a.free+held+o.local-12-o.rescue)
   assert.equal(o.advance,Math.max(0,-o.balance))
   assert.equal(o.reported,deal===3||(deal===0&&j===0)?50:100)
   assert.ok(Number.isInteger(o.balance)&&Number.isFinite(o.progress))
   assert.equal(o.rescue,o.failed===2&&cart!==0?6:0)
   if(!deep){assert.equal(o.harvest,cart===2?250:200);assert.ok(!o.stamped)}
   if(o.stamped){assert.ok(deep);assert.ok(o.harvest>=250)}
   if(o.failed>=0){assert.ok(!o.stamped);assert.equal(o.harvest,150)}
   if(o.ok)pass++
   if(o.stamped)seal++
   if(o.failed===2)inj++
   low=Math.min(low,o.balance);high=Math.max(high,o.balance)
 }
 assert.equal(a.success,pass*4);assert.equal(a.seal,seal*4);assert.equal(a.hurt,inj*4)
 if(a.success===100)sure++
 if(a.both===100){both++;complete.push([cart,deal,guide,charm,a.net.join('–')])}
 if(inj)wound++
}
assert.equal(total,128);assert.equal(open,88);assert.equal(both,2)
assert.deepEqual([cases,noCash,noTeam,deeps,sure,low,high],[2200,14,26,31,35,-6,26])
assert.equal(noCash+noTeam+open,total)
const baseline=plan({})
assert.equal(game.run(baseline,0,0).progress,98)
assert.equal(game.run(plan({deal:1}),0,0).progress,100)
assert.equal(game.run(plan({deal:1}),0,0).balance,26)
const test=plan({deep:true,deal:3})
assert.equal(game.plan(test).stop,'')
assert.match(game.plan({...test,guide:1}).stop,/вынос 4/)
assert.equal(game.plan({...test,guide:1,cart:3}).stop,'')
const options=[{}, {deal:1},{cart:2},{deep:true,cart:1,charm:true},{deep:true,cart:3,deal:3,charm:true},{deep:true,cart:2,deal:3,charm:true}]
console.log({total,open,noCash,noTeam,cases,deeps,sure,both,wound,low,high,complete})
console.table(options.map(opt=>{
 const a=game.analyze(plan(opt))
 const r=game.run(plan(opt),0,0)
 return {cost:a.cost,free:a.free,plan:a.success,seal:a.seal,wound:a.hurt,balance:a.net.join('–'),start:r.progress,after:r.balance}
}))
console.log('OK · доли, пороги, отказ, залог, сроки расчёта, повторяемость и прогноз')
