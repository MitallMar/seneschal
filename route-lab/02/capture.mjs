import {demo} from './test.mjs';
import assert from 'node:assert/strict';
const clips=[];
for (let count of [3,4,2,1]) for (let reverse of [false,true]) {
  const d=demo({count,reverse});
  const intervals = Array.from({length:count},()=>[]);
  let gap=Infinity;
  for(let {t,p} of d.frames){
    let onRope=0, stairs=0;
    for(let [i,[x,y,z]] of p.entries()){
      if(y>2.401 && y<5.399){
        assert(Math.hypot(x-10.25,z-3)<.001);
        onRope++;
        intervals[i].push(t);
      }
      if(x>7.001 && x<10.24 && y<2.401) stairs++;
      for(let [xx,yy,zz] of p.slice(i+1)){
        if(Math.abs(y-yy)<1.75)gap=Math.min(gap,Math.hypot(x-xx,z-zz));
      }
    }
    assert(onRope<=1 && stairs<=1,'queue '+JSON.stringify({t,p,stairs,onRope}));
  }
  assert(gap>=.5999,'gap '+gap);
  assert(intervals.every((a,i)=>a.length>0&&(!i||a[0]>intervals[i-1].at(-1))));
  const end=d.frames.at(-1).p;
  assert(end.every(([x,y,z])=>reverse? x < -5 && y===0 : x>16 && Math.abs(y-5.4)<.001));
  console.error({count,reverse,seconds:d.duration,gap,rope:intervals.map(a=>[a[0],a.at(-1)])});
  clips.push({count,reverse,frames:d.frames,route:d.route,rope:d.rope,triangles:d.triangles,duration:d.duration});
}
console.log(JSON.stringify(clips,(k,v)=>typeof v==='number'? +v.toFixed(5):v));
