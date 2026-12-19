import {base,seeds,plan} from './design.mjs';
import * as market from './market.mjs';
import * as town from './town.mjs';
import {run} from './sim.mjs';

function ok(cond,name){if(!cond)throw new Error('FAIL '+name);}
function near(a,b,t=1e-6){return Math.abs(a-b)<=t;}
function baseO(patch={}){return {...base,seed:seeds[0],...patch};}
const MONTH_KEYS=['teams','seekers','residents','guests','entered','exited','trips','deep','blocked','kg','litres','local','external','cost','fees','convoys','services'];
const LEDGER_KEYS=['start','entrant','end','tripCost','food','delivery','porter','charm','merchantProfit','cashError','stockError','businessError','overweight','earlySales','partialKits','capHits'];
const ITEM_KEYS=['delivered','raw','inputs','exported','waste','stock','localCash','exportCash'];
const SERVICE_KEYS=['count','premium','capacity','want','served','missing','busy','quality','profit'];

export function test(){
 const passed=[];
 const t=(name,fn)=>{fn();passed.push(name);};

 t('split-gross-once',()=>{
  const s=market.splitGross(1000);
  ok(s.gross===1000&&s.market===200&&s.guild===100&&s.total===300&&s.net===700,'split-gross-once');
  ok(near(market.ownerShare,0.7,1e-12),'split-gross-once');
  const z=market.splitGross(0);
  ok(z.net===0&&z.total===0,'split-gross-once');
 });

 t('convoy-limits',()=>{
  const a=market.convoyLimits({convoy:1});
  ok(a.kg===600&&a.litres===1800&&a.cash===16000,'convoy-limits');
  const b=market.convoyLimits({convoy:2},3);
  ok(b.kg===3600&&b.litres===10800&&b.cash===96000,'convoy-limits');
 });

 t('shock-road',()=>{
  const o=baseO({shock:1,exportMode:'fixed'}),p=plan(o);
  ok(market.roadOpen(o,60)&&!market.roadOpen(o,61)&&!market.roadOpen(o,72)&&market.roadOpen(o,73),'shock-road');
  const st=market.createMarket(o,p),qty=p.goods.map(()=>0);qty[1]=10;
  market.deliver(o,p,st,'t1',qty);
  const asks=p.goods.map(()=>[0,0]);asks[1]=[10,1000];
  const r61=market.runConvoy(o,p,st,61,{expectedExternal:asks,externalActual:asks});
  ok(!r61.dispatched&&r61.used===0,'shock-road');
  const r73=market.runConvoy(o,p,st,73,{expectedExternal:asks,externalActual:asks});
  ok(r73.dispatched&&r73.used===1&&r73.profit>0,'shock-road');
 });

 t('convoy-lag-dynamic',()=>{
  const o={exportMode:'dynamic'};
  let s=market.initConvoys(o),counts=[];
  for(let m=1;m<=4;m++){s=market.stepConvoys(o,s,m,{units:10,sold:10,profit:100});counts.push(s.count);}
  ok(counts[0]===1&&counts[1]===1&&counts[2]===2&&counts[3]===3,'convoy-lag-dynamic');
  let s2={count:2,pending:[]},c2=[];
  for(let m=1;m<=4;m++){s2=market.stepConvoys(o,s2,m,{units:10,sold:0,profit:-5});c2.push(s2.count);}
  ok(c2[0]===2&&c2[1]===2&&c2[2]===1&&c2[3]===0,'convoy-lag-dynamic');
 });

 t('convoy-mode-fixed-off',()=>{
  const od={exportMode:'off'};
  let sd=market.initConvoys(od);
  ok(sd.count===0,'convoy-mode-fixed-off');
  sd=market.stepConvoys(od,{count:2,pending:[]},1,{units:10,sold:10,profit:100});
  ok(sd.count===0,'convoy-mode-fixed-off');
  const of={exportMode:'fixed'};
  let sf=market.initConvoys(of);
  for(let m=1;m<=3;m++)sf=market.stepConvoys(of,sf,m,{units:10,sold:10,profit:100});
  ok(sf.count===1,'convoy-mode-fixed-off');
 });

 t('convoy-profit-bounds',()=>{
  const o=baseO(),p=plan(o);
  const stock=p.goods.map(()=>0);stock[0]=500;
  const asks=p.goods.map(()=>[0,0]);asks[0]=[500,1000];
  const a=market.convoyProfit(o,p,stock,asks,1);
  ok(a.profitable&&a.kg<=600+1e-9&&a.litres<=1800+1e-9&&a.cost<=16000&&a.qty[0]===120,'convoy-profit-bounds');
  const stock2=p.goods.map(()=>0);stock2[1]=100;
  const asks2=p.goods.map(()=>[0,0]);asks2[1]=[100,30];
  const b=market.convoyProfit(o,p,stock2,asks2,1);
  ok(!b.profitable&&b.units===0,'convoy-profit-bounds');
 });

 t('local-price-signal',()=>{
  ok(market.localMultiplier(0,10)===2.5,'local-price-signal');
  ok(market.localMultiplier(10,10)===1,'local-price-signal');
  ok(market.localMultiplier(50,10)===0.5,'local-price-signal');
 });

 t('kit-replacement-3',()=>{
  const o=baseO(),p=plan(o),st=market.createMarket(o,p);
  const qty=p.goods.map(()=>0);qty[0]=5;qty[1]=2;qty[12]=1;
  market.deliver(o,p,st,'t1',qty);
  const res=market.craft(o,p,st,[{recipe:'forge_blade',qty:1,budget:300,buyer:'resident'}],{});
  ok(res.done.length===1&&res.rejected.length===0,'kit-replacement-3');
  const take=res.done[0].take;
  ok(take[0]===2&&take[1]===2&&take[12]===1,'kit-replacement-3');
  const c=market.stockCounts(st);
  ok(c[0]===3&&c[1]===0&&c[12]===0,'kit-replacement-3');
 });

 t('kit-no-second-sub',()=>{
  const o=baseO(),p=plan(o),st=market.createMarket(o,p);
  const qty=p.goods.map(()=>0);qty[0]=5;qty[1]=1;qty[12]=1;
  market.deliver(o,p,st,'t1',qty);
  const before=market.stockCounts(st);
  const res=market.craft(o,p,st,[{recipe:'forge_blade',qty:1,budget:300,buyer:'resident'}],{});
  ok(res.done.length===0&&res.rejected.length===1&&res.rejected[0].reason==='missing','kit-no-second-sub');
  const after=market.stockCounts(st);
  ok(after[0]===before[0]&&after[1]===before[1]&&after[12]===before[12],'kit-no-second-sub');
 });

 t('craft-atomic-reject',()=>{
  const o=baseO(),p=plan(o),st=market.createMarket(o,p);
  const qty=p.goods.map(()=>0);qty[0]=1;qty[1]=3;qty[12]=1;
  market.deliver(o,p,st,'t1',qty);
  const before=market.stockCounts(st);
  const res=market.craft(o,p,st,[{recipe:'forge_blade',qty:1,budget:50,buyer:'resident'}],{});
  ok(res.done.length===0&&res.rejected.length===1&&res.rejected[0].reason==='money','craft-atomic-reject');
  const after=market.stockCounts(st);
  ok(after[0]===before[0]&&after[1]===before[1]&&after[12]===before[12],'craft-atomic-reject');
 });

 t('craft-disabled',()=>{
  const o=baseO({craft:0}),p=plan(o),st=market.createMarket(o,p);
  const qty=p.goods.map(()=>0);qty[0]=1;qty[1]=3;qty[12]=1;
  market.deliver(o,p,st,'t1',qty);
  const before=market.stockCounts(st);
  const res=market.craft(o,p,st,[{recipe:'forge_blade',qty:1,budget:300,buyer:'resident'}],{});
  ok(res.done.length===0&&res.rejected[0].reason==='disabled','craft-disabled');
  const after=market.stockCounts(st);
  ok(after[0]===before[0]&&after[1]===before[1],'craft-disabled');
 });

 t('store-zero',()=>{
  const o0=baseO({store:0}),p0=plan(o0),s0=market.createMarket(o0,p0),q= p0.goods.map(()=>0);q[0]=2;
  market.deliver(o0,p0,s0,'t1',q);
  market.endMonth(o0,p0,s0,30);
  ok(market.stockCounts(s0)[0]===0&&s0.items[0].waste===2&&s0.items[0].stock===0,'store-zero');
  const o1=baseO({store:1}),p1=plan(o1),s1=market.createMarket(o1,p1),q1=p1.goods.map(()=>0);q1[0]=2;
  market.deliver(o1,p1,s1,'t1',q1);
  market.endMonth(o1,p1,s1,30);
  ok(market.stockCounts(s1)[0]===2&&s1.items[0].stock===2,'store-zero');
 });

 t('capacity-overflow',()=>{
  const o=baseO(),p=plan(o),st=market.createMarket(o,p,{capacity:{kg:10,litres:100}});
  const qty=p.goods.map(()=>0);qty[0]=3;
  const res=market.deliver(o,p,st,'t1',qty);
  ok(res.accepted===2&&res.overflow===1,'capacity-overflow');
  ok(st.items[0].delivered===3&&st.items[0].waste===1&&market.stockCounts(st)[0]===2,'capacity-overflow');
  market.endMonth(o,p,st,30);
  ok(st.items[0].stock===2&&near(st.items[0].delivered-st.items[0].waste-st.items[0].stock,0,1e-9),'capacity-overflow');
 });

 t('local-budget-imported',()=>{
  const o=baseO(),p=plan(o),st=market.createMarket(o,p,{capacity:{kg:1e9,litres:1e9}});
  const qty=p.goods.map(()=>200);market.deliver(o,p,st,'t1',qty);
  const res=market.localTrade(o,p,st,{residents:42});
  ok(res.gross>0&&res.gross<=13000+1e-6,'local-budget-imported');
  ok(res.bySource.resident>0&&res.bySource.guest>0&&res.bySource.external>0,'local-budget-imported');
  ok(near(res.bySource.resident+res.bySource.guest+res.bySource.external,res.gross,1e-6),'local-budget-imported');
  ok(near(res.fees,res.gross*0.3,1e-6*(1+res.gross)),'local-budget-imported');
 });

 t('local-zero-bust',()=>{
  const o=baseO({local:0,guests:0}),p=plan(o),st=market.createMarket(o,p,{capacity:{kg:1e9,litres:1e9}});
  const qty=p.goods.map(()=>50);market.deliver(o,p,st,'t1',qty);
  const res=market.localTrade(o,p,st,{residents:42});
  ok(res.gross===0&&res.units===0&&res.bySource.resident===0&&res.bySource.guest===0&&res.bySource.external===0,'local-zero-bust');
 });

 t('town-services-contract',()=>{
  const o=baseO({build:0,quality:0,migration:0}),p=plan(o),st=town.createTown(o,p);
  const res=town.stepTown(o,p,st,{groups:[],goods:new Array(p.goods.length).fill(1000)});
  ok(res.services.length===p.services.length&&res.services.length===9,'town-services-contract');
  for(const s of res.services){
   for(const k of SERVICE_KEYS)ok(Number.isFinite(s[k]),'town-services-contract');
   ok(s.count>=0&&s.capacity>=-1e-9&&s.served>=-1e-9&&s.missing>=-1e-9&&s.busy>=-1e-9&&s.quality>=-1e-9,'town-services-contract');
   ok(s.served<=s.capacity+1e-6,'town-services-contract');
   ok(s.premium<=s.count,'town-services-contract');
   ok(near(s.want-s.served,s.missing+s.busy+s.quality,1e-6),'town-services-contract');
  }
 });

 t('town-build-zero',()=>{
  const o=baseO({build:0,quality:1,migration:1}),p=plan(o),st=town.createTown(o,p);
  ok(town.scheduleOpen(o,p,st,'inn',0)===null&&town.scheduleClose(o,p,st,town.activeSites(st,'inn')[0].id)===null,'town-build-zero');
  const groups=Array.from({length:10},()=>({size:10,surfaceDays:30}));
  for(let m=1;m<=4;m++){
   const res=town.stepTown(o,p,st,{groups,goods:new Array(p.goods.length).fill(1000)});
   for(let i=0;i<res.services.length;i++)ok(res.services[i].count===p.sites[i]&&res.services[i].premium===0,'town-build-zero');
  }
 });

 t('town-quality-zero',()=>{
  const o=baseO({quality:0,build:1,migration:0}),p=plan(o),st=town.createTown(o,p);
  const site=town.activeSites(st,'inn')[0];
  ok(town.scheduleUpgrade(o,p,st,site.id,1)===null,'town-quality-zero');
  const groups=Array.from({length:10},()=>({size:10,surfaceDays:30}));
  for(let m=1;m<=4;m++){
   const res=town.stepTown(o,p,st,{groups,goods:new Array(p.goods.length).fill(1000)});
   for(const s of res.services)ok(s.premium===0,'town-quality-zero');
  }
 });

 t('town-upgrade-lag',()=>{
  const o=baseO({quality:1,build:1,migration:0}),p=plan(o),st=town.createTown(o,p);
  const site=town.activeSites(st,'inn')[0];
  ok(site.tier===0,'town-upgrade-lag');
  const pr=town.scheduleUpgrade(o,p,st,site.id,1);
  ok(pr&&pr.readyMonth===st.month+1&&site.tier===0,'town-upgrade-lag');
  town.stepTown(o,p,st,{groups:[],goods:new Array(p.goods.length).fill(100)});
  ok(site.tier===1,'town-upgrade-lag');
 });

 t('town-migration-zero',()=>{
  const o=baseO({migration:0,build:0,quality:0}),p=plan(o),st=town.createTown(o,p);
  for(let m=1;m<=3;m++){
   const res=town.stepTown(o,p,st,{groups:[{size:10,surfaceDays:20}],goods:new Array(p.goods.length).fill(1000)});
   ok(res.residents===42&&res.entered===0&&res.exited===0,'town-migration-zero');
  }
 });

 t('town-guest-zero',()=>{
  const o=baseO({guests:0,build:0,quality:0,migration:0}),p=plan(o),st=town.createTown(o,p);
  const res=town.stepTown(o,p,st,{groups:[],goods:new Array(p.goods.length).fill(1000)});
  ok(res.guests===0,'town-guest-zero');
  const inn=res.services[p.services.indexOf('inn')];
  ok(Math.abs(inn.want)<=1e-9,'town-guest-zero');
 });

 t('town-depot-capacity',()=>{
  const o=baseO(),p=plan(o),st=town.createTown(o,p),cap=town.storageCapacity(st);
  ok(cap.kg===500&&cap.litres===1400,'town-depot-capacity');
  const m=market.createMarket(o,p);
  ok(m.capacity.kg===500&&m.capacity.litres===1400,'town-depot-capacity');
  market.setCapacity(m,100,200);
  ok(m.capacity.kg===100&&m.capacity.litres===200,'town-depot-capacity');
 });

 t('town-group-surface',()=>{
  const o=baseO({build:0,quality:0,migration:0}),p=plan(o),st=town.createTown(o,p);
  const res=town.stepTown(o,p,st,{groups:[{size:10,surfaceDays:0},{size:10,surfaceDays:15}],goods:new Array(p.goods.length).fill(1000)});
  ok(res.groupCosts.length===2&&res.groupCosts[0].total===0&&res.groupCosts[1].total>0,'town-group-surface');
  const sum=res.groupCosts.reduce((a,c)=>a+c.total,0);
  ok(near(sum,res.teamCosts.total,1e-6),'town-group-surface');
 });

 let baseResult=null;
 t('sim-base-contract',()=>{
  const o=baseO(),p=plan(o),r=run(o,p);
  baseResult=r;
  ok(r.monthly.length===240,'sim-base-contract');
  let trips=0,kg=0,recv=0;
  let prevTeams=p.sizes.length;
  for(const m of r.monthly){
   for(const k of MONTH_KEYS)ok(k in m,'sim-base-contract');
   for(const k of MONTH_KEYS)if(k!=='services')ok(Number.isFinite(m[k]),'sim-base-contract');
   ok(m.services.length===9,'sim-base-contract');
   ok(m.teams>=0&&m.seekers>=0&&m.residents>=0&&m.guests>=0&&m.entered>=0&&m.exited>=0,'sim-base-contract');
   ok(m.teams===prevTeams+m.entered-m.exited,'sim-base-contract');
   prevTeams=m.teams;
   ok(m.trips>=m.deep&&m.deep>=0&&m.blocked>=0&&m.kg>=0&&m.litres>=0,'sim-base-contract');
   ok(m.local>=0&&m.external>=0&&m.cost>=0&&m.fees>=0&&m.convoys>=0,'sim-base-contract');
   ok(near(m.fees,0.3*(m.local+m.external),1e-5*(1+m.local+m.external)),'sim-base-contract');
   for(const s of m.services){
    for(const k of SERVICE_KEYS)ok(Number.isFinite(s[k]),'sim-base-contract');
    ok(s.served<=s.capacity+1e-6&&s.premium<=s.count,'sim-base-contract');
    ok(s.missing>=-1e-9&&s.busy>=-1e-9&&s.quality>=-1e-9,'sim-base-contract');
    ok(near(s.want-s.served,s.missing+s.busy+s.quality,1e-6),'sim-base-contract');
   }
   trips+=m.trips;kg+=m.kg;recv+=m.local+m.external;
  }
  ok(trips>0&&kg>0&&recv>0,'sim-base-contract');
  for(const k of LEDGER_KEYS)ok(Number.isFinite(r.ledger[k]),'sim-base-contract');
  ok(r.ledger.start>0&&r.ledger.entrant>=0,'sim-base-contract');
  ok(r.ledger.cashError<1e-3&&r.ledger.stockError<1e-3&&r.ledger.businessError<1e-3,'sim-base-contract');
  ok(r.ledger.overweight>=0&&r.ledger.earlySales>=0&&r.ledger.partialKits>=0&&r.ledger.capHits>=0,'sim-base-contract');
  ok(r.ledger.tripCost+1e-6>=r.ledger.food+r.ledger.delivery+r.ledger.porter+r.ledger.charm,'sim-base-contract');
  ok(r.items.length===p.goods.length&&r.items.length===20,'sim-base-contract');
  let delivered=0;
  for(const it of r.items){
   for(const k of ITEM_KEYS)ok(Number.isFinite(it[k]),'sim-base-contract');
   ok(it.stock>=0&&it.delivered>=0&&it.waste>=0&&it.localCash>=0&&it.exportCash>=0,'sim-base-contract');
   ok(near(it.delivered-it.raw-it.inputs-it.exported-it.waste-it.stock,0,1e-6),'sim-base-contract');
   delivered+=it.delivered;
  }
  ok(delivered>0,'sim-base-contract');
  ok(r.examples.length>=1&&r.examples.length<=3,'sim-base-contract');
  ok(r.examples.every(x=>typeof x==='string'&&x.length>0&&x.length<300),'sim-base-contract');
  ok(r.examples.some(x=>x.includes('тряд')||x.includes('Обоз')),'sim-base-contract');
 });

 let quickA=null,quickB=null,quickTag=null;
 t('sim-determinism',()=>{
  const o=baseO({months:6}),p=plan(o),o2={...o},p2=plan(o2);
  quickA=run(o,p);quickB=run(o2,p2);
  ok(JSON.stringify(quickA)===JSON.stringify(quickB),'sim-determinism');
  ok(quickA.monthly.length===6,'sim-determinism');
 });

 t('sim-tag-ignored',()=>{
  const o=baseO({months:6}),p=plan(o),ot={...o,tag:'other-world'},pt=plan(ot);
  ok(JSON.stringify(p)===JSON.stringify(pt),'sim-tag-ignored');
  quickTag=run(ot,pt);
  ok(JSON.stringify(quickA)===JSON.stringify(quickTag),'sim-tag-ignored');
 });

 t('sim-immutable-input',()=>{
  const o=baseO({months:6}),p=plan(o),ot={...o,tag:'other-world'},pt=plan(ot);
  const so=JSON.stringify(o),sp=JSON.stringify(p),st=JSON.stringify(ot),spt=JSON.stringify(pt);
  run(o,p);run(ot,pt);
  ok(JSON.stringify(o)===so&&JSON.stringify(p)===sp&&JSON.stringify(ot)===st&&JSON.stringify(pt)===spt,'sim-immutable-input');
 });

 t('sim-export-off',()=>{
  const o=baseO({exportMode:'off',months:6}),p=plan(o),r=run(o,p);
  ok(r.monthly.every(m=>m.convoys===0&&m.external===0),'sim-export-off');
  ok(r.items.every(it=>it.exported===0)&&r.ledger.merchantProfit===0,'sim-export-off');
 });

 t('sim-no-craft',()=>{
  const o=baseO({craft:0,months:6}),p=plan(o),r=run(o,p);
  ok(r.items.every(it=>it.inputs===0),'sim-no-craft');
  ok(r.ledger.partialKits===0,'sim-no-craft');
 });

 t('sim-store-zero',()=>{
  const o=baseO({store:0,months:4}),p=plan(o),r=run(o,p);
  ok(r.items.every(it=>it.stock===0),'sim-store-zero');
  ok(r.ledger.stockError<1e-3,'sim-store-zero');
 });

 t('sim-fixed-sites',()=>{
  const o=baseO({build:0,migration:0,quality:1,months:6}),p=plan(o),r=run(o,p);
  for(const m of r.monthly){
   ok(m.residents===42,'sim-fixed-sites');
   for(let i=0;i<m.services.length;i++)ok(m.services[i].count===p.sites[i]&&m.services[i].premium===0,'sim-fixed-sites');
  }
 });

 ok(passed.length>=22&&new Set(passed).size===passed.length,'unique-count');
 return passed;
}
