// Run with Node.js. No network, dependencies or game files.
import { readFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';
import { runInNewContext } from 'node:vm';

const doc = readFileSync(new URL('./ledger.html', import.meta.url), 'utf8');
const model = doc.match(/<script>([\s\S]*?)<\/script>/)[1];
const book = runInNewContext(model + '\nledger', {}, {timeout: 1000});
const test = (deep, coins, extra={}) =>
  book({deep, gross:coins*80, rule:'both', lost:false, rest:deep ? 11 : 1, delay:0, ...extra});
const small = test(false,6);
assert.deepEqual([small.food,small.onReturn,small.gross,small.entry,small.tax,small.pool,
  small.share,small.pot,small.home,small.net,small.next].map(v=>v/4),[16,3,120,96,36,65,13,13,2,11,109]);
assert.equal(test(false,3).pot/4,5);
assert.equal(test(false,3).share/4,4.5);
assert.equal(test(false,0).pool/4,-19);
assert.equal(test(false,0,{delay:90}).cycle,3);
assert.equal(test(false,6,{lost:true}).pool/4,-15);
for(const [rule,left] of [['both',70],['after',72],['within',80]]){
  const x = test(true, 100, {rule});
  assert.equal((x.gross-x.tax)/80,left);
}
for (const [price, pool, net] of [[80,-4,-22],[120,24,58],[180,66,198],[240,108,338]]) {
  const x = test(true,price);
  assert.equal(x.cycle,41);
  assert.equal(x.pool/80,pool);
  assert.equal(x.net/4,net);
}
const deferred = test(true,180,{delay:10});
assert.deepEqual([deferred.gap/80,deferred.next/80,deferred.cycle],[78,47,41]);
const long = test(true,180,{delay:90});
assert.deepEqual([long.net/4,long.cycle],[40,120]);

// Compare independent cash-flow identities for every slider price and fee schedule.
let cases=0;
for(const deep of [false,true])for(const rule of ['both','after','within'])
for(const lost of [false,true])for(const delay of [0,10,30,90])
for(let step=0;step<=(deep?1200:60);step++){
  const x = test(deep,step/4,{rule,lost,delay});
  assert.equal(x.next, x.cash+(x.wait?x.gross:0)-x.members*x.share);
  assert.equal(x.next-x.entry, x.pot+Math.min(0,x.pool));
  assert.equal(x.gross, x.tax+x.spent+x.pool);
  assert.equal(x.tax, x.guild+x.owner);
  assert.equal(x.share*x.members+x.pot, Math.max(0,x.pool));
  assert(x.pot>=x.share && x.pot-x.share<=x.members);
  assert.equal(x.net+x.home,x.share);
  assert.equal(x.cycle, x.days+Math.max(deep?11:1,step?delay:0));
  assert.equal(x.gap, Math.max(0,-x.cash));
  assert(Object.values(x).every(Number.isSafeInteger));
  cases++;
}
console.log('Ledger cases:',cases);

// Separate checks on the historical records. Work in twentieths of a lik.
const income = 345*20+12+20*(248+154+70+176+54+24);
const expense = 25*20+16+36*20+6+(22+17+7+12+5+11+8+38+12+1)*20+4;
assert.deepEqual([income/20,expense/20,(income-expense)/20],[1071.6,195.3,876.3]);
assert.equal((income-expense-83*20*10.5)/20,4.8);
assert.equal((5*36+54+24)/10,25.8);
assert.equal((248+154+70+176+54+24)/20,36.3);
assert.equal((22*(8-5)*(20-1)-22*20)/20,40.7);
assert.equal((27*5+20*(26+4+4+1+4+1)+6+18+12)/20,48.55);
assert.equal(92+22+9+6+14+1,144);
assert.equal((450-90-45-90)/6,37.5);
assert.equal(40+10+4+8+3+4+4+8+8+2+20,111);
assert.equal(Math.ceil((60+6*(4*41+2*11)/20)*100/0.7),16543);
console.log('Historical ledgers and continuous threshold OK');

// The illustrative eight-tier curve in FIELD.md. Quarter of a hundredth per unit.
const dose = (days,ascending=false) =>
  days.reduce((sum,n,i)=>sum+n*[2,4,7,12,24,40,62,110][i]*(ascending?3:4),0);
const route = (down,up)=>(dose([...down,5])+dose(up,true))/400;
const short=[1,1,1,2,2,2,2], up=[2,2,2,2,2,2,2];
assert.equal(route(short,up),10.655);
assert.equal(route([1,1,2,2,2,3,3],up),11.745);
assert.equal(route(short,short),10.5575);
assert.equal(dose([30])/400,.6);
console.log('Illustrative recovery cases OK');
