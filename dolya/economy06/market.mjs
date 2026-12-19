import {kit} from './design.mjs';

// Рынок Устья: конечный местный спрос, запасы, рецепты, обозы и вывоз.
export const CONVOY={kg:600,litres:1800,cash:16000,fee:0.2,guild:0.1,lag:2,min:0,max:6,freight:600};
export const LOCAL_BASE=20000;
export const LOCAL_SPLIT={raw:0.65,craft:0.35};
export const GROUP_WEIGHT={resident:0.6,guest:0.25,external:0.15};
export const GROUPS=['resident','guest','external'];
export const EXPORT_FACTOR=1.6;
export const LOCAL_WANT=[60,90,8,2,120,70,45,5,90,30,8,4,100,50,10,2,80,15,3,1];
export const EXTERNAL_WANT=[40,60,8,3,50,25,15,4,30,12,5,4,30,20,8,3,60,15,4,1];
export const RECIPES=[
 {id:'forge_blade',name:'Клинок',site:'forge',work:2,cost:30,value:300,need:[[1,3],[0,1],[12,1]]},
 {id:'forge_mail',name:'Кольчуга',site:'forge',work:4,cost:90,value:1000,need:[[1,4],[0,2],[13,1]]},
 {id:'alchemy_tincture',name:'Настойка',site:'alchemy',work:2,cost:20,value:220,need:[[4,1],[5,1],[12,1]]},
 {id:'alchemy_elixir',name:'Эликсир',site:'alchemy',work:3,cost:45,value:650,need:[[7,1],[11,1],[12,1]]},
 {id:'charm_ward',name:'Оберег',site:'mage',work:1,cost:25,value:340,need:[[17,1],[14,1],[16,1]]},
 {id:'special_dish',name:'Особое блюдо',site:'tavern',work:2,cost:15,value:280,need:[[8,1],[4,1],[13,1]]}
];
export const ownerShare=1-CONVOY.fee-CONVOY.guild;
const SITE_INDEX={inn:0,tavern:1,forge:2,shop:3,depot:4,healer:5,mage:6,alchemy:7,supply:8};
const SITE_CAP={inn:12,tavern:600,forge:20,shop:100,depot:250,healer:12,mage:6,alchemy:12,supply:60};

export function splitGross(gross){
 const g=Math.max(0,Number.isFinite(gross)?gross:0),market=g*CONVOY.fee,guild=g*CONVOY.guild;
 return {gross:g,market,guild,total:market+guild,net:g-market-guild};
}
export function siteCapacity(p,site){
 const i=SITE_INDEX[site];
 return i==null?0:(p.sites?.[i]||0)*(SITE_CAP[site]||0);
}
export function roadOpen(o,month){return !(o.shock===1&&month>=61&&month<=72);}
export function convoyLimits(o,count=1){
 const k=Math.max(0,o.convoy??1)*Math.max(0,count);
 return {kg:CONVOY.kg*k,litres:CONVOY.litres*k,cash:CONVOY.cash*k};
}
// stock[i] — доступные целые единицы; asks[i] = [платёжеспособный спрос, цена единицы].
export function convoyProfit(o,p,stock,asks,count=1){
 const lim=convoyLimits(o,count),limG=lim.kg*1000,limMl=lim.litres*1000;
 const qty=p.goods.map(()=>0),cand=[];
 for(let i=0;i<p.goods.length;i++){
  const x=p.goods[i],a=asks[i]||[0,0],want=Math.min(Math.max(0,Math.floor(a[0])),stock[i]||0);
  const net=Math.max(0,a[1]||0)*ownerShare-x.price;
  for(let u=0;u<want;u++)cand.push({i,net});
 }
 cand.sort((a,b)=>b.net-a.net);
 let g=0,ml=0,cost=0,units=0;
 for(const c of cand){
  if(c.net<=0)break;
  const x=p.goods[c.i],q=qty[c.i];
  if(g+x.g>limG||ml+x.ml>limMl||cost+x.price>lim.cash)continue;
  qty[c.i]++;g+=x.g;ml+=x.ml;cost+=x.price;units++;
 }
 let gross=0;
 for(let i=0;i<qty.length;i++)if(qty[i])gross+=Math.max(0,(asks[i]||[])[1]||0)*qty[i];
 const fees=gross*(1-ownerShare),freight=CONVOY.freight*count,profit=gross-fees-cost-freight;
 if(units===0||profit<=0)return {qty:qty.map(()=>0),kg:0,litres:0,units:0,gross:0,fees:0,cost:0,freight,profit:0,profitable:false};
 return {qty,kg:g/1000,litres:ml/1000,units,gross,fees,cost,freight,profit,profitable:true};
}
export function initConvoys(o){return {count:o.exportMode==='off'?0:1,pending:[]};}
// report = {units, sold, profit}; учитывается ровно через 2 месяца после отчёта.
export function stepConvoys(o,state,month,report){
 if(o.exportMode==='off')return {count:0,pending:[]};
 if(!roadOpen(o,month))return {count:state.count,pending:state.pending};
 let count=state.count;
 if(o.exportMode==='dynamic'){
  const old=state.pending.find(x=>x.month===month-CONVOY.lag);
  if(old&&old.report){
   const r=old.report,tot=Math.max(0,Math.floor(r.units||0));
   const sold=Math.max(0,Math.min(tot,Math.floor(r.sold||0)));
   const ok=tot>0?sold/tot:0,surplus=tot>0?(tot-sold)/tot:1;
   if(r.profit>0&&ok>=0.85&&surplus<=0.15)count=Math.min(CONVOY.max,count+1);
   else if(r.profit<=0||ok<0.5||surplus>0.4)count=Math.max(CONVOY.min,count-1);
  }
 }
 const pending=[...state.pending,{month,report}].filter(x=>x.month>month-CONVOY.lag);
 return {count,pending};
}

function groupFresh(o,ctx){
 const residents=Math.max(0,Number.isFinite(ctx.residents)?ctx.residents:42);
 const local=Math.max(0,o.local??1),guests=Math.max(0,o.guests??1);
 return {
  resident:ctx.residentBudget!=null?Math.max(0,ctx.residentBudget):LOCAL_BASE*GROUP_WEIGHT.resident*local*(residents/42),
  guest:ctx.guestBudget!=null?Math.max(0,ctx.guestBudget):LOCAL_BASE*GROUP_WEIGHT.guest*local*guests,
  external:ctx.externalBudget!=null?Math.max(0,ctx.externalBudget):LOCAL_BASE*GROUP_WEIGHT.external*local
 };
}
// Начисляет месячные бюджеты один раз на state.month; прошлый остаток ограничен одним месяцем.
export function topUpBudgets(o,p,state,ctx={}){
 if(state.lastBudgetMonth===state.month)return false;
 const fresh=groupFresh(o,ctx);
 for(const g of GROUPS){
  const raw=fresh[g]*LOCAL_SPLIT.raw,craft=fresh[g]*LOCAL_SPLIT.craft;
  state.budgets[g]=Math.min((state.budgets[g]||0)+raw,raw*2);
  state.craftBudgets[g]=Math.min((state.craftBudgets[g]||0)+craft,craft*2);
 }
 state.lastBudgetMonth=state.month;
 state.craftUsed={};state.craftDemandUsed={};
 return true;
}
function addFees(state,split){
 state.fees=state.fees||{market:0,guild:0,total:0};
 state.fees.market+=split.market;state.fees.guild+=split.guild;state.fees.total+=split.total;
}
function addPayout(map,owner,gross,units){
 const key=(typeof owner==='string'||typeof owner==='number')?owner:'market';
 if(!map.has(key))map.set(key,{owner:key,gross:0,units:0});
 const e=map.get(key);e.gross+=gross;e.units+=units;
}
function payoutList(map){
 const out=[];
 for(const e of map.values()){
  const s=splitGross(e.gross);
  out.push({owner:e.owner,gross:e.gross,fees:s.total,net:s.net,units:e.units});
 }
 return out;
}
export function stockCounts(state){return state.stock.map(l=>l.reduce((a,x)=>a+x.qty,0));}
export function stockTotals(p,state){
 let grams=0,vol=0,units=0;
 for(let i=0;i<state.stock.length;i++)for(const lot of state.stock[i]){
  units+=lot.qty;grams+=lot.qty*p.goods[i].g;vol+=lot.qty*p.goods[i].ml;
 }
 return {kg:grams/1000,litres:vol/1000,units};
}
function takeLots(state,i,qty){
 const lots=state.stock[i].slice().sort((a,b)=>a.life-b.life||a.seq-b.seq),taken=[];
 let left=qty;state.stock[i]=[];
 for(const lot of lots){
  if(left<=0){state.stock[i].push(lot);continue;}
  const k=Math.min(left,lot.qty);taken.push({owner:lot.owner,qty:k});left-=k;lot.qty-=k;
  if(lot.qty>0)state.stock[i].push(lot);
 }
 return taken;
}
export function createMarket(o,p,opts={}){
 const depot=p.sites?.[4]??0;
 return {
  stock:p.goods.map(()=>[]),items:p.goods.map(x=>({id:x.id,delivered:0,raw:0,inputs:0,exported:0,waste:0,stock:0,localCash:0,exportCash:0})),
  capacity:opts.capacity?{kg:opts.capacity.kg,litres:opts.capacity.litres}:{kg:250*depot,litres:700*depot},
  seq:0,budgets:{resident:0,guest:0,external:0},craftBudgets:{resident:0,guest:0,external:0},
  craftUsed:{},craftDemandUsed:{},convoys:initConvoys(o),externalCarry:p.goods.map(()=>0),
  fees:{market:0,guild:0,total:0},month:0,lastBudgetMonth:null
 };
}
export function setCapacity(state,kg,litres){state.capacity={kg:Math.max(0,kg),litres:Math.max(0,litres)};return state.capacity;}
// owner — владелец партии; qty — целые единицы по порядку p.goods.
export function deliver(o,p,state,owner,qty,lifeLeft){
 const out={accepted:0,overflow:0,waste:0};
 const cur=stockTotals(p,state);let kg=cur.kg,vol=cur.litres;
 for(let i=0;i<p.goods.length;i++){
  const units=Math.max(0,Math.floor(qty?.[i]||0));if(!units)continue;
  const x=p.goods[i];state.items[i].delivered+=units;
  const life=Array.isArray(lifeLeft)?(lifeLeft[i]??x.life):(lifeLeft!=null?lifeLeft:x.life);
  if(life<=0){state.items[i].waste+=units;out.waste+=units;continue;}
  const g=x.g/1000,v=x.ml/1000;
  let fit=units;
  if(g>0&&Number.isFinite(state.capacity.kg))fit=Math.min(fit,Math.floor((state.capacity.kg-kg+1e-9)/g));
  if(v>0&&Number.isFinite(state.capacity.litres))fit=Math.min(fit,Math.floor((state.capacity.litres-vol+1e-9)/v));
  fit=Math.max(0,fit);
  if(fit>0){
   state.stock[i].push({qty:fit,life,owner:owner??'market',seq:++state.seq});
   kg+=fit*g;vol+=fit*v;out.accepted+=fit;
  }
  const over=units-fit;
  if(over>0){state.items[i].waste+=over;out.overflow+=over;}
 }
 return out;
}
// Цена растёт при дефиците и падает при избытке; итог ограничен бюджетами покупателей.
export function localMultiplier(avail,want){
 if(!(want>0))return 1;
 const ratio=Math.max(0,avail)/want;
 if(ratio<1)return Math.min(2.5,1+(1-ratio)*1.5);
 if(ratio>2)return Math.max(0.5,1-0.2*(ratio-2));
 return 1;
}
export function localTrade(o,p,state,ctx={}){
 topUpBudgets(o,p,state,ctx);
 const residents=Math.max(0,Number.isFinite(ctx.residents)?ctx.residents:42);
 const guests=Math.max(0,o.guests??1);
 const factor={resident:residents/42,guest:0.4*guests,external:0.2};
 const wants={},out={gross:0,fees:0,net:0,units:0,byOwner:[],bySource:{resident:0,guest:0,external:0},asks:[],qty:p.goods.map(()=>0),budgetsAfter:{}};
 const counts=stockCounts(state),totalWant=p.goods.map((x,i)=>{
  let w=0;for(const g of GROUPS)w+=Math.floor(LOCAL_WANT[i]*factor[g]);return w;
 });
 const avail=counts.slice();
 const asks=p.goods.map((x,i)=>x.price*localMultiplier(counts[i],totalWant[i]));
 const payout=new Map();
 for(const g of GROUPS){
  wants[g]=p.goods.map((x,i)=>Math.floor(LOCAL_WANT[i]*factor[g]));
  let budget=state.budgets[g]||0,soldForGroup=p.goods.map(()=>0);
  const costBase=wants[g].map((w,i)=>w*asks[i]),totalCost=costBase.reduce((a,b)=>a+b,0);
  const budget0=budget;
  const spend=(i,n)=>{
   if(n<=0)return 0;
   const price=asks[i],q=Math.min(n,avail[i],Math.floor((budget+1e-9)/Math.max(price,1e-9)));
   if(q<=0)return 0;
   const lots=takeLots(state,i,q);let got=0;
   for(const lot of lots){got+=lot.qty;addPayout(payout,lot.owner,lot.qty*price,lot.qty);}
   if(got<=0)return 0;
   avail[i]-=got;
   const gross=got*price;budget-=gross;
   state.items[i].raw+=got;state.items[i].localCash+=gross;
   out.qty[i]+=got;out.gross+=gross;out.units+=got;out.bySource[g]+=gross;soldForGroup[i]+=got;
   return got;
  };
  if(totalCost>0)for(let i=0;i<p.goods.length;i++){
   if(!wants[g][i]||!asks[i])continue;
   const share=budget0*costBase[i]/totalCost;
   spend(i,Math.min(wants[g][i],Math.floor((Math.min(budget,share)+1e-9)/asks[i])));
  }
  for(let i=0;i<p.goods.length;i++){
   if(!wants[g][i]||!asks[i])continue;
   spend(i,wants[g][i]-soldForGroup[i]);
  }
  state.budgets[g]=budget;out.budgetsAfter[g]=budget;
 }
 const split=splitGross(out.gross);out.fees=split.total;out.net=split.net;
 addFees(state,split);out.byOwner=payoutList(payout);out.asks=asks;
 return out;
}
export function endMonth(o,p,state,days=30){
 const out={waste:0,expired:0,discarded:0,stock:p.goods.map(()=>0),kg:0,litres:0};
 for(let i=0;i<p.goods.length;i++){
  if(!o.store){
   let qty=0;for(const lot of state.stock[i])qty+=lot.qty;
   if(qty>0){state.items[i].waste+=qty;out.waste+=qty;out.discarded+=qty;}
   state.stock[i]=[];
   continue;
  }
  const keep=[];
  for(const lot of state.stock[i]){
   lot.life-=days;
   if(lot.life<=0){state.items[i].waste+=lot.qty;out.waste+=lot.qty;out.expired+=lot.qty;}
   else keep.push(lot);
  }
  state.stock[i]=keep;
 }
 const totals=stockTotals(p,state);out.kg=totals.kg;out.litres=totals.litres;
 for(let i=0;i<p.goods.length;i++){
  const n=stockCounts(state)[i];state.items[i].stock=n;out.stock[i]=n;
 }
 state.craftUsed={};state.craftDemandUsed={};
 return out;
}
// Заказы мастерским: {recipe, qty, budget, buyer, owner}. Проверка до единого списания.
export function craft(o,p,state,orders,ctx={}){
 topUpBudgets(o,p,state,ctx);
 const out={done:[],rejected:[],revenue:0,fees:0,net:0,inputValue:0,cost:0,profit:0,byOwner:[],bySource:{resident:0,guest:0,external:0},units:{}};
 if(!Array.isArray(orders)||orders.length===0)return out;
 if(o.craft===0){
  for(const raw of orders){
   const ord=typeof raw==='string'?{recipe:raw}:raw;
   out.rejected.push({id:ord?.recipe?.id||ord?.recipe,qty:Math.max(0,Math.floor(ord?.qty??1)),reason:'disabled'});
  }
  return out;
 }
 const payout=new Map(),used=state.craftUsed||(state.craftUsed={});
 for(const raw of orders){
  const ord=typeof raw==='string'?{recipe:raw}:(raw||{});
  const rid=typeof ord.recipe==='string'?ord.recipe:ord.recipe?.id;
  const rec=RECIPES.find(r=>r.id===rid)||(ord.recipe&&Array.isArray(ord.recipe.need)?ord.recipe:null);
  const qty=Math.max(0,Math.floor(ord.qty??1));
  const base={id:rec?rec.id:rid,qty};
  if(!rec||qty<=0){out.rejected.push({...base,reason:'missing'});continue;}
  const site=rec.site,cap=ctx.capacity&&ctx.capacity[site]!=null?ctx.capacity[site]:siteCapacity(p,site);
  const needWork=rec.work*qty,curUsed=used[site]||0;
  if(curUsed+needWork>cap){out.rejected.push({...base,reason:'busy'});continue;}
  const req=rec.need.map(([i,n])=>[i,n*qty]);
  const take=kit(p.goods,stockCounts(state),req,o.sub??0.35);
  if(!take){out.rejected.push({...base,reason:'missing'});continue;}
  let inputValue=0;
  for(let i=0;i<take.length;i++)if(take[i]>0)inputValue+=take[i]*p.goods[i].price;
  const feeCost=rec.cost*qty;
  const workshopBudget=Number.isFinite(ord.budget)?ord.budget:(Number.isFinite(ctx.craftBudget)?ctx.craftBudget:0);
  if(workshopBudget<inputValue+feeCost){out.rejected.push({...base,reason:'money'});continue;}
  const buyer=ord.buyer||ctx.buyer||'resident';
  const budgetPool=GROUPS.includes(buyer)?(state.craftBudgets[buyer]||0):0;
  const revenue=rec.value*qty;
  if(revenue>budgetPool+1e-9){out.rejected.push({...base,reason:'money'});continue;}
  const demandCap=ctx.craftDemand&&ctx.craftDemand[rec.id]!=null?ctx.craftDemand[rec.id]:Infinity;
  const demandUsed=state.craftDemandUsed?.[rec.id]||0;
  if(demandUsed+qty>demandCap+1e-9){out.rejected.push({...base,reason:'demand'});continue;}
  used[site]=curUsed+needWork;
  state.craftDemandUsed=state.craftDemandUsed||{};
  state.craftDemandUsed[rec.id]=demandUsed+qty;
  state.craftBudgets[buyer]=budgetPool-revenue;
  for(let i=0;i<take.length;i++){
   const n=take[i];if(!n)continue;
   const price=p.goods[i].price,lots=takeLots(state,i,n);
   for(const lot of lots)addPayout(payout,lot.owner,lot.qty*price,lot.qty);
   state.items[i].inputs+=n;state.items[i].localCash+=n*price;
   out.units[p.goods[i].id]=(out.units[p.goods[i].id]||0)+n;
  }
  const inputSplit=splitGross(inputValue),saleSplit=splitGross(revenue);
  addFees(state,inputSplit);addFees(state,saleSplit);
  out.revenue+=revenue;out.fees+=inputSplit.total+saleSplit.total;out.net+=saleSplit.net;
  out.inputValue+=inputValue;out.cost+=feeCost;
  const profit=saleSplit.net-inputValue-feeCost;
  out.profit+=profit;
  if(out.bySource[buyer]!=null)out.bySource[buyer]+=revenue;
  out.done.push({...base,buyer,owner:ord.owner??null,revenue,net:saleSplit.net,inputValue,cost:feeCost,profit,take});
 }
 out.byOwner=payoutList(payout);
 return out;
}
function normalizeQuote(q,fallback){
 if(Array.isArray(q))return [Math.max(0,Math.floor(Number(q[0])||0)),Math.max(0,Number(q[1]??fallback)||0)];
 if(q&&typeof q==='object')return [Math.max(0,Math.floor(Number(q.want)||0)),Math.max(0,Number(q.bid??q.price??fallback)||0)];
 return [Math.max(0,Math.floor(Number(q)||0)),fallback];
}
// Ожидаемые внешние заказы: конечный месячный спрос плюс ограниченный прошлый остаток.
export function externalQuotes(o,p,state,ctx={}){
 const override=ctx.expectedExternal??ctx.externalQuotes;
 return p.goods.map((x,i)=>{
  const base={want:EXTERNAL_WANT[i]||0,bid:x.price*EXPORT_FACTOR};
  let q;
  if(override&&override[i]!=null)q=normalizeQuote(override[i],base.bid);
  else q=[base.want+(state.externalCarry?.[i]||0),base.bid];
  return [Math.max(0,Math.floor(q[0])),Math.max(0,q[1])];
 });
}
function updateCarry(p,state,actual,sold){
 if(!state.externalCarry)state.externalCarry=p.goods.map(()=>0);
 for(let i=0;i<p.goods.length;i++){
  const q=normalizeQuote(actual[i],p.goods[i].price*EXPORT_FACTOR);
  const cap=EXTERNAL_WANT[i]||0;
  state.externalCarry[i]=Math.min(cap,Math.max(0,Math.floor(q[0])-(sold?.[i]||0)));
 }
}
// Вывоз только из остатка после местной торговли и ремёсел.
export function runConvoy(o,p,state,month,ctx={}){
 const mode=o.exportMode||'fixed';
 const baseOut={dispatched:false,used:0,count:state.convoys.count,qty:p.goods.map(()=>0),units:0,sold:0,unsold:0,gross:0,fees:0,cost:0,freight:0,profit:0,byOwner:[],report:{units:0,sold:0,profit:0}};
 if(mode==='off'){state.convoys={count:0,pending:[]};baseOut.count=0;return baseOut;}
 if(!roadOpen(o,month))return baseOut;
 const count=state.convoys.count;
 if(count<=0){
  state.convoys=stepConvoys(o,state.convoys,month,{units:0,sold:0,profit:0});
  baseOut.count=state.convoys.count;
  return baseOut;
 }
 const expected=externalQuotes(o,p,state,ctx),actual=p.goods.map((x,i)=>{
  const src=ctx.externalActual&&ctx.externalActual[i]!=null?ctx.externalActual[i]:expected[i];
  return normalizeQuote(src,x.price*EXPORT_FACTOR);
 });
 const plan=convoyProfit(o,p,stockCounts(state),expected,count),out={...baseOut,count};
 if(!plan.profitable){
  updateCarry(p,state,actual,null);
  const report={units:0,sold:0,profit:0};
  state.convoys=stepConvoys(o,state.convoys,month,report);
  out.count=state.convoys.count;out.report=report;
  return out;
 }
 const payout=new Map(),soldByItem=p.goods.map(()=>0);
 let purchase=0,units=0,sold=0,unsold=0,gross=0;
 const residual=Math.max(0,Number(ctx.residualFactor)||0);
 for(let i=0;i<plan.qty.length;i++){
  const q=plan.qty[i];if(!q)continue;
  const price=p.goods[i].price,lots=takeLots(state,i,q);
  let got=0;
  for(const lot of lots){got+=lot.qty;addPayout(payout,lot.owner,lot.qty*price,lot.qty);}
  const use=Math.min(q,got);
  if(use<=0)continue;
  out.qty[i]=use;units+=use;purchase+=use*price;state.items[i].exported+=use;
  const a=actual[i],full=Math.min(use,Math.max(0,Math.floor(a[0]))),rest=use-full;
  sold+=full;unsold+=rest;soldByItem[i]=full;
  const money=full*a[1]+rest*a[1]*residual;
  gross+=money;state.items[i].exportCash+=use*price;
 }
 const extSplit=splitGross(gross),purchaseSplit=splitGross(purchase),freight=CONVOY.freight*count;
 addFees(state,extSplit);addFees(state,purchaseSplit);
 const profit=extSplit.net-purchase-freight;
 out.dispatched=units>0;out.units=units;out.sold=sold;out.unsold=unsold;out.gross=gross;
 out.used=units>0?count:0;
 out.fees=extSplit.total+purchaseSplit.total;out.cost=purchase;out.freight=freight;out.profit=profit;
 out.byOwner=payoutList(payout);
 out.report={units,sold,profit};
 updateCarry(p,state,actual,soldByItem);
 state.convoys=stepConvoys(o,state.convoys,month,out.report);
 out.count=state.convoys.count;
 return out;
}
export function snapshotItems(state){return state.items.map(x=>({...x}));}
// Месяц целиком: ремёсла, местная торговля, обоз, хранение и списание.
export function marketMonth(o,p,state,ctx={}){
 state.month=(state.month||0)+1;
 topUpBudgets(o,p,state,ctx);
 const craftRes=craft(o,p,state,ctx.orders||[],ctx);
 const local=localTrade(o,p,state,ctx);
 const exported=runConvoy(o,p,state,state.month,ctx);
 const storage=endMonth(o,p,state,ctx.days??30);
 return {month:state.month,craft:craftRes,local,export:exported,storage,items:snapshotItems(state)};
}
