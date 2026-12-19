import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {compile} from './solver.mjs';
import {selfTest} from './test.mjs';
import {smoke,chain} from './smoke.mjs';
import {examples,graph,command,group,hall,move,pass,person,random,both} from './cases.mjs';
import {geometry} from './clearance.mjs';
import {calibration,verify,reference} from './oracle.mjs';

import {batch} from './finish.mjs';
const stats={rejected:calibration(),tests:[],checks:0,routes:0,negative:0,scenes:[],categories:{}};
const freeze=x=>{
  if(x&&typeof x==='object'&&!Object.isFrozen(x)){
    for(const y of Object.values(x))freeze(y);
    Object.freeze(x);
  }
  return x;
};
function check(tag,g,engine,q,expected){
  try{
    const out=engine.plan(freeze(q));
    verify(g,q,out,expected);
    stats.categories[tag]=(stats.categories[tag]??0)+1;
    stats.checks++;
    if(out)stats.routes++;else stats.negative++;
    return out;
  }catch(e){throw Error(tag+' '+stats.checks+' '+e.message+' query='+JSON.stringify(q).slice(0,600)+' world='+JSON.stringify(g).slice(0,750))}
}
smoke(compile);
stats.clearance=geometry(compile);
stats.tests=selfTest();
assert.ok(Array.isArray(stats.tests)&&stats.tests.every(t=>typeof t==='string'&&t.trim())&&new Set(stats.tests).size>=16);
for(const {name,g,q} of examples()){
  const out=check('scenes',g,compile(freeze(g)),q);
  stats.scenes.push({name,cost:out?.cost??null,finish:out?.finish??null,kinds:out?.edges.map(i=>g.edges[i][2])});
}
assert.ok(stats.scenes[3].kinds.includes('rope')&&!stats.scenes[2].kinds.includes('rope'));
for(let i=0;i<36;i++){
  const g=move(pass(false),Math.PI*i/18,i*731.031-133.2,-i*131.14);
  const engine=compile(freeze(g));
  for(const [a,b] of [[0,8],[8,0]]){
    const path=check('rotation',g,engine,command(a,b));
    assert.ok(path);
    check('rotation',g,engine,command(a,b,[person({width:1.0001})]));
  }
}
function profile(seed){
  const r=random(seed);
  return Array.from({length:1+Math.floor(r(8))},()=>person({
    speed:.4+r(3),height:r()>.5?1.9:1.8,width:r()<.75?.82:1,
    up:r(.9),down:r(.8),wade:r(.85),rope:r()>.17
  }));
}
// A continuous slit admits equality but not a body just above its limit.
for(const [kind,horiz,rise,width,h,depth] of [
  ['walk',10,2.5,1,1.9,0],['walk',10,-4,1,1.9,0],['stairs',.1,0,4,1.9,0],
  ['rope',0,10,9,1.9,0],['water',10,0,1,1.9,.45],['walk',0,1,4,3,0],
  ['walk',2,0,2.999999,2,0],['walk',2,0,3,2,0],['walk',.1,0,1,2,0]
]){
  const g={nodes:[[0,0,0],[horiz,rise,0]],edges:[]};both(g,0,1,kind,width,h,depth);
  const engine=compile(freeze(g));
  for(const k of ['width','height','up','down','wade']) for(const diff of [0,5e-10,2e-9,1e-4]){
    const p=person({width:1});p[k]+=diff*(k==='width'||k==='height'?1:-1);
    check('limits',g,engine,command(0,1,[p,p,p]));
  }
}
const seedBase=Number(process.argv[2]??41079);
stats.finish=batch(compile,seedBase);
for(let seed=seedBase;seed<seedBase+300;seed++){
  const g=graph(seed),n=g.nodes.length,engine=compile(freeze(g)),r=random(seed*491);
  for(let j=0;j<12;j++){
    const a=Math.floor(r(n)),b=Math.floor(r(n)),party=j%2===0?group:profile(seed*100+j);
    check('random',g,engine,command(a,b,party));
  }
}
const arena=hall(729),bowl=compile(freeze(arena));
for(let i=1;i<arena.nodes.length;i++){
  const out=check('hall',arena,bowl,command(0,i));assert.equal(out.edges.length,1);
}
const alt=chain();
alt.edges.push([0,5,'walk',8,3,0,true],[0,5,'stairs',.2,2,0,true],[0,5,'rope',1,2,0,true]);
for(const q of [command(0,5),command(5,0),command(0,5,[person({up:1})])])
  check('parallel',alt,compile(freeze(alt)),q);
const bytes=readFileSync(new URL('./blocked.bin',import.meta.url));
assert.equal(createHash('sha256').update(bytes).digest('hex'),'1f20cd558918e2f4daabbd4af4c205699361d9b44e71e77b166ec136b0a03f20');
const g={nodes:[],edges:[]},cells=[],ids=new Int32Array(bytes.length).fill(-1);
for(let i=0;i<bytes.length;i++) if(!bytes[i]){
  ids[i]=cells.length;cells.push(i);
  g.nodes.push([(i%600+.5)*5/6,0,(Math.floor(i/600)+.5)*5/6]);
  for(const j of [i-1,i-600])if(ids[j]>=0)both(g,ids[i],ids[j],'walk',1.44,2.4);
}
// Independent four-neighbour BFS directly on the source bytes.
function distance(a,b){
  const queue=new Int32Array(bytes.length),d=new Int32Array(bytes.length).fill(-1);
  queue[0]=a;d[a]=0;
  let end=1;
  for(let i=0;i<end;i++){
    const c=queue[i];if(c===b)return d[c]*5/6;
    for(const j of [c+1,c-1,c+600,c-600])if(bytes[j]===0&&d[j]===-1){
      d[j]=d[c]+1;queue[end++]=j;
    }
  }
  return Infinity;
}
const ms=()=>performance.now(),start=ms();
const engine=compile(g),buildMs=ms()-start,times=[],tail=[],r=random(84721);
for(let i=0;i<32;i++){
  const pick=()=>Math.floor(r(cells.length));
  const q=command(pick(),pick()),before=ms(),out=engine.plan(q);
  times.push(ms()-before);
  const expected=distance(cells[q.start],cells[q.goal]);
  verify(g,q,out,expected);
  assert.ok(out);
  const then=ms(),last=engine.plan({...q,objective:'finish'});
  tail.push(ms()-then);
  // All map links have identical width and traveller time. The column
  // incurs exactly two seconds of headway for three travellers.
  verify(g,q,last,expected);
  assert.ok(Math.abs(last.finish-expected-(expected>0?2:0))<1e-6);
}
tail.sort((a,b)=>a-b);
times.sort((a,b)=>a-b);
stats.large={nodes:g.nodes.length,edges:g.edges.length,buildMs,queries:times.length,
  finishMedianMs:tail[15],finishP95Ms:tail[30],medianMs:times[15],p95Ms:times[30],maxMs:times.at(-1),peakProcessMiB:process.resourceUsage().maxRSS/1024};
stats.passed=true;
console.log(JSON.stringify(stats));
