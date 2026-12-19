// Independent continuous cross-section fixtures. Width is the largest
// diameter swept along a proposed segment between solid finite walls.
import assert from 'node:assert/strict';
import {both,command,move,person} from './cases.mjs';
import {verify} from './oracle.mjs';

function distance([x,,z],[a,,b],[c,,d]){
  const u=c-a,v=d-b,t=Math.max(0,Math.min(1,((x-a)*u+(z-b)*v)/(u*u+v*v)));
  return Math.hypot(x-a-t*u,z-b-t*v);
}
const cross=([x,,z],[a,,b],[c,,d])=>(a-x)*(d-z)-(b-z)*(c-x);
function gap(a,b,c,d){
  if(cross(a,b,c)*cross(a,b,d)<0&&cross(c,d,a)*cross(c,d,b)<0)return 0;
  return Math.min(distance(a,c,d),distance(b,c,d),distance(c,a,b),distance(d,a,b));
}
export function geometry(compile){
  let count=0;
  for(let turn=0;turn<24;turn++)for(const width of [.79,.8,1,1.08]){
    const h=width/2;
    // L bend at the origin. A direct diagonal cuts through the inner corner.
    const raw={nodes:[[-8,0,0],[0,0,0],[0,0,7],
      [-9,0,h],[-h,0,h],[-h,0,8],[-9,0,-h],[h,0,-h],[h,0,8]],edges:[]};
    const all=move(raw,turn*Math.PI/12,turn*83.523-280,turn*15.3+1).nodes;
    const g={nodes:all.slice(0,3),edges:[]};
    for(const [a,b] of [[0,1],[1,2],[0,2]]){
      const diam=2*Math.min(...[3,4,6,7].map(i=>gap(all[a],all[b],all[i],all[i+1])));
      if(a===0&&b===2)assert.equal(diam,0);
      else assert.ok(Math.abs(width-diam)<1e-9);
      if(diam>0)both(g,a,b,'walk',diam,2.1);
    }
    const engine=compile(g);
    for(const size of [.8,1,1.01])for(const [a,b] of [[0,2],[2,0]]){
      const q=command(a,b,[person({width:.71}),person({width:size})]),route=engine.plan(q);
      verify(g,q,route,size<=width?15:Infinity);
      count++;
    }
  }
  return count;
}
