import {services as DESIGN_SERVICES,initial as INITIAL_SITES} from './design.mjs';

// Город Устья: заведения, жители, качество, миграция и снабжение групп.
export const TIER_PRICE=[1,1.6,2.5];
export const GUEST_BASE=6;
export const MIGRANT={people:3,workers:2};
export const SERVICE_STATS={
 inn:{capacity:360,price:2.5,cash:600,upkeep:100,staff:2,wage:150,unitCost:0,open:1400,expand:500,improve:400,premium:1200,close:200},
 tavern:{capacity:600,price:4,cash:500,upkeep:250,staff:3,wage:150,unitCost:1.5,open:1600,expand:600,improve:500,premium:1500,close:250},
 forge:{capacity:20,price:40,cash:400,upkeep:80,staff:1,wage:300,unitCost:1,open:1200,expand:400,improve:450,premium:1000,close:150},
 shop:{capacity:100,price:6,cash:350,upkeep:100,staff:2,wage:150,unitCost:0,open:800,expand:300,improve:350,premium:900,close:120},
 depot:{capacity:250,price:1.5,cash:300,upkeep:50,staff:1,wage:150,unitCost:0,open:1000,expand:350,improve:250,premium:700,close:100},
 healer:{capacity:12,price:20,cash:250,upkeep:40,staff:1,wage:160,unitCost:1,open:700,expand:250,improve:300,premium:800,close:100},
 mage:{capacity:6,price:150,cash:500,upkeep:100,staff:1,wage:250,unitCost:40,open:1500,expand:400,improve:500,premium:1300,close:200},
 alchemy:{capacity:12,price:40,cash:300,upkeep:80,staff:1,wage:220,unitCost:10,open:700,expand:300,improve:350,premium:900,close:120},
 supply:{capacity:60,price:12,cash:200,upkeep:60,staff:1,wage:160,unitCost:0,open:500,expand:200,improve:200,premium:600,close:80}
};
export const TIER_SHARE={
 inn:[0.72,0.20,0.08],tavern:[0.70,0.22,0.08],forge:[0.75,0.18,0.07],shop:[0.78,0.17,0.05],
 depot:[0.85,0.12,0.03],healer:[0.70,0.20,0.10],mage:[0.60,0.25,0.15],alchemy:[0.72,0.20,0.08],supply:[0.80,0.15,0.05]
};
const MAX_SITES=24,MAX_EXPAND=2,MAX_HOMES=12;
const ORDER=DESIGN_SERVICES;

export function activeSites(state,type){return state.sites.filter(s=>s.active&&s.type===type);}
export function siteById(state,id){return state.sites.find(s=>s.id===id)||null;}
export function siteCashTotal(state){return state.sites.reduce((a,s)=>a+s.cash,0);}
export function storageCapacity(state){
 let kg=0,litres=0;
 for(const s of activeSites(state,'depot')){kg+=SERVICE_STATS.depot.capacity*s.capMult;litres+=700*s.capMult;}
 return {kg,litres};
}
export function townJobs(state){
 let jobs=0;
 for(const s of state.sites)if(s.active)jobs+=SERVICE_STATS[s.type].staff*s.capMult;
 return {jobs,workers:state.workers,vacancies:Math.max(0,Math.floor(jobs-state.workers)),unemployed:Math.max(0,Math.floor(state.workers-jobs))};
}
export function createTown(o,p,opts={}){
 const order=p.services||ORDER,counts=p.sites||INITIAL_SITES,sites=[];
 let nextSiteId=1;
 for(let idx=0;idx<order.length;idx++){
  const type=order[idx],st=SERVICE_STATS[type],n=Math.max(0,Math.floor(counts[idx]??0));
  if(!st)continue;
  for(let k=0;k<n;k++)sites.push({id:`site-${nextSiteId++}`,type,tier:0,capMult:1,
   cash:Math.round(st.cash*(1+0.1*((k+idx)%3))),active:true,lossStreak:0,openedMonth:0});
 }
 return {month:0,residents:42,workers:21,sites,nextSiteId,projects:[],lastServices:null,
  rentals:{homes:4,rent:150,families:0,teamUsed:0,cash:0,incomeMonth:0,homeCost:1000},
  pressure:{},qualityPressure:{}};
}
function sponsorFor(state,type){
 const cand=activeSites(state,type).filter(s=>s.cash>0).sort((a,b)=>b.cash-a.cash||a.id.localeCompare(b.id));
 return cand[0]||null;
}
export function scheduleOpen(o,p,state,type,tier=0){
 if(o.build===0||!SERVICE_STATS[type]||tier<0||tier>2)return null;
 if(tier>0&&o.quality===0)return null;
 if(activeSites(state,type).length>=MAX_SITES)return null;
 const st=SERVICE_STATS[type],cost=st.open+(tier===2?st.premium:tier===1?st.improve:0);
 const sponsor=sponsorFor(state,type);
 if(!sponsor||sponsor.cash<cost)return null;
 sponsor.cash-=cost;
 const project={kind:'open',type,tier,siteId:null,readyMonth:state.month+2,cost};
 state.projects.push(project);
 return project;
}
export function scheduleExpand(o,p,state,siteId){
 if(o.build===0)return null;
 const site=siteById(state,siteId);
 if(!site||!site.active||site.capMult>=MAX_EXPAND||state.projects.some(x=>x.siteId===siteId))return null;
 const st=SERVICE_STATS[site.type],cost=st.expand*site.capMult;
 if(site.cash<cost)return null;
 site.cash-=cost;
 const project={kind:'expand',type:site.type,siteId,tier:null,readyMonth:state.month+1,cost};
 state.projects.push(project);
 return project;
}
export function scheduleUpgrade(o,p,state,siteId,tier){
 if(o.build===0||o.quality===0)return null;
 const site=siteById(state,siteId);
 if(!site||!site.active||tier<=site.tier||tier>2||state.projects.some(x=>x.siteId===siteId))return null;
 const st=SERVICE_STATS[site.type],cost=tier===1?st.improve:st.premium;
 if(site.cash<cost)return null;
 site.cash-=cost;
 const project={kind:'upgrade',type:site.type,siteId,tier,readyMonth:state.month+1,cost};
 state.projects.push(project);
 return project;
}
export function scheduleClose(o,p,state,siteId){
 if(o.build===0)return null;
 const site=siteById(state,siteId);
 if(!site||!site.active||state.projects.some(x=>x.siteId===siteId))return null;
 const cost=SERVICE_STATS[site.type].close;
 site.cash-=cost;
 const project={kind:'close',type:site.type,siteId,tier:null,readyMonth:state.month+1,cost};
 state.projects.push(project);
 return project;
}
function completeProjects(state){
 const keep=[];
 for(const pr of state.projects){
  if(pr.readyMonth>state.month){keep.push(pr);continue;}
  if(pr.kind==='open'){
   const st=SERVICE_STATS[pr.type];
   state.sites.push({id:`site-${state.nextSiteId++}`,type:pr.type,tier:pr.tier||0,capMult:1,cash:0,
    active:true,lossStreak:0,openedMonth:state.month});
  }else if(pr.kind==='expand'){
   const s=siteById(state,pr.siteId);
   if(s&&s.active)s.capMult=Math.min(MAX_EXPAND,s.capMult+0.5);
  }else if(pr.kind==='upgrade'){
   const s=siteById(state,pr.siteId);
   if(s&&s.active&&pr.tier>s.tier)s.tier=pr.tier;
  }else if(pr.kind==='close'){
   const s=siteById(state,pr.siteId);
   if(s)s.active=false;
  }else if(pr.kind==='home'){
   state.rentals.homes=Math.min(MAX_HOMES,state.rentals.homes+1);
  }
 }
 state.projects=keep;
}
function clampDays(x){
 const n=Number(x);
 return Number.isFinite(n)?Math.max(0,Math.min(30,n)):0;
}
function normalizeGroups(state,ctx){
 const src=Array.isArray(ctx.groups)?ctx.groups:Array.isArray(ctx.teams)?ctx.teams:[];
 const out=src.map((raw,i)=>{
  const g=typeof raw==='number'?{size:raw}:(raw||{});
  const size=Math.max(0,Math.floor(Number(g.size??g.members)||0));
  let days=g.surfaceDays??g.days;
  if(days==null&&Array.isArray(ctx.surfaceDays))days=ctx.surfaceDays[i];
  if(days==null)days=g.inTown===false?0:30;
  days=clampDays(days);
  const mealsPerDay=Math.max(0,Number(ctx.mealsPerDay??2));
  const active=size>0&&days>0;
  return {index:i,size,surfaceDays:days,orders:Math.max(0,Math.floor(Number(g.orders??(active?2:0)))),
   injured:Math.max(0,Math.floor(Number(g.injured??(active?1:0)))),
   mage:Math.max(0,Math.floor(Number(g.mage??(active&&size>=8?1:0)))),
   forge:Math.max(0,Number(g.forge??(active?Math.ceil(size*days/60):0))),
   alchemy:Math.max(0,Number(g.alchemy??(active?Math.ceil(size/4):0))),
   shop:Math.max(0,Number(g.shop??(active?Math.ceil(size/5):0))),
   tavern:active?size*days*mealsPerDay:0,innBed:size*days,house:false,rent:0,
   rentHouse:g.rentHouse!==false,demand:{}};
 });
 return out;
}
function splitTiers(type,want,o){
 if(o.quality===0)return [want,0,0];
 const sh=TIER_SHARE[type]||[0.8,0.15,0.05];
 const p2=Math.floor(want*sh[2]),p1=Math.floor(want*sh[1]);
 return [want-p1-p2,p1,p2];
}
// Residents and temporary visitors are disjoint. A job changes meal frequency,
// never the head count. The occupational mix is illustrative, not lore.
export function dining(residents,workers,guests,visits={}){
 const workforce=Math.min(workers,residents);
 const roles={};
 let assigned=0;
 for(const [role,weight,meals] of [['masters',7,12],['workers',5,18],['dayLabor',4,16],['porters',3,20],['cleaners',2,18]]){
  const n=Math.floor(workforce*(assigned+weight)/21)-Math.floor(workforce*assigned/21);
  roles[role]={people:n,meals:n*meals};assigned+=weight;
 }
 roles.households={people:residents-workforce,meals:(residents-workforce)*6};
 const traders=Math.min(guests,Math.max(0,Math.floor(visits.traders??guests/2)));
 const travellers=guests-traders;
 roles.traders={people:traders,meals:traders*2*Math.max(0,visits.tradeDays??5)};
 roles.travellers={people:travellers,meals:travellers*2*Math.max(0,visits.travelDays??1)};
 return roles;
}
function availabilityFor(type,ctx,p,depotWant,mode,limit){
 if(ctx.availability&&ctx.availability[type]!=null)return Math.max(0,Number(ctx.availability[type])||0);
 if(type==='depot')return depotWant;
 if(type==='shop'&&ctx.shopSupply!=null)return Math.max(0,Number(ctx.shopSupply)||0);
 // Ordinary food is purchased from the surface. Special dishes use the separate market recipe.
 if(type==='tavern'&&mode!=='legacy06')return Math.max(0,ctx.surfacePortions??limit??Infinity);
 if(!Array.isArray(ctx.goods))return Infinity;
 const c=ctx.goods,sum=arr=>arr.reduce((a,i)=>a+Math.max(0,Number(c[i])||0),0);
 if(type==='tavern')return sum([4,8,13,6,5,9]);
 if(type==='forge')return sum([0,1,2,3])*2;
 if(type==='alchemy')return sum([4,5,6,7,11,12,13,14,15]);
 if(type==='shop'){let t=0;for(let i=0;i<p.goods.length;i++)t+=Math.max(0,Number(c[i])||0);return t;}
 if(type==='healer')return sum([4,5,6,12,13,14])*2;
 if(type==='mage')return sum([16,17,18,19,15]);
 return Infinity;
}
function goodsMassKg(p,goods){
  if(!Array.isArray(goods))return 0;
  let grams=0;
  for(let i=0;i<p.goods.length;i++)grams+=Math.max(0,Number(goods[i])||0)*p.goods[i].g;
  return grams/1000;
}
export function stepTown(o,p,state,ctx={}){
 state.month=(state.month||0)+1;
 completeProjects(state);
 const order=p.services||ORDER,statsSet=SERVICE_STATS;
 const residentsStart=state.residents;
 const guests=Math.max(0,Math.floor((ctx.guests??GUEST_BASE)*(o.guests??1)));
 const mode=o.foodMode??'surface';
 if(!['surface','supplyOnly','legacy06'].includes(mode))throw Error('Unknown foodMode');
 const splitFood=mode==='surface';
 const diners=splitFood?dining(residentsStart,state.workers,guests,ctx.visits):null;
 const groups=normalizeGroups(state,splitFood?{...ctx,mealsPerDay:2}:ctx);
 const rent=state.rentals.rent,familyRent=state.rentals.families*rent;
 let teamRent=0,teamHousesUsed=0;
 let housesLeft=Math.max(0,state.rentals.homes-state.rentals.families);
 const innPrice=statsSet.inn.price;
 const rentOrder=groups.slice().sort((a,b)=>b.innBed-a.innBed||a.index-b.index);
 for(const g of rentOrder){
  const r=rent*g.surfaceDays/30,save=g.innBed*innPrice;
  if(g.rentHouse&&g.surfaceDays>0&&housesLeft>0&&r<save){
   g.house=true;g.rent=r;housesLeft--;teamHousesUsed++;teamRent+=r;
  }
 }
 const teamTotals={inn:0,tavern:0,forge:0,shop:0,depot:0,healer:0,mage:0,alchemy:0,supply:0};
 for(const g of groups){
  g.demand={inn:g.house?0:g.innBed,tavern:g.tavern,forge:g.forge,shop:g.shop,depot:0,
   healer:g.injured,mage:g.mage,alchemy:g.alchemy,supply:g.orders};
  for(const t in teamTotals)teamTotals[t]+=g.demand[t]||0;
 }
 const localScale=Math.max(0,o.local??1);
 const local={
  inn:guests*Math.max(0,Number(ctx.guestDays??5))*localScale,
  tavern:splitFood?Object.values(diners).reduce((a,r)=>a+r.meals,0):(residentsStart*Math.max(0,Number(ctx.residentMeals??12))+guests*Math.max(0,Number(ctx.guestMeals??12)))*localScale,
  forge:Math.floor((residentsStart+guests)/12*localScale),
  shop:Math.floor((residentsStart*0.5+guests*2)*localScale),
  depot:0,
  healer:Math.floor((residentsStart*0.05+guests*0.1)*localScale),
  mage:Math.ceil((residentsStart*0.01+guests*0.1)*localScale),
  alchemy:Math.ceil((residentsStart*0.1+guests*0.15)*localScale),
  supply:0
 };
 let depotWant=ctx.storageWantKg??ctx.deliveredKg;
 if(depotWant==null&&Array.isArray(ctx.goods))depotWant=goodsMassKg(p,ctx.goods);
 if(depotWant==null&&Array.isArray(ctx.stock))depotWant=goodsMassKg(p,ctx.stock);
 local.depot=Math.max(0,Number(depotWant)||0);
 const rentalIncome=familyRent+teamRent;
 state.rentals.cash+=rentalIncome;state.rentals.incomeMonth=rentalIncome;state.rentals.teamUsed=teamHousesUsed;
 const cashBefore=siteCashTotal(state);
 const services=[],serviceMap={},details={},groupCharges=groups.map(g=>({index:g.index,size:g.size,
  surfaceDays:g.surfaceDays,house:g.house,rent:g.rent,inn:0,tavern:0,forge:0,shop:0,depot:0,
  healer:0,mage:0,alchemy:0,supply:0}));
 const teamServed={},teamUnserved={};
 for(const type of order){teamServed[type]=0;teamUnserved[type]=0;}
 let totalRevenue=0,totalWages=0,totalUpkeep=0,totalGoodsCost=0,totalProfit=0;
 for(const type of order){
  const stats=type==='tavern'&&splitFood
   ? {...statsSet.tavern,price:p.prices.tavern/2,unitCost:p.prices.meal/2}
   : statsSet[type];
  if(!stats)continue;
  const sites=activeSites(state,type);
  const fullCaps=[0,0,0];
  for(const s of sites)fullCaps[s.tier]+=stats.capacity*s.capMult;
  const caps=fullCaps.slice();
  let extLeft=Math.max(0,Number(ctx.capacityUsed?.[type])||0);
  for(let t=0;t<3&&extLeft>0;t++){const cut=Math.min(caps[t],extLeft);caps[t]-=cut;extLeft-=cut;}
  const teamWant=teamTotals[type]||0,localWant=local[type]||0;
  let w;
  if(o.quality===0)w=[teamWant+localWant,0,0];
  else {const tiers=splitTiers(type,localWant,o);w=[tiers[0]+teamWant,tiers[1],tiers[2]];}
  const avail=availabilityFor(type,ctx,p,local.depot,mode,o.surfacePortions);
  let rem=avail,missing=0,busy=0,quality=0;
  const sArr=[0,0,0],rejTier=[0,0,0];
  for(let t=2;t>=0;t--){
   const wantT=w[t];if(wantT<=0)continue;
   const availBefore=rem;
   const served=Math.max(0,Math.min(wantT,caps[t],availBefore));
   sArr[t]=served;rem=Math.max(0,rem-served);
   const rej=wantT-served;
   if(rej>1e-9){
    if(t>0&&caps[t]<=1e-9)quality+=rej;
    else if(caps[t]<=availBefore+1e-9)busy+=rej;
    else missing+=rej;
    rejTier[t]=rej;
   }
  }
  const servedTotal=sArr[0]+sArr[1]+sArr[2],capacityTotal=caps[0]+caps[1]+caps[2],wantTotal=w[0]+w[1]+w[2];
  let revSum=0,goodsSum=0,upkeepSum=0,laborSum=0,profitSum=0;
  for(const s of sites){
   const tierCap=fullCaps[s.tier],share=tierCap>0?(stats.capacity*s.capMult)/tierCap:0;
   const sServed=sArr[s.tier]*share;
   const rev=sServed*stats.price*TIER_PRICE[s.tier];
   const goods=stats.unitCost*sServed,up=stats.upkeep*s.capMult,lab=stats.staff*stats.wage*s.capMult;
   const profit=rev-goods-up-lab;
   s.cash+=profit;s.lastProfit=profit;s.lossStreak=profit<0?(s.lossStreak||0)+1:0;
   revSum+=rev;goodsSum+=goods;upkeepSum+=up;laborSum+=lab;profitSum+=profit;
  }
  totalRevenue+=revSum;totalWages+=laborSum;totalUpkeep+=upkeepSum;totalGoodsCost+=goodsSum;totalProfit+=profitSum;
  const res={count:sites.length,premium:sites.filter(s=>s.tier===2).length,capacity:capacityTotal,
   want:wantTotal,served:servedTotal,missing,busy,quality,profit:profitSum};
  services.push(res);serviceMap[type]=res;
  details[type]={caps,fullCaps,wantTiers:w,servedTiers:sArr,rejectedTiers:rejTier,teamWant,localWant,avail,
   revenue:revSum,goodsCost:goodsSum,upkeep:upkeepSum,wages:laborSum,profit:profitSum,idle:capacityTotal-servedTotal,
   sites:sites.map(s=>({id:s.id,tier:s.tier,capMult:s.capMult,cash:s.cash,profit:s.lastProfit}))};
  const tServed=w[0]>0&&teamWant>0?sArr[0]*(teamWant/w[0]):0;
  teamServed[type]=tServed;teamUnserved[type]=Math.max(0,teamWant-tServed);
  if(teamWant>0&&tServed>0){
   for(let gi=0;gi<groups.length;gi++){
    const gd=groups[gi].demand[type]||0;
    if(gd<=0)continue;
    groupCharges[gi][type]+=tServed*(gd/teamWant)*stats.price;
   }
  }
 }
 // Teams buy staple food for unserved meals. This money stays outside the tavern.
 if(splitFood&&teamTotals.tavern>0)for(let i=0;i<groups.length;i++){
   groupCharges[i].staples=groups[i].tavern*teamUnserved.tavern/teamTotals.tavern*p.prices.meal/2;
 }
 const jobsInfo=townJobs(state);
 const occupiedJobs=Math.min(state.workers,jobsInfo.jobs);
 const avgWage=occupiedJobs>0?totalWages/occupiedJobs:0;
 const netFamily=avgWage*MIGRANT.workers-state.rentals.rent;
 const totalServedSum=services.reduce((a,s)=>a+s.served,0);
 const totalBusy=services.reduce((a,s)=>a+s.busy,0),totalQuality=services.reduce((a,s)=>a+s.quality,0);
 let entered=0,exited=0;
 if(o.migration===0){
  state.residents=42;state.workers=21;state.rentals.families=0;
 }else{
  const availHomes=Math.max(0,state.rentals.homes-state.rentals.families);
  const demandOk=totalServedSum>0&&(jobsInfo.vacancies>0||totalBusy>0||totalQuality>0);
  if(jobsInfo.vacancies>=MIGRANT.workers&&availHomes>0&&netFamily>=60&&demandOk){
   const n=Math.min(availHomes,Math.floor(jobsInfo.vacancies/MIGRANT.workers),2);
   if(n>0){
    state.residents+=n*MIGRANT.people;state.workers+=n*MIGRANT.workers;
    state.rentals.families+=n;entered=n*MIGRANT.people;
   }
  }
  let pressure=0;
  if(jobsInfo.jobs<=0||totalServedSum<=0)pressure+=3;
  if(jobsInfo.unemployed>0)pressure+=Math.ceil(jobsInfo.unemployed/2);
  if(netFamily<0)pressure+=2;else if(netFamily<60)pressure+=1;
  if(totalProfit<-1000)pressure+=1;
  if(pressure>0&&state.residents>=MIGRANT.people){
   let n=Math.max(1,Math.floor(pressure/2));
   n=Math.min(n,Math.floor(state.residents/MIGRANT.people),state.rentals.families>0?1:2);
   if(n>0){
    state.residents-=n*MIGRANT.people;state.workers=Math.max(0,state.workers-n*MIGRANT.workers);
    state.rentals.families=Math.max(0,state.rentals.families-Math.min(state.rentals.families,n));
    exited=n*MIGRANT.people;
   }
  }
  state.workers=Math.min(state.workers,state.residents);
 }
 let investment=0;
 if(o.build!==0&&ctx.auto!==false){
  for(const type of order){
   const res=serviceMap[type],det=details[type],stats=statsSet[type];
   if(!res||!det||!stats)continue;
   const prev=state.pressure[type]??0;
   const busyPress=res.busy>0&&res.profit>0?prev+1:0;
   state.pressure[type]=busyPress;
   const supplyOk=type!=='shop'||(res.served>0&&res.missing<=1e-9);
   if(busyPress>=2&&supplyOk){
    let pr=scheduleOpen(o,p,state,type,0);
    if(pr){investment+=pr.cost;state.pressure[type]=0;}
    else{
     const cand=activeSites(state,type).filter(s=>s.capMult<MAX_EXPAND&&!state.projects.some(x=>x.siteId===s.id))
      .sort((a,b)=>b.cash-a.cash||a.id.localeCompare(b.id))[0];
     if(cand){pr=scheduleExpand(o,p,state,cand.id);if(pr){investment+=pr.cost;state.pressure[type]=0;}}
    }
   }
   if(o.quality>0){
    const qp=state.qualityPressure[type]||{q1:0,q2:0};
    const s1=det.rejectedTiers[1]>0?qp.q1+1:0,s2=det.rejectedTiers[2]>0?qp.q2+1:0;
    state.qualityPressure[type]={q1:s1,q2:s2};
    if(s2>=2&&res.profit>0){
     let pr=null;
     const cand=activeSites(state,type).filter(s=>s.tier<2&&!state.projects.some(x=>x.siteId===s.id))
      .sort((a,b)=>b.cash-a.cash||a.id.localeCompare(b.id))[0];
     if(cand)pr=scheduleUpgrade(o,p,state,cand.id,2);
     if(!pr)pr=scheduleOpen(o,p,state,type,2);
     if(pr){investment+=pr.cost;state.qualityPressure[type].q2=0;}
    }else if(s1>=2&&res.profit>0){
     const cand=activeSites(state,type).filter(s=>s.tier===0&&!state.projects.some(x=>x.siteId===s.id))
      .sort((a,b)=>b.cash-a.cash||a.id.localeCompare(b.id))[0];
     const pr=cand?scheduleUpgrade(o,p,state,cand.id,1):null;
     if(pr){investment+=pr.cost;state.qualityPressure[type].q1=0;}
    }
   }
  }
  for(const s of state.sites){
   if(!s.active||state.projects.some(x=>x.siteId===s.id))continue;
   if(s.lossStreak>=3&&s.cash<0){const pr=scheduleClose(o,p,state,s.id);if(pr)investment+=pr.cost;}
  }
  const jobsNow=townJobs(state);
  if(state.rentals.families>=state.rentals.homes&&state.rentals.cash>=state.rentals.homeCost&&
   jobsNow.vacancies>=MIGRANT.workers&&netFamily>=60&&totalServedSum>0&&
   !state.projects.some(x=>x.kind==='home')){
   state.rentals.cash-=state.rentals.homeCost;
   state.projects.push({kind:'home',type:'home',tier:null,siteId:null,readyMonth:state.month+2,cost:state.rentals.homeCost});
  }
 }
 const cashAfter=siteCashTotal(state);
 const groupCosts=groupCharges.map(c=>{
  const total=(c.staples||0)+c.rent+c.inn+c.tavern+c.forge+c.shop+c.depot+c.healer+c.mage+c.alchemy+c.supply;
  return {...c,total};
 });
 const teamCosts={staples:0,rent:0,inn:0,tavern:0,forge:0,shop:0,depot:0,healer:0,mage:0,alchemy:0,supply:0,total:0};
 for(const c of groupCosts)for(const k of Object.keys(teamCosts))teamCosts[k]+=c[k]||0;
 state.lastServices=services.map(s=>({...s}));
 return {month:state.month,residents:state.residents,workers:state.workers,guests,entered,exited,
  diners,services,servicesByType:serviceMap,groupCosts,teamCosts,teamTotals,teamServed,teamUnserved,
  rentals:{...state.rentals},storage:storageCapacity(state),jobs:townJobs(state),
  business:{cashBefore,cashAfter,profit:totalProfit,investment,revenue:totalRevenue,wages:totalWages,
   upkeep:totalUpkeep,goodsCost:totalGoodsCost},
  investment,details};
}
