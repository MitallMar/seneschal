// Static planning scenarios. No changes to the historical Economy06 trajectories.
import assert from 'node:assert/strict';
import {base,plan} from './design.mjs';
import {createTown,townJobs} from './town.mjs';

export function settlement(seekers,ratio=2){
  assert.ok(Number.isInteger(seekers)&&seekers>=0&&[1,2,3].includes(ratio));
  const residents=seekers*ratio;
  return {seekers,residents,roster:seekers+residents};
}

// One booked portion is one meal. The balance covers homes, staff meals and other kitchens.
// Non-resident people are counted only on the days they visit, never as settlers.
export function meals({residents,seekers,days=30,townDays=10,localShare=.10,seekerShare=.80,
                       merchantDays=0,passerDays=0,villagerDays=0,visitorShare=.50}){
  for(const n of [residents,seekers,days,townDays,merchantDays,passerDays,villagerDays])
    assert.ok(Number.isFinite(n)&&n>=0);
  assert.ok(days>0&&townDays<=days);
  for(const share of [localShare,seekerShare,visitorShare])assert.ok(share>=0&&share<=1);
  const local=residents*days*2*localShare;
  const teams=seekers*townDays*2*seekerShare;
  const guests=(merchantDays+passerDays+villagerDays)*2*visitorShare;
  return {local,teams,guests,total:local+teams+guests};
}

const p=plan(base),n=p.sizes.reduce((a,b)=>a+b,0);
assert.equal(n,75);
const jobs=townJobs(createTown(base,p)).jobs;
assert.equal(jobs,24);
const mid=settlement(n);
assert.equal(mid.roster,225);
assert.equal(settlement(1300,3).residents,3900);
assert.deepEqual(meals(mid),{local:900,teams:1200,guests:0,total:2100});
assert.equal(meals({...mid,townDays:0}).total,900);
assert.equal(meals({...mid,localShare:0}).local,0);
assert.equal(meals({...mid,merchantDays:15,passerDays:3,villagerDays:4}).total,2122);
console.log('seekers residents roster | monthly portions before visitors at 5%, 10%, 20% local shares');
for(const seekers of [n,1300])for(const ratio of [1,2,3]){
  const r=settlement(seekers,ratio);
  console.log(seekers,r.residents,r.roster,...[.05,.10,.20].map(localShare=>meals({...r,localShare}).total));
}
