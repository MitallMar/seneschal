import assert from 'node:assert/strict';
import {chain,group} from './smoke.mjs';

export function weight(g,party,e){
  const [a,b,k,w,h,d,known]=e;
  if(!known||k==='pit')return Infinity;
  const [x,y,z]=g.nodes[a], [X,Y,Z]=g.nodes[b];
  const run=Math.hypot(X-x,Z-z),gain=Y-y;
  let time=0;
  for(const p of party){
    if(w+1e-9<p.width||h+1e-9<p.height)return Infinity;
    if(k==='rope'&&!p.rope)return Infinity;
    if(k==='water'&&d>p.wade+1e-9)return Infinity;
    if(k==='walk'||k==='water'){
      if(!run||gain/run>p.up+1e-9||-gain/run>p.down+1e-9)return Infinity;
    }
    const factor={walk:1,stairs:1.6,rope:3,water:1+d}[k];
    time=Math.max(time,factor*Math.hypot(run,gain)/p.speed+.6*Math.max(0,gain));
  }
  return time;
}

// Relax every directed edge, including parallel ones. No geometric heuristic.
export function reference(g,q){
  const best=g.nodes.map(()=>Infinity), weights=g.edges.map(e=>weight(g,q.party,e));
  best[q.start]=0;
  for(let n=1;n<best.length;n++){
    let changed=false;
    for(let i=0;i<weights.length;i++){
      const [a,b]=g.edges[i],v=best[a]+weights[i];
      if(v<best[b]){best[b]=v;changed=true}
    }
    if(!changed)break;
  }
  return best[q.goal];
}
const close=(v,w,label)=>assert.ok(Number.isFinite(v)&&Math.abs(v-w)<=1e-7*Math.max(1,w),label+' '+v+' vs '+w);
export function verify(g,q,path,expected=reference(g,q)){
  if(expected===Infinity){assert.ok(path===null,'expected null');return}
  assert.ok(path&&Array.isArray(path.edges)&&Array.isArray(path.steps),'missing route');
  assert.equal(path.edges.length,path.steps.length,'number of schedule rows');
  let at=q.start,cost=0,last='open';
  const ready=q.party.map(()=>0),regroup=[];
  for(const [i,id] of path.edges.entries()){
    assert.ok(Number.isInteger(id)&&id>=0&&id<g.edges.length,'bad edge index');
    const e=g.edges[id],[from,to,k,w]=e,duration=weight(g,q.party,e);
    assert.ok(from===at&&Number.isFinite(duration),'disconnected or blocked edge '+id);
    at=to;cost+=duration;
    const exclusive=k==='rope'||k==='stairs';
    const mode=exclusive||w<3?'line':'open';
    if(last==='line'&&mode==='open')regroup.push(i);
    last=mode;
    const s=path.steps[i];
    assert.equal(s.mode,mode,'formation '+i);
    assert.ok(Array.isArray(s.slots)&&s.slots.length===ready.length,'incomplete group');
    let gate=0;
    for(let j=0;j<ready.length;j++){
      const slot=s.slots[j],enter=Math.max(ready[j],gate);
      assert.ok(Array.isArray(slot)&&slot.length===2,'slot');
      close(slot[0],enter,'start '+i+'/'+j);
      ready[j]=enter+duration;
      close(slot[1],ready[j],'end '+i+'/'+j);
      gate=exclusive?ready[j]:mode==='line'?enter+1:0;
    }
  }
  assert.equal(at,q.goal,'destination');
  close(path.cost,cost,'route sum');close(cost,expected,'optimal cost');
  close(path.finish,ready.at(-1),'last arrival');
  assert.deepEqual(path.regroup,regroup,'regroup');
}

// Calibrate against hand-computed times and broken answers, independent of solver.
export function calibration(){
  const g=chain(),q={start:0,goal:5,party:group};
  const answer={edges:[0,2,4,6,8],cost:47,finish:90.2,regroup:[4],steps:[
    [[0,4],[1,5],[2,6]],[[4,7],[5,8],[6,9]],[[7,17.4],[17.4,27.8],[27.8,38.2]],
    [[17.4,39],[39,60.6],[60.6,82.2]],[[39,47],[60.6,68.6],[82.2,90.2]]
  ].map((slots,i)=>({slots,mode:i===4?'open':'line'}))};
  verify(g,q,answer);
  const changes=[a=>a.edges[1]=0,a=>a.cost--,a=>a.finish--,a=>a.regroup=[],
    a=>a.steps[3].slots[2][0]--,a=>a.steps[0].slots.pop(),a=>a.steps[3].mode='open'];
  for(const change of changes){
    const bad=structuredClone(answer);change(bad);
    assert.throws(()=>verify(g,q,bad));
  }
  assert.throws(()=>verify(g,q,null));
  const cut=structuredClone(g);cut.edges[4][2]='pit';
  verify(cut,q,null);assert.throws(()=>verify(cut,q,answer));
  return changes.length+2;
}
if(process.argv[1]?.endsWith('oracle.mjs'))console.log('Rejected',calibration(),'negative controls');
