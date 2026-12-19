// Copper. A month has 30 days. Prices and experimental assumptions in BUDGET.md.
export const people={
  N:{dependants:0,other:0,bed:2.5,house:0,beer:3,fun:2,gear:3,send:10},
  V:{dependants:90,other:40,bed:0,house:10,beer:8,fun:4,gear:10,send:15},
  C:{dependants:120,other:60,bed:0,house:20,beer:10,fun:6,gear:20,send:20}
};
export const parties={
  young:{roles:'NNNN',field:20,days:30,trips:10,hire:0,repair:30,supply:0,transport:0,load:1200},
  regular:{roles:'NNVVC',field:20,days:30,trips:2,hire:0,repair:40,supply:60,transport:20,load:2200},
  deep:{roles:'VVVVC',field:30,days:41,trips:1,hire:1,repair:80,supply:120,transport:40,load:3600}
};
export function personal(role,field,days=30,o={}){
  const p=people[role],m=days/30,h=days-field;
  const food=2*h, bed=(o.freeBed?0:p.bed)*h, housing=p.house*m;
  const family=Math.max(0,p.dependants-p.other)*m*(o.family??1);
  const remit=p.send*m*(o.remit??1), leisure=(p.beer+p.fun)*m*(o.leisure??1);
  const kit=p.gear*m*(o.gear??1);
  const hard=food+bed+housing+family;
  return {food,bed,housing,family,remit,leisure,kit,hard,full:hard+remit+leisure+kit};
}
export function budget(type,o={}){
  const a=parties[type],n=a.roles.length,heads=n+a.hire,rate=30/a.days;
  const shares=n+1,fee=o.fee??.3;
  const personalCosts=Array.from(a.roles,r=>personal(r,a.field,a.days,o));
  const food=2*heads*a.field, wage=20*a.hire*a.field;
  const expedition=food+wage+a.repair*(o.repair??1)+a.supply+a.transport;
  const sum=k=>personalCosts.reduce((s,x)=>s+x[k],0);
  const max=k=>Math.max(...personalCosts.map(x=>x[k]));
  const pooling=(expedition+sum('full'))/(1-fee);
  const equal=(expedition+max('full')*shares)/(1-fee);
  const gross=a.load, pot=(gross*(1-fee)-expedition)/shares;
  const idle=Array.from(a.roles,r=>personal(r,0,30,o));
  return {n,heads,shares,fee,rate,personalCosts,idle,food,wage,expedition,deposit:20*heads,
    pooledMonthly:pooling*rate,equalMonthly:equal*rate,hardMonthly:(expedition+sum('hard'))*rate/(1-fee),
    equalCycle:equal,full:sum('full'),hard:sum('hard'),pot,gross,
    lowest:pot-max('full'),monthLoad:gross*rate};
}
export const base={teams:50,months:120,k:20,sub:.35,store:3,shop:1,mix:1,
 exportRate:.6,lag:2,discount:.7,reserve:6,review:3,budget:80000,exit:1,adaptive:1,
 fee:.30,freeBed:0,family:1,remit:1,leisure:1,gear:1,repair:1,
 aid:1,injury:1,bribe:0,loan:0,scale:1,split:0,composition:'mixed'};
export const seeds=[1847,7051,11903,24407,39301];
export function* cases(){
 for(const seed of seeds){
  const row=(tag,o)=>({...base,...o,seed,tag});
  for(const teams of [25,50,100])for(const budget of [40000,80000,160000])
   for(const exportRate of [0,.6])for(const split of [0,1])yield row('grid',{teams,budget,exportRate,split});
  for(const composition of ['young','regular','deep'])for(const split of [0,1])for(const exportRate of [0,.6])
   yield row('crew',{composition,split,exportRate});
  for(const [key,vs] of Object.entries({fee:[.2,.28],freeBed:[1],family:[0,1.5],remit:[0],leisure:[0,2],
   gear:[0,2],repair:[.5,2],aid:[0,2],injury:[0,2],bribe:[1],loan:[1],scale:[.5,1.5],
   store:[0,6],sub:[0,1],shop:[0,2],mix:[0],reserve:[2,12],review:[1,6],lag:[6],discount:[.5,.85],
   months:[240],k:[5,80],exit:[0],adaptive:[0]}))
   for(const value of vs)yield row(key,{[key]:value});
  for(const exit of [0,1])for(const adaptive of [0,1])for(const exportRate of [0,.6])
    if((!exportRate&&(!exit||!adaptive))||(exportRate&&!exit&&!adaptive))yield row('reaction',{exit,adaptive,exportRate});
  yield row('closed',{budget:0,exportRate:0});
  yield row('empty',{teams:0});
 }
}
export function layout({k}){
  const sites=[], weights=Array(k).fill(0);
  for(let f=0;f<5;f++) for(let i=0;i<16;i++){
    const id=16*f+i, zone=(i+Math.floor(i/4)+f)%4;
    const good=f*(k/5)+((i*5+3*f)%16)%(k/5);
    const growth=2*[.46,.36,.28,.21,.19][f]*[.8,1.2,1.15,.85][zone];
    const price=2000; // one equivalent lot, not one stone
    weights[good]+=1/80;
    sites.push({id,f,zone,good,growth,cap:growth*[5,9,15,24,36][f]/2,price});
  }
  return {sites,weights};
}
export function plan(o){
  const types=['young','regular','deep'];
  return {world:layout(o),accounts:Object.fromEntries(types.map(t=>[t,budget(t,o)])),
    roster:Array.from({length:o.teams},(_,i)=>o.composition==='mixed'?['young','regular','deep','regular','young'][i%5]:o.composition)};
}
