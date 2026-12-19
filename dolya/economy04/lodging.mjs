import {strict as assert} from 'node:assert';
import {base,parties,seeds,plan} from './design.mjs';
import {run} from './sim.mjs';
import {price} from '../world/prices.mjs';
const sum=a=>a.reduce((x,y)=>x+y,0);
const mean=a=>sum(a)/a.length;
const round=n=>+n.toFixed(2);
const eq=(a,b)=>assert(Math.abs(a-b)<.0001,[a,b].join(' vs '));
const profiles={old:null,inn:[3,0],lease:[3,150],low:[2.5,0],high:[4,0]};
function stay(o,mode){
  const p=plan(o);
  if(!profiles[mode])return p;
  const [meal,rent]=profiles[mode];
  for(const [type,acc] of Object.entries(p.accounts)){
    const {days,field}=parties[type];
    for(const idle of [true,false]){
      for(const row of idle?acc.idle:acc.personalCosts){
        const period=idle?30:days, town=idle?30:days-field;
        if(idle)row.initialHard=row.hard;
        // Only the seeker's board and lodging change. Family support stays intact.
        row.food=town*meal;
        row.bed=rent?0:town*price.bed;
        row.housing=rent*period/30/acc.n;
        row.hard=row.family+row.bed+row.housing+row.food;
        row.full=row.hard+row.leisure+row.kit+row.remit;
      }
    }
  }
  return p;
}
const init=plan(base);
const capital=sum(init.roster.map(t=>{const a=init.accounts[t];return a.deposit+a.expedition+base.reserve*sum(a.idle.map(x=>x.hard))}));
for(const mode in profiles){
 const acc=stay(base,mode).accounts.regular;
 const personal=sum(acc.personalCosts.map(x=>x.full));
 console.log(mode,'regular active/idle',personal,sum(acc.idle.map(x=>x.full)),'gross pooled/equal',
  round((acc.expedition+personal)/.7),round((acc.expedition+acc.shares*Math.max(...acc.personalCosts.map(x=>x.full)))/.7));
}
eq(sum(stay(base,'inn').accounts.regular.personalCosts.map(x=>x.food+x.bed)),275);
eq(sum(stay(base,'lease').accounts.regular.idle.map(x=>x.food+x.housing)),600);
function simulate(mode,budget,split,seed,exportRate){
 const o={...base,budget,split,seed,exportRate};
 const r=run(o,stay(o,mode)).metrics;
 eq(r.start,capital);
 eq(r.broke+r.changed+r.alive,50);
 eq(r.harvested,r.raw+r.inputs+r.exported+r.wasted+r.inventory);
 eq(r.stockError+r.cashError,0);
 const gross=r.rawCash+r.inputCash+r.exportCash;
 eq(r.fees,gross*.3);
 const net=gross-r.fees-r.travel-r.hard-r.leisure-r.gear-r.remit-r.rent-r.care-r.aidCash-r.bribes-r.interest;
 eq(r.end-r.start,net);
 if(!exportRate)eq(r.exportCash,0);
 return {...r,gross,net};
}
console.log('profile budget split aliveWithout aliveWith difference[min,max] wins grossExportPct netDiff netWins profitableWithout profitableWith');
for(const mode in profiles)for(const budget of [40000,80000,160000])for(const split of [0,1]){
 const [x,y]=[0,.6].map(rate=>seeds.map(seed=>simulate(mode,budget,split,seed,rate)));
 const avg=(rs,k)=>round(mean(rs.map(r=>r[k])));
 const delta=k=>y.map((r,i)=>r[k]-x[i][k]);
 const d=delta('alive'),cash=delta('net');
 console.log(mode,budget,split,avg(x,'alive'),avg(y,'alive'),[Math.min(...d),Math.max(...d)].join(':'),d.filter(v=>v>0).length,
  round(100*avg(y,'exportCash')/avg(y,'gross')),round(mean(cash)),cash.filter(v=>v>0).length,avg(x,'profitable'),avg(y,'profitable'));
}
