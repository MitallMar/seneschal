// Planning check, not a population forecast. One party returns together.
import assert from 'node:assert/strict';
export function demand(parties, visitors=0){
  let beds=visitors,people=0,meals=0,repairs=0;
  for(const a of parties){
    if(!a.inTown)continue;
    people+=a.size;
    beds+=Math.max(0,a.size-(a.privateBeds??0));
    meals+=a.tavernGuests??a.size;
    if(a.returned)repairs+=a.repairOrders??0;
  }
  return {people,beds,meals,repairs};
}
// Exact occupancy distribution for independent phases of expedition cycles.
export function distribution(parties){
  let d=[1];
  for(const {size,home,period} of parties){
    const p=home/period, next=Array(d.length+size).fill(0);
    d.forEach((v,i)=>{next[i]+=v*(1-p);next[i+size]+=v*p});
    d=next;
  }
  return d;
}
function stats(d,capacity){
  let cumulative=0,mean=0,over=0,unserved=0,median,p95;
  d.forEach((v,i)=>{
    mean+=v*i;cumulative+=v;
    if(cumulative>=.5&&median===undefined)median=i;
    if(cumulative>=.95&&p95===undefined)p95=i;
    if(i>capacity){over+=v;unserved+=(i-capacity)*v}
  });
  assert(Math.abs(cumulative-1)<1e-10);
  return [mean,median,p95,over*100,unserved].map(x=>+x.toFixed(2));
}
const crew=(n,size,home=1,period=3)=>Array.from({length:n},()=>({size,home,period}));
const mixed=n=>[...crew(n/2,5),...crew(n/2,10)];
const ten=mixed(10);
const d=distribution(ten);
// Independent check by enumeration of all 1,024 return combinations.
const ref=Array(76).fill(0);
for(let mask=0;mask<1024;mask++){
  let prob=1,count=0;
  ten.forEach(({size},i)=>{if(mask&(1<<i)){prob/=3;count+=size}else prob*=2/3});
  ref[count]+=prob;
}
assert(d.every((p,i)=>Math.abs(p-ref[i])<1e-10));
assert.deepEqual(demand([{size:5,inTown:true,privateBeds:5,returned:true,repairOrders:2},{size:8,inTown:false}],3),
 {people:5,beds:3,meals:5,repairs:2});
assert.equal(demand(ten.map(x=>({...x,inTown:true}))).beds,75);
assert.equal(demand([]).beds,0);
console.log('teams size capacity mean median p95 shortagePct unmetBedsPerNight');
for(const n of [10,20,50])for(const size of [5,7.5,10]){
 const arr=size===7.5?mixed(n):crew(n,size);
 for(const capacity of n===10&&size===7.5?[20,30,40,45,50]:[30])
  console.log(n,size,capacity,...stats(distribution(arr),capacity));
}
console.log('Half of each cycle in town, mixed',stats(distribution(ten.map(x=>({...x,period:2}))),30));
