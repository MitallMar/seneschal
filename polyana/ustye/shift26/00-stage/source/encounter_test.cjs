const {visit,signal,choices,resolve,describe}=require('./encounter.js');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const base=path.resolve(__dirname,'..','frames',process.argv[2]||'field01');
const poses=JSON.parse(fs.readFileSync(path.join(base,'positions.json'),'utf8'));
let qty=0,ends=0,seen=new Set;
function run(s){
 qty++;
 const [res,title,body,hint]=describe(s);
 assert.ok(title&&body);
 seen.add(res);
 for(const tag of [res,res+'_32']){
   assert.ok(poses['p'+s.place][tag]);
   assert.ok(fs.statSync(path.join(base,'p'+s.place+'_'+tag+'.png')).size>0);
 }
 if(s.phase==='end'){assert.equal(choices(s).length,0);ends++;return}
 for(const [name] of choices(s)){
   let dst=resolve(s,name);
   assert.equal(s.place,dst.place);
   assert.equal(s.sign,dst.sign);
   assert.ok(dst.time<=1&&dst.history.length<=5);
   if(name==='cross')assert.equal(dst.initiative,s.place?'enemy':'');
   if(name==='flank')assert.equal(dst.initiative,'party');
   if(name==='scout')assert.ok(!choices(dst).some(a=>a[0]==='scout'));
   if(!s.place)assert.ok(!['target','trace','danger'].includes(hint));
   run(dst)
 }
}
for(let p=0;p<4;p++)for(let n=0;n<10;n++){
 let old=-1;
 for(let k=0;k<3;k++){
   let x=visit(p,n,k);
   assert.ok(signal(x)>=old);old=signal(x);
   run(x)
 }
}
assert.equal(signal(visit(2,4,0)),0);
assert.equal(signal(visit(2,4,1)),1);
assert.equal(signal(visit(2,4,2)),2);
assert.throws(()=>resolve(visit(), "finish"));
console.log({qty,ends,frames:seen.size});
