// One row is an indivisible packed sale unit. Weights include packaging.
// Prices are copper before deductions. Refill is expected units per 30 days across the four zones.
export const prices={year:1000,day:3.5,master:10,guard:20,meal:2,tavern:3,lease:150,bed:2.5,
 room:20,beer:1,brew:2,plain:15,axe:10,sword:240,coat:160,mail:1200,fix:3,heal:20,
 charm:180,enchanted:960,small:60,nut:240,fist:1000,ore:220,metal:1100,owner:20,guild:10};
export const goods=[
 // id, name, family, grams, ml, copper, minutes, life in days, first zone, monthly refill, price basis
 ['rock','Тяжёлая руда, мешок','ore',5000,3000,12,24,360,0,120,'trial'],
 ['light','Руда светлого железа, 0,1 пуда','ore',1700,1050,prices.ore/10,20,360,0,110,'ore/10'],
 ['hot','Жаростойкая руда, кусок','ore',2100,1300,95,34,360,1,25,'trial'],
 ['vein','Обогащённая жила, образец','ore',1350,850,175,46,360,2,12,'trial'],
 ['cap','Свежие грибы, корзина','plant',1000,9000,50,10,5,0,95,'trial'],
 ['moss','Светящийся мох, короб','plant',650,4100,38,12,12,0,80,'trial'],
 ['root','Клубни, связка','plant',1900,3800,75,18,24,1,40,'trial'],
 ['spore','Споры, запечатанный сосуд','plant',350,600,150,35,45,2,15,'trial'],
 ['meat','Мясо твари, свёрток','beast',2300,2900,48,18,4,0,65,'trial'],
 ['skin','Шкура, рулон','beast',3300,11500,105,30,30,0,45,'trial'],
 ['horn','Рог, штука','beast',1700,4100,130,25,180,1,24,'trial'],
 ['gland','Железа, закрытый сосуд','beast',600,850,215,35,8,2,15,'trial'],
 ['water','Глубинная вода, фляга','reagent',1300,1500,32,8,20,0,80,'trial'],
 ['salt','Осадок, мешочек','reagent',850,800,55,18,120,0,70,'trial'],
 ['resin','Смола, банка','reagent',700,1000,108,22,45,1,30,'trial'],
 ['essence','Насыщенная вытяжка, ампула','reagent',280,400,260,52,24,3,10,'trial'],
 ['chip','Осколки, кисет','crystal',300,450,28,12,240,0,100,'trial'],
 ['small','Целый камень с ноготь','crystal',35,60,prices.small,20,240,0,55,'small'],
 ['nut','Целый камень с орех','crystal',100,150,prices.nut,38,240,1,16,'nut'],
 ['fist','Целый камень с кулак','crystal',1250,1800,prices.fist,90,240,3,2,'fist']
].map(([id,name,family,g,ml,price,minutes,life,zone,refill,basis])=>({id,name,family,g,ml,price,minutes,life,zone,refill,basis}));
export const services=['inn','tavern','forge','shop','depot','healer','mage','alchemy','supply'];
export const initial=[3,2,2,2,2,1,1,1,1];
export const seeds=[1847,7051,11903,24407,39301,41213,55001,67819];
export const base={months:240,size:0,coils:2,waterEvery:1,cache:1,porters:0,magic:0,load:32,pack:25,
 policy:'order',sub:.35,craft:1,store:1,local:1,exportMode:'dynamic',convoy:1,shock:0,
 migration:1,build:1,quality:1,guests:1,regen:1,priceScale:1,gear:14,food:900,risk:20,water:4000,shops:2,alchemists:1};
export const variants={
 main:{},five:{size:5},ten:{size:10},thirdRope:{coils:3},heavy:{gear:18},lowLoad:{load:29},bigPack:{pack:35},
 compact:{food:700},lessWater:{water:3000},rareWater:{waterEvery:2},noCache:{cache:0},porter:{porters:1},
 charm:{magic:1},porterRope:{coils:3,porters:1},charmRope:{coils:3,magic:1},noOrders:{policy:'weight'},
 posted:{policy:'posted'},mass:{policy:'quantity'},noSub:{sub:0},freeSub:{sub:1},noCraft:{craft:0},noStore:{store:0},
 fixedTrade:{exportMode:'fixed'},noTrade:{exportMode:'off'},bigTrade:{convoy:2},road:{shock:1},
 staticTown:{migration:0},fixedSites:{build:0},plain:{quality:0},noGuests:{guests:0},moreBuyers:{local:2},
 scarce:{regen:.6},rich:{regen:1.5},cheap:{priceScale:.7},dear:{priceScale:1.3},noRisk:{risk:0},
 thirdShop:{shops:3},twoAlchemists:{alchemists:2},bust:{exportMode:'off',local:0,guests:0},
 lively:{regen:1.5,local:2,convoy:2,magic:1}
};
export function* cases(){for(const [tag,patch] of Object.entries(variants))for(const seed of seeds)
 yield {...base,...patch,tag,seed};}
export function plan(o){
 const sizes=Array.from({length:10},(_,i)=>o.size||(i%2?10:5)),sites=[...initial];
 sites[3]=o.shops;sites[7]=o.alchemists;
 return {sizes,sites,services:[...services],prices:{...prices},goods:goods.map(x=>({...x,
   price:x.price*(x.basis==='trial'?o.priceScale:1),refill:x.refill*o.regen}))};
}
export const durations=[2,4,10,20];
// Six people, four days matches Economy05 cargo.mjs. A porter counts for provisions and carries gear.
// Charges are for this trip. One unused emergency day stays in inventory, no repeated purchase.
export function route(o,n,zone){
 const days=durations[zone],turn=days/2,hands=n+o.porters,interval=o.cache?4:days;
 const coils=o.coils,gearG=13000+coils*5000,gearMl=19000+coils*9000;
 const amulet=o.magic?1:0;
 const roomG=hands*(o.load-o.gear)*1000-gearG+amulet*(10000-250);
 const roomMl=hands*o.pack*1000-gearMl-amulet*400;
 let minG=Infinity,minMl=Infinity,grams=Infinity,ml=Infinity;
 for(let d=0;d<days;d++){
   const rations=Math.min(interval-d%interval,days-d)+1;
   const water=(Math.min(o.waterEvery-d%o.waterEvery,days-d)+1)*hands*o.water;
   const g=roomG-rations*(o.food*hands+500)-water;
   const v=roomMl-rations*(1400*hands*o.food/900+600)-water;
   minG=Math.min(g,minG);minMl=Math.min(v,minMl);
   if(d>=turn){grams=Math.min(g,grams);ml=Math.min(v,ml);}
 }
 const feasible=minG>=0&&minMl>=0;
 const drops=Math.floor((days-1)/interval);
 const costs={food:days*hands*prices.meal*(o.food<900?1.25:1),supplies:days*3,
   delivery:drops*hands*12,porter:o.porters*days*prices.master,charm:amulet*45,wear:coils*2+prices.fix};
 return {days,turn,feasible,grams:feasible?Math.floor(grams):0,ml:feasible?Math.floor(ml):0,
  minG,minMl,drops,costs,cost:Object.values(costs).reduce((a,b)=>a+b,0),minutes:120+zone*60};
}
// Stock is an array of available whole units. A quote is [units sought, bid, expected residual bid].
// Never read the current sector ledger remotely. Call only at collection, remove the returned units once.
export function pack(o,goods,r,stock,quotes){
 const qty=goods.map(()=>0);
 let g=0,ml=0,minutes=0,expected=0;
 if(r.feasible)for(;;){
   let best=-1,score=-1,bid=0;
   for(let i=0;i<goods.length;i++){
    const x=goods[i];
    if(stock[i]<qty[i]+1||x.life<=r.turn||g+x.g>r.grams||ml+x.ml>r.ml||minutes+x.minutes>r.minutes)continue;
    const [need,ask,residual]=quotes[i];
    const value=qty[i]<need?ask:residual;
    const k=o.policy==='quantity'?x.g:o.policy==='posted'?x.price:o.policy==='weight'?x.price/x.g:
      value/Math.max(x.g/(r.grams-g),x.ml/(r.ml-ml),x.minutes/(r.minutes-minutes));
    if(k>0&&k>score){best=i;score=k;bid=value;}
   }
   if(best<0)break;
   const x=goods[best];qty[best]++;g+=x.g;ml+=x.ml;minutes+=x.minutes;expected+=bid;
 }
 return {qty,g,ml,minutes,expected};
}
// One recipe batch. Keys are distinct ingredient indices, alternatives within a family.
// Accumulate fractional replacement credit over repeated orders outside this helper if desired.
export function kit(goods,stock,required,sub){
 const take=goods.map(()=>0);
 for(const [i,n] of required)take[i]+=n;
 const miss=take.map((v,i)=>Math.max(0,v-stock[i]));
 for(let i=0;i<take.length;i++){
   if(miss[i]>Math.floor(take[i]*sub+1e-8))return null;
   take[i]-=miss[i];
 }
 for(let i=0;i<miss.length;i++){
   for(let j=0;j<take.length&&miss[i]>0;j++)if(goods[i].family===goods[j].family){
      const k=Math.min(miss[i],stock[j]-take[j]);take[j]+=k;miss[i]-=k;
   }
   if(miss[i]>0)return null;
 }
 return take;
}
