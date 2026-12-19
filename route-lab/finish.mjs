import assert from 'node:assert/strict';
import {examples,command,group,person,random,both,pass} from './cases.mjs';
import {verify,weight} from './oracle.mjs';

// Enumerate every simple directed path, simulating each member's calendar.
// Waiting for a slower predecessor never makes a positive-length cycle useful.
function exhaustive(g,q){
  const used=new Set();
  let best=Infinity;
  function step(at,ready){
    if(at===q.goal){best=Math.min(best,ready.at(-1));return}
    used.add(at);
    for(const e of g.edges){
      const [a,b,k,w]=e;
      if(a!==at||used.has(b))continue;
      const duration=weight(g,q.party,e);
      if(!Number.isFinite(duration))continue;
      const exit=[];
      for(let j=0;j<ready.length;j++){
        let time=ready[j];
        if(j&&(k==='stairs'||k==='rope'))time=Math.max(time,exit[j-1]);
        else if(j&&w<3)time=Math.max(time,exit[j-1]-duration+1);
        exit.push(time+duration);
      }
      step(b,exit);
    }
    used.delete(at);
  }
  step(q.start,q.party.map(()=>0));return best;
}
export function batch(compile,seed=2209){
  let checks=0,reachable=0,saved=0;
  function run(g,list,tag){
    const engine=compile(g);
    for(const q of list){
      const expected=exhaustive(g,q);
      const old=engine.plan({...q,objective:'cost'});
      verify(g,q,old);
      const path=engine.plan({...q,objective:'finish'});
      const message=tag+' expected finish '+expected+' got '+path?.finish+' count='+q.party.length+
        ' graph='+JSON.stringify(g).slice(0,800);
      assert.ok(expected===Infinity?path===null:path&&Math.abs(path.finish-expected)<=1e-7*Math.max(1,expected),message);
      verify(g,q,path,Number.isFinite(expected)?path.cost:Infinity);
      verify(g,q,engine.plan(q));
      checks++;
      if(path){
        reachable++;
        if(old.finish>path.finish+1e-7)saved++;
        // Returned data must not poison future orders.
        path.edges.length=0;path.steps.length=0;
        const again=engine.plan({...q,objective:'finish'});
        verify(g,q,again,again.cost);
        assert.ok(Math.abs(again.finish-expected)<1e-6);
      }
    }
  }
  for(const {name,g,q} of examples())run(g,[q],name);
  const parties=[1,3,8,2,1].map(n=>Array(n).fill(person()));
  const orders=(target)=>parties.map(p=>command(0,target,p));
  run(pass(),orders(8),'rope vs detour');
  // Slow compulsory rope after an earlier fork can absorb earlier delays.
  const trap={nodes:[[0,0,0],[1,0,0],[0,0,2],[5,0,0],[5,10,0]],edges:[]};
  both(trap,0,1,'rope');both(trap,1,3);both(trap,0,2);both(trap,2,3);both(trap,3,4,'rope');
  run(trap,[...orders(3),...orders(4)],'shared last rope');
  for(let i=0;i<200;i++){
    const r=random(seed+i*743),n=5+i%4;
    const g={nodes:Array.from({length:n},(_,j)=>[j*2,r(3),r(8)]),edges:[]};
    for(let a=0;a<n;a++)for(let b=0;b<n;b++){
      if(a===b||r()>.32&&b!==a+1)continue;
      const type=['rope','stairs','walk','water','walk','walk'][Math.floor(r(6))];
      g.edges.push([a,b,type,r()<.5?1:4,2,r(.5),true]);
      if(r()<.14)g.edges.push([a,b,'stairs',1,2,0,true]);
    }
    run(g,[...orders(n-1),command(n-1,0,group)],'seed '+seed+' case '+i);
  }
  return {checks,reachable,saved};
}
