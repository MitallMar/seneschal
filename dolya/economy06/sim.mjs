import {route,pack} from './design.mjs';
import {createMarket,setCapacity,deliver,craft as craftAtMarket,localTrade,runConvoy,endMonth,
 externalQuotes,stockCounts,EXTERNAL_WANT,EXPORT_FACTOR,ownerShare,RECIPES} from './market.mjs';
import {createTown,stepTown,storageCapacity,siteCashTotal,GUEST_BASE} from './town.mjs';

// Месячная траектория Устья: походы отрядов, рынок и город.
const PERSONAL_MONTH=35,RESERVE_MONTH_PER_PERSON=110,SURFACE_INCOME=90;
const MAX_TEAMS=160,STORE_MONTHS=240;

function rand01(seed,date,obj,purpose){
 let h=(seed|0)^Math.imul(date|0,374761393)^Math.imul(obj|0,668265263)^Math.imul(purpose|0,2246822519);
 h=Math.imul(h^(h>>>13),1274126177);h^=h>>>16;
 return (h>>>0)/4294967296;
}
function initialReserve(size){return Math.round(6*size*RESERVE_MONTH_PER_PERSON);}
function makeZones(p){
 const stock=[],caps=[],refill=[];
 for(let z=0;z<4;z++){stock.push(p.goods.map(()=>0));caps.push(p.goods.map(()=>0));refill.push(p.goods.map(()=>0));}
 for(let i=0;i<p.goods.length;i++){
  const x=p.goods[i],first=Math.max(0,Math.min(3,Math.floor(x.zone||0))),n=4-first;
  const r=Math.max(0,Number(x.refill)||0),per=n>0?r/n:0,cap=Math.max(0,Math.ceil(per*2));
  for(let z=first;z<4;z++){caps[z][i]=cap;refill[z][i]=per;stock[z][i]=cap;}
 }
 return {stock,caps,refill};
}
function makeTeam(num,size,cash,readyAbs,month){
 return {id:`team-${num}`,num,size,cash,active:true,inCity:true,trip:null,readyAbs,
  tripDaysMonth:0,monthIncome:0,monthTripCost:0,monthLiving:0,history:[],
  prolongedLoss:false,departedMonth:null,joinedMonth:month};
}
function addTeam(state,size,cash,month,readyAbs){
 const activeCount=state.teams.filter(t=>t.active).length;
 if(activeCount>=MAX_TEAMS){state.ledger.capHits++;return null;}
 const num=state.nextTeamId++;
 const t=makeTeam(num,size,cash,readyAbs,month);
 state.teams.push(t);state.ledger.entrant+=cash;
 return t;
}
function buildQuotes(o,p,state){
 const success=Math.max(0,Math.min(1,state.success));
 return p.goods.map((x,i)=>{
  const known=(EXTERNAL_WANT[i]||0)+(state.market.externalCarry?.[i]||0);
  const need=Math.max(0,Math.floor(known*success));
  const bid=x.price*EXPORT_FACTOR;
  return [need,bid*ownerShare,x.price*ownerShare*0.8];
 });
}
function stockView(state,zone){
 return state.zones.stock[zone].map(v=>Math.floor(v));
}
function planTrip(o,p,team,dayAbs,state,quotes){
 let best=null,bestScore=-Infinity,anyFeasible=false,anyGoods=false;
 for(let zone=3;zone>=0;zone--){
  const r=route(o,team.size,zone);
  if(!r||!r.feasible)continue;
  anyFeasible=true;
  const plan=pack(o,p.goods,r,stockView(state,zone),quotes);
  let units=0;for(const q of plan.qty)units+=q;
  if(units<=0)continue;
  anyGoods=true;
  if(r.cost>team.cash+1e-9||plan.expected<=r.cost)continue;
  const score=plan.expected-r.cost+rand01(o.seed,dayAbs,team.num*10+zone,4)*1e-6;
  if(score>bestScore){best={zone,r,plan,score};bestScore=score;}
 }
 return {best,anyFeasible,anyGoods};
}
function dispatchTrip(state,team,dayAbs,o,p,quotes,monthAcc){
 const planRes=planTrip(o,p,team,dayAbs,state,quotes);
 if(!planRes.best){
  if(!planRes.anyFeasible||!planRes.anyGoods){
   monthAcc.blocked++;
   if(!state.firstBlocked)state.firstBlocked={month:state.month,teamId:team.id,size:team.size,
    reason:!planRes.anyFeasible?'не хватает запаса и ёмкости для пайка и воды':'в доступных зонах нет пригодной добычи'};
  }
  team.readyAbs=dayAbs+1;
  return false;
 }
 const {zone,r,plan}=planRes.best;
 team.cash-=r.cost;
 team.monthTripCost+=r.cost;
 monthAcc.cost+=r.cost;
 const L=state.ledger;
 L.tripCost+=r.cost;L.food+=r.costs.food||0;L.delivery+=r.costs.delivery||0;
 L.porter+=r.costs.porter||0;L.charm+=r.costs.charm||0;
 let g=0,ml=0;
 for(let i=0;i<p.goods.length;i++){g+=(plan.qty[i]||0)*p.goods[i].g;ml+=(plan.qty[i]||0)*p.goods[i].ml;}
 if(g>r.grams+1e-6||ml>r.ml+1e-6)L.overweight++;
 team.trip={zone,startAbs:dayAbs,collectAbs:dayAbs+r.turn,returnAbs:dayAbs+r.days,r,
  collected:false,qty:p.goods.map(()=>0),expected:plan.expected};
 team.inCity=false;
 return true;
}
function collectTrip(state,team,dayAbs,o,p,quotes){
 const tr=team.trip;if(!tr||tr.collected)return;
 const z=tr.zone,plan=pack(o,p.goods,tr.r,stockView(state,z),quotes);
 let g=0,ml=0;
 for(let i=0;i<p.goods.length;i++){
  const q=plan.qty[i]||0;
  if(q>0){state.zones.stock[z][i]=Math.max(0,state.zones.stock[z][i]-q);tr.qty[i]=q;g+=q*p.goods[i].g;ml+=q*p.goods[i].ml;}
 }
 tr.expected=plan.expected;tr.collected=true;
 if(g>tr.r.grams+1e-6||ml>tr.r.ml+1e-6)state.ledger.overweight++;
}
function returnTrip(state,team,dayAbs,o,p,monthAcc,quotes){
 const tr=team.trip;if(!tr)return;
 if(!tr.collected)collectTrip(state,team,dayAbs,o,p,quotes);
 if(dayAbs<tr.startAbs+tr.r.days)state.ledger.earlySales++;
 const life=p.goods.map((x,i)=>Math.max(0,x.life-tr.r.turn));
 deliver(o,p,state.market,team.id,tr.qty,life);
 let units=0,g=0,ml=0;
 for(let i=0;i<p.goods.length;i++){units+=tr.qty[i]||0;g+=(tr.qty[i]||0)*p.goods[i].g;ml+=(tr.qty[i]||0)*p.goods[i].ml;}
 monthAcc.trips++;
 if(tr.zone>=2)monthAcc.deep++;
 monthAcc.kg+=g/1000;monthAcc.litres+=ml/1000;
 if(units>0&&!state.firstCargo)state.firstCargo={month:state.month,teamId:team.id,size:team.size,
  zone:tr.zone,days:tr.r.days,units,kg:g/1000,litres:ml/1000,expected:tr.expected};
 else if(units===0&&!state.firstEmpty)state.firstEmpty={month:state.month,teamId:team.id,
  zone:tr.zone,days:tr.r.days,reason:'добыча разобрана другими отрядами до прихода на место'};
 const rest=1+Math.floor(rand01(o.seed,dayAbs,team.num,3)*2);
 team.inCity=true;team.readyAbs=dayAbs+rest;team.trip=null;
}
function addExample(state,text){
 if(state.examples.length<3)state.examples.push(text);
}
function makeCraftOrders(townRes,marketState){
 const byType=townRes.servicesByType||{},served=type=>byType[type]?.served||0;
 const limits={
  forge_blade:Math.floor(served('forge')/4),
  forge_mail:Math.floor(served('forge')/12),
  alchemy_tincture:Math.floor(served('alchemy')/2),
  alchemy_elixir:Math.floor(served('alchemy')/4),
  charm_ward:Math.floor(served('mage')),
  special_dish:Math.floor(served('tavern')/20)
 };
 const orders=[],demand={},buyers=['resident','guest','external'];
 let k=0;
 for(const rec of RECIPES){
  const n=Math.max(0,Math.min(24,limits[rec.id]||0));
  demand[rec.id]=n;
  for(let q=0;q<n;q++){
   orders.push({recipe:rec.id,qty:1,buyer:buyers[k%3],budget:rec.value,owner:'town'});
   k++;
  }
 }
 return {orders,demand};
}
export function run(o,p){
 const months=Number.isFinite(o.months)?Math.max(1,Math.floor(o.months)):STORE_MONTHS;
 const state={month:0,teams:[],nextTeamId:1,zones:makeZones(p),market:createMarket(o,p),
  town:createTown(o,p),success:0.8,
  ledger:{start:0,entrant:0,tripCost:0,food:0,delivery:0,porter:0,charm:0,merchantProfit:0,
   cashError:0,stockError:0,businessError:0,overweight:0,earlySales:0,partialKits:0,capHits:0},
  cumLocal:0,cumExternal:0,cumFees:0,cumCost:0,examples:[],firstCargo:null,firstBlocked:null,
  firstEmpty:null,firstConvoy:null,cargoExampleAdded:false,blockedExampleAdded:false,
  convoyExampleAdded:false,pendingArrival:null,arrivalStreak:0};
 const sizes=Array.isArray(p.sizes)?p.sizes:[];
 for(let i=0;i<sizes.length;i++){
  const size=Math.max(1,Math.floor(sizes[i]||5)),num=state.nextTeamId++;
  const t=makeTeam(num,size,initialReserve(size),1+((i*3)%18),0);
  state.teams.push(t);state.ledger.start+=t.cash;
 }
 const initCap=storageCapacity(state.town);
 setCapacity(state.market,initCap.kg,initCap.litres);
 const monthly=[];
 for(let month=1;month<=months;month++){
  state.month=month;
  for(let z=0;z<4;z++)for(let i=0;i<p.goods.length;i++){
   const cap=state.zones.caps[z][i];
   if(cap>0)state.zones.stock[z][i]=Math.min(cap,state.zones.stock[z][i]+state.zones.refill[z][i]);
  }
  const capNow=storageCapacity(state.town);
  setCapacity(state.market,capNow.kg,capNow.litres);
  for(const t of state.teams)if(t.active)t.tripDaysMonth=0;
  const quotes=buildQuotes(o,p,state);
  const monthAcc={trips:0,deep:0,blocked:0,kg:0,litres:0,cost:0,local:0,external:0,fees:0};
  let monthEntered=0,monthExited=0;
  for(let d=1;d<=30;d++){
   const dayAbs=(month-1)*30+d;
   for(const team of state.teams){
    if(!team.active||!team.trip)continue;
    const tr=team.trip;
    if(!tr.collected&&dayAbs>=tr.collectAbs)collectTrip(state,team,dayAbs,o,p,quotes);
    if(team.trip&&dayAbs>=tr.returnAbs)returnTrip(state,team,dayAbs,o,p,monthAcc,quotes);
   }
   for(const team of state.teams){
    if(!team.active||!team.inCity||team.trip||team.readyAbs>dayAbs||team.prolongedLoss)continue;
    dispatchTrip(state,team,dayAbs,o,p,quotes,monthAcc);
   }
   for(const team of state.teams)if(team.active&&team.trip)team.tripDaysMonth++;
  }
  const groupTeams=state.teams.filter(t=>t.active);
  const groups=groupTeams.map(t=>({size:t.size,surfaceDays:Math.max(0,30-Math.min(30,t.tripDaysMonth)),
   rentHouse:true}));
  const seededGuests=Math.max(0,Math.round(GUEST_BASE*(0.7+0.6*rand01(o.seed,month,0,2))));
  const resBefore=state.town.residents;
  const townRes=stepTown(o,p,state.town,{groups,goods:stockCounts(state.market),guests:seededGuests});
  for(let i=0;i<groupTeams.length;i++){
   const charge=townRes.groupCosts?.[i]?.total||0;
   if(charge!==0){
    const t=groupTeams[i];t.cash-=charge;t.monthLiving+=charge;monthAcc.cost+=charge;
   }
  }
  for(const t of groupTeams){
   const living=PERSONAL_MONTH*t.size;
   t.cash-=living;t.monthLiving+=living;monthAcc.cost+=living;
  }
  const marketState=state.market;
  marketState.month=month;
  const craftPack=makeCraftOrders(townRes,marketState);
  const idle={forge:Math.max(0,townRes.details?.forge?.idle||0),
   alchemy:Math.max(0,townRes.details?.alchemy?.idle||0),
   mage:Math.max(0,townRes.details?.mage?.idle||0),
   tavern:Math.max(0,townRes.details?.tavern?.idle||0)};
  const ctxMarket={residents:resBefore,orders:craftPack.orders,capacity:idle,craftDemand:craftPack.demand};
  const beforeCraft=stockCounts(marketState);
  const craftRes=craftAtMarket(o,p,marketState,craftPack.orders,ctxMarket);
  const afterCraft=stockCounts(marketState);
  const expectedTake=p.goods.map(()=>0);
  for(const done of craftRes.done||[])for(let i=0;i<p.goods.length;i++)expectedTake[i]+=done.take?.[i]||0;
  let kitBad=false;
  for(let i=0;i<p.goods.length;i++){
   if(Math.abs((beforeCraft[i]-afterCraft[i])-expectedTake[i])>1e-9)kitBad=true;
  }
  if(kitBad)state.ledger.partialKits++;
  const localRes=localTrade(o,p,marketState,{residents:resBefore});
  const expectedExp=externalQuotes(o,p,marketState,{});
  const actualExp=expectedExp.map((q,i)=>[
   Math.max(0,Math.floor(q[0]*(0.35+1.1*rand01(o.seed,month,i,1)))),
   Math.max(0,q[1]*(0.85+0.3*rand01(o.seed,month,i,6)))
  ]);
  const exportRes=runConvoy(o,p,marketState,month,{externalActual:actualExp});
  endMonth(o,p,marketState,30);
  if(exportRes.report&&exportRes.report.units>0){
   const succ=Math.max(0,Math.min(1,exportRes.report.sold/exportRes.report.units));
   state.success=Math.max(0.05,Math.min(1,0.5*state.success+0.5*succ));
  }
  state.ledger.merchantProfit+=exportRes.profit||0;
  if(exportRes.dispatched&&!state.firstConvoy){
   state.firstConvoy={month,used:exportRes.used||0,units:exportRes.units||0,sold:exportRes.sold||0,
    profit:exportRes.profit||0};
  }
  const teamMap=new Map(state.teams.map(t=>[t.id,t]));
  const applyPayouts=(list,external)=>{
   for(const pay of list||[]){
    const t=teamMap.get(pay.owner);if(!t)continue;
    const gross=pay.gross||0,net=pay.net||0;
    if(external)monthAcc.external+=gross;else monthAcc.local+=gross;
    monthAcc.fees+=gross-net;
    t.cash+=net;t.monthIncome+=net;
   }
  };
  applyPayouts(localRes.byOwner,false);
  applyPayouts(craftRes.byOwner,false);
  applyPayouts(exportRes.byOwner,true);
  state.cumLocal+=monthAcc.local;state.cumExternal+=monthAcc.external;
  state.cumFees+=monthAcc.fees;state.cumCost+=monthAcc.cost;
  if(state.firstCargo&&state.firstCargo.month===month&&!state.cargoExampleAdded){
   const fc=state.firstCargo,t=teamMap.get(fc.teamId),got=t?t.monthIncome:0;
   addExample(state,`Отряд ${fc.teamId} (${fc.size} чел.) вернулся из зоны ${fc.zone+1} за ${fc.days} дн. с грузом ${fc.units} ед. (${fc.kg.toFixed(1)} кг, ${fc.litres.toFixed(1)} л), продажи месяца дали ${Math.round(got)} медяков.`);
   state.cargoExampleAdded=true;
  }
  if(state.firstBlocked&&state.firstBlocked.month===month&&!state.blockedExampleAdded&&state.examples.length<3){
   const fb=state.firstBlocked;
   addExample(state,`Отряд ${fb.teamId} (${fb.size} чел.) не вышел в поход: ${fb.reason}.`);
   state.blockedExampleAdded=true;
  }
  if(state.firstConvoy&&state.firstConvoy.month===month&&!state.convoyExampleAdded&&state.examples.length<3){
   const fv=state.firstConvoy;
   addExample(state,`Обоз (${fv.used} ед.) вывез ${fv.units} ед. товара, продано ${fv.sold} ед., прибыль купца ${Math.round(fv.profit)} медяков.`);
   state.convoyExampleAdded=true;
  }
  for(const t of state.teams){
   if(!t.active)continue;
   const size=Math.max(1,t.size);
   const remainder=(t.monthIncome-t.monthTripCost-t.monthLiving)/size;
   const altRemainder=SURFACE_INCOME-t.monthLiving/size+(o.risk??20);
   const diff=remainder-altRemainder;
   t.history.push(diff);if(t.history.length>6)t.history.shift();
   const recent=t.history.reduce((a,b)=>a+b,0)/t.history.length;
   const smallReserve=t.cash<2*t.size*RESERVE_MONTH_PER_PERSON;
   if(t.history.length>=6&&recent<0&&smallReserve)t.prolongedLoss=true;
   if(t.inCity&&!t.trip&&(t.cash<0||t.prolongedLoss)){
    t.active=false;t.departedMonth=month;monthExited++;
   }
  }
  const activeAfter=state.teams.filter(t=>t.active);
  const meanDiff=activeAfter.length?activeAfter.reduce((a,t)=>a+(t.history.length?t.history[t.history.length-1]:-1),0)/activeAfter.length:-1;
  for(const t of state.teams){t.monthIncome=0;t.monthTripCost=0;t.monthLiving=0;t.tripDaysMonth=0;}
  if(state.pendingArrival&&state.pendingArrival.readyMonth<=month){
   const pa=state.pendingArrival;state.pendingArrival=null;
   const readyAbs=month*30+1+Math.floor(rand01(o.seed,month,0,10)*4);
   if(addTeam(state,pa.size,pa.cash,month,readyAbs))monthEntered++;
   state.arrivalStreak=0;
  }
  if(meanDiff>0&&activeAfter.length>0)state.arrivalStreak++;else state.arrivalStreak=0;
  if(!state.pendingArrival&&state.arrivalStreak>=3){
   const chance=rand01(o.seed,month,0,5),signal=Math.min(1,Math.max(0,meanDiff/80));
   if(chance<0.35+0.6*signal){
    const size=rand01(o.seed,month,0,8)<0.5?5:10;
    const delay=2+Math.floor(rand01(o.seed,month,0,9)*3);
    state.pendingArrival={readyMonth:month+delay,size,cash:initialReserve(size)};
   }
  }
  const counts=stockCounts(marketState);
  let stockErr=0;
  for(let i=0;i<marketState.items.length;i++){
   const it=marketState.items[i];
   stockErr=Math.max(stockErr,Math.abs(it.delivered-it.raw-it.inputs-it.exported-it.waste-it.stock));
   stockErr=Math.max(stockErr,Math.abs(counts[i]-it.stock));
  }
  state.ledger.stockError=Math.max(state.ledger.stockError,stockErr);
  const bizErr=Math.max(
   Math.abs(townRes.business.cashBefore+townRes.business.profit-townRes.business.investment-townRes.business.cashAfter),
   Math.abs(siteCashTotal(state.town)-townRes.business.cashAfter));
  state.ledger.businessError=Math.max(state.ledger.businessError,bizErr);
  let cashSum=0;for(const t of state.teams)cashSum+=t.cash;
  const expectedCash=state.ledger.start+state.ledger.entrant+state.cumLocal+state.cumExternal-
   state.cumFees-state.cumCost;
  state.ledger.cashError=Math.max(state.ledger.cashError,Math.abs(cashSum-expectedCash));
  const activeFinal=state.teams.filter(t=>t.active);
  monthly.push({
   teams:activeFinal.length,seekers:activeFinal.reduce((a,t)=>a+t.size,0),
   residents:townRes.residents,guests:townRes.guests,entered:monthEntered,exited:monthExited,
   trips:monthAcc.trips,deep:monthAcc.deep,blocked:monthAcc.blocked,kg:monthAcc.kg,litres:monthAcc.litres,
   local:monthAcc.local,external:monthAcc.external,cost:monthAcc.cost,fees:monthAcc.fees,
   convoys:exportRes.used||0,
   services:townRes.services.map(s=>({count:s.count,premium:s.premium,capacity:s.capacity,want:s.want,
    served:s.served,missing:s.missing,busy:s.busy,quality:s.quality,profit:s.profit}))
  });
 }
 const endCash=state.teams.reduce((a,t)=>a+t.cash,0);
 const ledger={start:state.ledger.start,entrant:state.ledger.entrant,end:endCash,
  tripCost:state.ledger.tripCost,food:state.ledger.food,delivery:state.ledger.delivery,
  porter:state.ledger.porter,charm:state.ledger.charm,merchantProfit:state.ledger.merchantProfit,
  cashError:state.ledger.cashError,stockError:state.ledger.stockError,businessError:state.ledger.businessError,
  overweight:state.ledger.overweight,earlySales:state.ledger.earlySales,partialKits:state.ledger.partialKits,
  capHits:state.ledger.capHits};
 if(state.examples.length===0){
  if(state.firstCargo){
   const fc=state.firstCargo;
   addExample(state,`Отряд ${fc.teamId} вернулся из зоны ${fc.zone+1} с грузом ${fc.units} ед. (${fc.kg.toFixed(1)} кг, ${fc.litres.toFixed(1)} л).`);
  }else if(state.firstEmpty){
   const fe=state.firstEmpty;
   addExample(state,`Отряд ${fe.teamId} вернулся из зоны ${fe.zone+1} без добычи: ${fe.reason}.`);
  }else if(state.firstBlocked){
   const fb=state.firstBlocked;
   addExample(state,`Отряд ${fb.teamId} не вышел в поход: ${fb.reason}.`);
  }else addExample(state,"За 240 месяцев отряды не выходили в походы.");
 }
 const items=state.market.items.map(x=>({delivered:x.delivered,raw:x.raw,inputs:x.inputs,
  exported:x.exported,waste:x.waste,stock:x.stock,localCash:x.localCash,exportCash:x.exportCash}));
 return {monthly,ledger,items,examples:state.examples.slice(0,3)};
}
