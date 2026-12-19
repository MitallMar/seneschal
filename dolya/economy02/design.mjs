// One unit is a standard load. One step is half a month.
export const kinds=[5,10,20,40,80];
export const base={teams:50,years:10,growth:1,demand:1,copies:1,sub:0.35,local:1,skill:1,policy:'free'};
export function layout(o){
  const sites=[],orders=Array(o.k).fill(0), n=o.k/5;
  for(let f=0;f<5;f++) for(let i=0;i<16;i++){
    const id=16*f+i, zone=(i+Math.floor(i/4)+f)%4;
    // A permutation of 16 indices, with independently varying demand and supply.
    const good=f*n+((i*5+3*f)%16)%n;
    const rate=[.46,.36,.28,.21,.19][f]*[.8,1.2,1.15,.85][zone]*o.growth;
    orders[good]+=[.4,.35,.3,.25,.2][f]*[.7,1.3,1.1,.9][(i+f)%4]*o.demand;
    for(let b=0;b<o.copies;b++)sites.push({id:id+80*b,zone,f,good,
      growth:rate/o.copies,cap:rate/o.growth*[5,9,15,24,36][f]/o.copies,
      price:[90,105,125,155,190][f]*[1,1.12,1.42,1.85][zone]});
  }
  return {sites,orders};
}
export function* cases(){
  for(const k of kinds)for(const seed of [1847,7051,11903,24407,39301]){
    const add=(series,x)=>({ ...base,k,seed,series,...x });
    for(const teams of [10,25,50,100,200])yield add('grid',{teams});
    for(const [key,values] of Object.entries({growth:[.5,2],demand:[.5,2],sub:[0,1],
      copies:[2],local:[0],skill:[0],years:[20],policy:['repeat','upper','family','noScout']}))
      for(const value of values)yield add(key,{[key]:value});
    for(const teams of [25,100])for(const policy of ['repeat','upper','family','noScout'])
      yield add('policy',{teams,policy});
    for(const growth of [.5,2])for(const demand of [.5,2])yield add('cross',{growth,demand});
  }
}
