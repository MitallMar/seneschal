import {buildWorld} from './mesh.mjs';
import {compile} from '../solver.mjs';
import {buildDetourScene,buildMainScene,makeParty} from './test.mjs';
import assert from 'node:assert/strict';

// Two physical openings at the same cross-section. Change the triangles before
// extracting the graph, so two lines through one opening cannot count twice.
function close(scene,lo,hi) {
  const a=[3,0,lo], b=[3,3.2,lo], c=[3,3.2,hi], d=[3,0,hi];
  scene.triangles.push(['wall',a,b,c],['wall',a,c,d]);
}
function probe(scene,party,expected) {
  const w=buildWorld(scene), finder=compile(w);
  for(const [start,goal] of [[w.start,w.goal],[w.goal,w.start]]) {
    const path=finder.plan({start,goal,party,objective:'finish'});
    assert.equal(!!path,expected!==null);
    if(!path || !expected) continue;
    const crossing=path.edges.map(i=>w.nodes[w.edges[i][1]]).find(p=>Math.abs(p[0]-3)<0.2);
    assert(crossing);
    if(expected==='gap') assert(crossing[2]>0.5&&crossing[2]<1.5);
    if(expected==='bypass') assert(crossing[2]<-1.2);
  }
}
for(const [gap,wide] of [[true,true],[false,true],[true,false],[false,false]]){
  const scene=buildDetourScene();
  if(!gap) close(scene,0.5,1.5);
  if(!wide) close(scene,-6,-1.2);
  probe(scene,makeParty(4),wide?'bypass':gap?'gap':null);
  console.log({gap,wide,bothDirections:'PASS'});
}
const party=makeParty(3);
probe(buildMainScene(),party,'');
party.at(-1).rope=false;
probe(buildMainScene(),party,null);
console.log('Rope, with and without skill, both directions PASS');
