import assert from 'node:assert/strict';
export const person = (changes={}) => ({width:.82,height:1.9,up:.25,down:.4,wade:.45,rope:true,speed:1,...changes});
export const group = [person(),person({speed:1.5}),person({width:1})];
export function chain() {
  const nodes = [[0,0,0],[4,0,0],[4,0,3],[7,4,3],[7,10,3],[15,10,3]];
  const edges = [];
  for (const [i,k] of ['walk','walk','stairs','rope','walk'].entries()) {
    for(const [a,b] of [[i,i+1],[i+1,i]]) edges.push([a,b,k,i===4?12:1,2,0,true]);
  }
  return {nodes,edges};
}
export function smoke(compile) {
  const g=chain(), engine=compile(g);
  const plan=(start,goal,party=group)=>engine.plan({start,goal,party});
  const out=plan(0,5);
  assert.deepEqual(out.edges,[0,2,4,6,8]);
  assert.ok(Math.abs(out.cost-47)<1e-7,'chain cost');
  assert.deepEqual(out.regroup,[4]);
  assert.deepEqual(out.steps[0].slots,[[0,4],[1,5],[2,6]]);
  const rope=out.steps[3].slots;
  assert.ok(Math.abs(rope[1][0]-rope[0][1])<1e-7,'rope reservation');
  assert.ok(Math.abs(out.finish-90.2)<1e-7,'last arrival '+out.finish);
  assert.deepEqual(plan(5,0).edges,[9,7,5,3,1]);
  assert.equal(plan(0,5,[...group,person({width:1.001})]),null);
  assert.equal(plan(0,5,[person({rope:false})]),null);
  assert.deepEqual(plan(2,2),{cost:0,finish:0,edges:[],steps:[],regroup:[]});
  assert.deepEqual(plan(0,5),out);
}
