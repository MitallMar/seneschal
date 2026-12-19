import {chain,group,person} from './smoke.mjs';

export {person,group};
export function both(g,a,b,type='walk',w=6,h=3,d=0,known=true){
  g.edges.push([a,b,type,w,h,d,known],[b,a,type,w,h,d,known]);
}
export function move(g,angle,dx,dz) {
  const c=Math.cos(angle),s=Math.sin(angle);
  return {nodes:g.nodes.map(([x,y,z])=>[dx+c*x-s*z,y,dz+s*x+c*z]),edges:g.edges.map(e=>e.slice())};
}
// Each short segment represents a swept, surveyed strip. The side trail
// rejoins the same upper hall without requiring rope skills.
export function pass(bypass=true) {
  const g={nodes:[[0,0,0],[7,0,0],[12,0,-3],[17,0,-1],[22,0,-4],
    [28,4,-4],[28,10,-4],[33,10,-1],[44,10,0],
    [4,1,13],[15,3,26],[29,6,25],[39,8,14]],edges:[]};
  both(g,0,1);
  for (let i=1;i<4;i++) both(g,i,i+1,'walk',1,2);
  both(g,4,5,'stairs',1.1,2.1);
  both(g,5,6,'rope',1.05,2.1);
  both(g,6,7,'walk',1.2,2);
  both(g,7,8);
  if(bypass) {
    for(const [a,b] of [[0,9],[9,10],[10,11],[11,12],[12,8]]) both(g,a,b,'walk',5,4);
  }
  both(g,0,8,'pit',15);
  both(g,1,7,'walk',9,4,0,false);
  return g;
}
export function ford(){
  const g={nodes:[[0,0,0],[8,0,0],[17,0,0],[23,0,0],[6,0,9],[19,0,10]],edges:[]};
  both(g,0,1);both(g,1,2,'water',4,3,.45);both(g,2,3);
  both(g,0,4);both(g,4,5);both(g,5,3);
  both(g,0,3,'pit',12);
  return g;
}
export const command=(start,goal,party=group)=>({start,goal,party});
export function examples(){
  const plain=chain(),wide=[...group,person({width:1.02})],wet=ford();
  const weak=[person({rope:false})];
  const ramp={nodes:[[0,0,0],[10,3,0],[7,3,0],[10,8,0]],edges:[]};
  both(ramp,0,1);both(ramp,1,2);both(ramp,1,3,'rope',1.1);
  const stack={nodes:[[0,0,0],[10,0,0],[5,7,-5],[5,7,5]],edges:[]};
  both(stack,0,1);both(stack,2,3);
  const v=(name,g,q)=>({name,g,q});
  return [
    v('out',pass(false),command(0,8)), v('back',pass(false),command(8,0)),
    v('loaded',pass(),command(0,8,wide)),v('rope',pass(),command(0,8)),
    v('refusal',pass(false),command(0,8,wide)),v('no skill',pass(false),command(8,0,weak)),
    v('shallow',wet,command(0,3)),v('deep',wet,command(0,3,[person({wade:.44})])),
    v('uphill',ramp,command(0,3)),v('downhill',ramp,command(3,0)),
    v('bridge',stack,command(0,3)),v('zero',plain,command(2,2)),
    v('tall',plain,command(0,5,[person({height:2.01})])),
    v('crowd',plain,command(5,0,Array.from({length:8},()=>person()))),
  ];
}

export function random(seed){
  let a=seed>>>0;
  return n=>((a=(Math.imul(1664525,a)+1013904223)>>>0)/4294967296)*(n??1);
}
export function graph(seed){
  const r=random(seed),pick=a=>a[Math.floor(r(a.length))],n=5+Math.floor(r(14));
  const g={nodes:Array.from({length:n},(_,i)=>[i*3,r(8),r(22)]),edges:[]};
  for(let i=0;i<n;i++)for(let j=0;j<n;j++){
    if(i===j||r()>.23)continue;
    const type=pick(['walk','stairs','walk','water','pit','rope']);
    const e=[i,j,type,pick([.72,.82,1,1.3,2.99,3,7]),pick([1.7,1.9,2,4]),r(.7),r()>.14];
    g.edges.push(e);
    if(r()<.1)g.edges.push([i,j,'walk',3,2,0,true]);
  }
  return g;
}
export function hall(seed,count=64){
  // Visible points in the same unobstructed convex hall can be connected directly.
  const r=random(seed),g={nodes:Array.from({length:count},()=>[r(230),0,r(120)]),edges:[]};
  for(let i=1;i<count;i++)for(let j=0;j<i;j++)both(g,i,j,'walk',50,15);
  return g;
}
