// Economy 03. All cash in copper, one step = one month.
export const base={teams:50,k:20,months:120,sub:.35,store:3,shop:1,mix:1,
  exportRate:.6,lag:2,discount:.7,living:24,reserve:6,review:3,
  budget:1800,exit:1,adaptive:1};
export const seeds=[1847,7051,11903,24407,39301];
export function layout({k}){
  const sites=[], weights=Array(k).fill(0);
  for(let f=0;f<5;f++) for(let i=0;i<16;i++){
    const id=16*f+i, zone=(i+Math.floor(i/4)+f)%4;
    const good=f*(k/5)+((i*5+3*f)%16)%(k/5);
    const growth=2*[.46,.36,.28,.21,.19][f]*[.8,1.2,1.15,.85][zone];
    const price=[90,105,125,155,190][f];
    weights[good]+=1/80;
    sites.push({id,f,zone,good,growth,cap:growth*[5,9,15,24,36][f]/2,price});
  }
  return {sites,weights};
}
export function* cases(){
  for(const seed of seeds){
    const row=(tag,o)=>({ ...base,...o,seed,tag });
    // 16 combinations at each team count, without changing the city's wallet.
    for(const teams of [25,50,100])for(const sub of [0,.35])for(const store of [0,3])
      for(const shop of [0,1])for(const exportRate of [0,.6])
        yield row('grid',{teams,sub,store,shop,exportRate});
    for(const teams of [25,50,100]){
      for(const exportRate of [0,.6])for(const exit of [0,1])for(const adaptive of [0,1])
        if(!exit||!adaptive)yield row('response',{teams,exportRate,exit,adaptive});
      for(const shop of [2])yield row('newOrders',{teams,shop});
      for(const sub of [0,.35,1])for(const k of [5,20,80])
        if(sub===1||k!==20)yield row('variety',{teams,k,sub});
    }
    for(const [key,values] of Object.entries({
      exportRate:[.25,1],lag:[1,6],discount:[.5,.85],budget:[900,3600],
      living:[12,36],reserve:[2,12],review:[1,6],store:[1,6],mix:[0],months:[240]
    }))for(const v of values)yield row(key,{[key]:v});
    // Budget-only upper bound, a closed town and a market without miners.
    yield row('closed',{budget:0,exportRate:0});
    yield row('empty',{teams:0});
  }
}
