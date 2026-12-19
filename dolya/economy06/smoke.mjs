import {base,route,plan,goods,pack,kit,cases,prices} from './design.mjs';
import assert from 'node:assert/strict';
const all=[...cases()];
assert.equal(all.length,320);
assert.equal(new Set(all.map(x=>[x.tag,x.seed].join('/'))).size,320);
assert.equal(new Set(goods.map(x=>x.id)).size,20);
assert.equal(goods[1].price*10,prices.ore);
if(process.argv[2]){
 const {pathToFileURL}=await import('node:url');
 const {price}=await import(pathToFileURL(process.argv[2]));
 for(const [k,v] of Object.entries(prices))assert.equal(v,price[k],k);
}
for(const [n,opt,z,g,v] of [[6,{},1,19300,38000],[6,{coils:3},1,14300,29000],
 [6,{},3,7500,20000],[6,{cache:0},3,0,0],[6,{waterEvery:2},1,0,0],[5,{},1,12000,25200]]){
 const r=route({...base,...opt},n,z);assert.deepEqual([r.grams,r.ml],[g,v]);
}
let checks=0;
for(const o of all.filter(x=>x.seed===1847)){
 const p=plan(o),stock=goods.map(()=>9),quotes=p.goods.map(x=>[2,x.price,0]);
 for(let n=5;n<=10;n++)for(let z=0;z<4;z++){
   const r=route(o,n,z),a=pack(o,p.goods,r,stock,quotes);
   for(const [k,lim] of [['g','grams'],['ml','ml'],['minutes','minutes']]){
    assert.equal(a[k],a.qty.reduce((s,v,i)=>s+v*p.goods[i][k],0));assert.ok(a[k]<=r[lim]);
   }
   a.qty.forEach((v,i)=>assert.ok(!v||r.feasible&&v<=9&&p.goods[i].life>r.turn));
   assert.ok(a.minutes>0||!r.feasible||!goods.some(x=>x.g<=r.grams&&x.ml<=r.ml&&x.life>r.turn));
   checks++;
 }
}
const s=goods.map(()=>0);s[4]=2;s[5]=5;s[12]=1;
const before=s.slice();assert.equal(kit(goods,s,[[4,3],[12,2]],.35),null);
const use=kit(goods,s,[[4,3],[12,1]],.35);
assert.deepEqual(use.filter(Boolean),[2,1,1]);assert.deepEqual(s,before);
assert.equal(kit(goods,s,[[4,3]],0),null);
console.log('PASS',checks,'loads, 6 route anchors, kit atomicity and 320 cases',process.argv[2]?Object.keys(prices).length+' prices':'');
