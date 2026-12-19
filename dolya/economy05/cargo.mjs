// Separate expedition sketch. All masses in grams, packed volumes in millilitres.
// Values are hypotheses, independent of the legacy unit of trade in sim.mjs.
import assert from 'node:assert/strict';
import {prices} from './design.mjs';
export const gear={
  rope50:[5000,9000], hooks:[3000,3000], tools:[4000,6000],
  lamps:[2000,3000], medical:[1000,2000], wards:[1000,1000], cooking:[2000,4000]
};
const sum=items=>items.reduce(([g,v],[m,l])=>[g+m,v+l],[0,0]);
const times=([g,v],n)=>[g*n,v*n];
const subtract=(a,b)=>sum([a,times(b,-1)]);
export function expedition({n=6,days=4,turn=days/2,coils=2,rigs=[],waterEvery=1,
    foodEvery=days,reserve=1,load=32000,worn=14000,pack=25000,water=4000,ration=900}={}){
  for(const x of [n,days,turn,waterEvery,foodEvery,coils,load,worn,pack,water,ration])
    assert.ok(Number.isInteger(x)&&x>0);
  assert.ok(turn<days&&coils>=2&&Number.isInteger(reserve)&&reserve>=0);
  for(const [install,recover] of rigs)
    assert.ok(Number.isInteger(install)&&Number.isInteger(recover)&&install>=0&&install<turn&&recover>=turn&&recover<days);
  assert.ok(rigs.length<=coils);
  const {rope50,...common}=gear;
  const capacity=times([load-worn,pack],n);
  const perDay=sum([times([ration,1400],n),[500,600]]);
  const liquid=times([water,water],n);
  const legs=[];
  for(let day=0;day<days;day++){
    // Start of a day, after resupply. Count full coils before rigging and after recovery.
    const left=rigs.filter(([i,j])=>i<day&&day<j).length;
    const until=k=>Math.min(k-day%k,days-day)+reserve;
    const supplies=sum([times(perDay,until(foodEvery)),times(liquid,until(waterEvery))]);
    const fixed=sum([...Object.values(common),times(rope50,coils-left)]);
    const [g,ml]=subtract(capacity,sum([fixed,supplies]));
    legs.push({day:day+1,back:day>=turn,g,ml,left});
  }
  const returning=legs.filter(l=>l.back);
  const feasible=legs.every(l=>l.g>=0&&l.ml>=0);
  return {legs,feasible,grams:feasible?Math.min(...returning.map(l=>l.g)):0,
    ml:feasible?Math.min(...returning.map(l=>l.ml)):0};
}
// Available stock, actual buyer limits, packed weight and volume, price at sale, work per parcel.
const stock=[
  {id:'ore',available:8,orders:6,g:5000,ml:3000,price:110,minutes:20},
  {id:'fungi',available:7,orders:5,g:1000,ml:9000,price:50,minutes:10},
  {id:'nut',available:1,orders:1,g:100,ml:150,price:prices.nut,minutes:5}
];
export function choose(route,items=stock,minutes=120){
  if(!route.feasible)return null;
  let best={gross:-1};
  function visit(i,g,ml,time,gross,basket){
    if(i===items.length){
      if(gross>best.gross)best={gross,afterFees:gross*(100-prices.guild-prices.owner)/100,g,ml,time,basket};
      return;
    }
    const a=items[i];
    for(let k=0;k<=Math.min(a.available,a.orders);k++){
      if(g+k*a.g>route.grams||ml+k*a.ml>route.ml||time+k*a.minutes>minutes)break;
      visit(i+1,g+k*a.g,ml+k*a.ml,time+k*a.minutes,gross+k*a.price,{...basket,[a.id]:k});
    }
  }
  visit(0,0,0,0,0,{});
  return best;
}
const checks={
  normal:{},extra:{coils:3},hanging:{rigs:[[0,3]]},dry:{waterEvery:4},
  five:{n:5},twoDays:{days:2,waterEvery:2},ten:{days:10},twenty:{days:20},
  cached:{days:20,foodEvery:4},tight:{pack:20000},heavy:{worn:18000}
};
const cases=Object.fromEntries(Object.entries(checks).map(([k,v])=>[k,expedition(v)]));
assert.deepEqual(cases.normal.legs.map(l=>l.g),[7500,13400,19300,25200]);
assert.equal(cases.normal.ml,38000);
assert.equal(cases.extra.legs[0].g,2500);
assert.equal(cases.hanging.grams,24300);
assert.equal(cases.hanging.legs.at(-1).left,0);
assert.equal(cases.dry.legs[0].g,-64500);
assert.equal(cases.twenty.legs[0].g,-86900);
assert.equal(cases.cached.grams,7500);
assert.equal(cases.tight.feasible,false);
assert.equal(choose(cases.dry),null);
assert.deepEqual(choose(cases.normal),{gross:720,afterFees:504,g:18100,ml:36150,time:95,basket:{ore:3,fungi:3,nut:1}});
assert.equal(choose(cases.extra).gross,560);
assert.equal(choose(cases.hanging).gross,830);
assert.throws(()=>expedition({coils:1}));
assert.equal(expedition({days:4,waterEvery:2}).feasible,false);
assert.equal(choose(cases.normal,stock,0).gross,0);
assert.equal(choose(cases.normal,stock.map(x=>({...x,orders:0}))).gross,0);
for(const [k,v] of Object.entries(cases))console.log(k,v.legs[0].g,v.legs[0].ml,v.grams,v.ml,JSON.stringify(choose(v)));
