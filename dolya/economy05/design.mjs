// Ustye 05. Starting supply is a test, not a required outcome.
// One unit of capacity per site. Service volumes refer to a 30-day month, except beds.
export const services=['inn','tavern','forge','shop','depot','healer','mage','alchemy'];
export const initial=[3,2,2,2,2,1,1,1];
export const capacity=[12,600,20,50,5,12,6,12];
export const prices={year:1000,day:3.5,master:10,guard:20,meal:2,tavern:3,lease:150,bed:2.5,
 room:20,beer:1,brew:2,plain:15,axe:10,sword:240,coat:160,mail:1200,fix:3,heal:20,
 charm:180,enchanted:960,small:60,nut:240,fist:1000,owner:20,guild:10};
export const seeds=[1847,7051,11903,24407,39301,41213,55001,67819];
export const base={months:240,size:0,initialInns:3,initialScale:1,capacityScale:1,entry:1,
 growth:1,yieldScale:1,local:1,exportRate:.6,lag:2,discount:.7,freight:200,
 sub:.35,store:3,craft:1,taste:1,guests:1,dynamic:1,split:0,delay:1,cost:1,
 reserve:6,shock:0};
export const variants={
 main:{}, small:{size:5},large:{size:10},oneInn:{initialInns:1},fiveInns:{initialInns:5},
 sparse:{initialScale:.5},many:{initialScale:2},smallSites:{capacityScale:.65},largeSites:{capacityScale:1.5},
 noEntry:{entry:0}, slowEntry:{entry:.5},fastEntry:{entry:2},
 slowRegen:{growth:.5},rich:{yieldScale:1.4},poor:{yieldScale:.65},
 weak:{local:.5},strong:{local:2},noExport:{exportRate:0},
 weakClosed:{local:.5,exportRate:0},strongClosed:{local:2,exportRate:0},
 late:{lag:6},badRoad:{freight:800},noSub:{sub:0},fullSub:{sub:1},
 noStore:{store:0},noCraft:{craft:0},simple:{taste:0},noGuests:{guests:0},
 fixed:{dynamic:0},shared:{split:1},sharedClosed:{split:1,exportRate:0},
 sharedRich:{split:1,yieldScale:1.4},slowBuild:{delay:2},expensive:{cost:1.5},
 lowReserve:{reserve:2},blockade:{shock:1},bust:{entry:0,local:0,exportRate:0},
 boom:{local:2,entry:2,growth:1.5,yieldScale:1.4,split:1},
 boomSimple:{local:2,entry:2,growth:1.5,yieldScale:1.4,split:1,taste:0},
 boomFixed:{local:2,entry:2,growth:1.5,yieldScale:1.4,split:1,dynamic:0}
};
export function* cases(){
 for(const [tag,patch] of Object.entries(variants))for(const seed of seeds)
   yield {...base,...patch,seed,tag};
}
export function plan(o){
 const sizes=Array.from({length:10},(_,i)=>o.size||(i%2?10:5));
 const sites=initial.map((n,i)=>i===0?o.initialInns:Math.max(1,Math.round(n*o.initialScale)));
 const caps=capacity.map(x=>Math.max(1,Math.round(x*o.capacityScale)));
 const veins=Array.from({length:80},(_,i)=>{
   const family=Math.floor(i/16),zone=(i+Math.floor(i/4)+family)%4;
   const good=family*4+(i%4);
   const monthly=2*[.46,.36,.28,.21,.19][family]*[.8,1.2,1.15,.85][zone];
   return {id:i,family,good,zone,cap:monthly*[5,9,15,24,36][family]/2,growth:monthly*o.growth};
 });
 return {sizes,sites,caps,services:[...services],prices:{...prices},veins};
}
