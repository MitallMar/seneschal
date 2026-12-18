import {exposure} from './sim.mjs';
function exposureChecks(){
  assert.ok(tests.length>=17,'17 tests');
  const route=[1,1,1,2,2,2,2].map((days,i)=>({level:i+1,hours:24*days}));
  const work=[...route,{level:8,hours:120}];
  const month=[...work,...Array.from({length:7},(_,i)=>({level:7-i,hours:48}))];
  const lines=['profile route aid dose remaining restHours'];
  function calc(r,profile='base',aid='none'){
    const v=exposure(r,aid,profile);
    for(const k of ['dose','remaining','restHours'])assert.ok(Number.isFinite(v[k])&&v[k]>=0,k);
    if(aid==='none')assert.equal(v.dose,v.remaining);
    return v;
  }
  for(const p of ['base','steep']){
    const one=(level,hours)=>calc([{level,hours}],p);
    const zero=one(1,0);
    assert.equal(zero.dose+zero.remaining+zero.restHours,0);
    const v=calc(month,p);
    assert.ok(v.dose>calc(work,p).dose,'return exposure');
    assert.ok(v.dose>one(1,720).dose && v.dose<one(8,720).dose,'weighted route');
    assert.ok(one(8,720).restHours>one(8,120).restHours,'duration');
    assert.equal(calc([{level:8,hours:72},{level:8,hours:48}],p).dose,one(8,120).dose);
    for(const [name,r] of Object.entries({day:[{level:1,hours:24}],upper30:[{level:1,hours:720}],deep5:[{level:8,hours:120}],month})){
      for(const a of name==='month'?['none','healer','temple']:['none']){
        const x=calc(r,p,a);
        if(a!=='none'){
          assert.equal(x.dose,v.dose);
          assert.ok(x.remaining>0&&x.remaining<v.dose&&x.restHours<v.restHours,'partial relief');
        }
        lines.push([p,name,a,x.dose,x.remaining,x.restHours].join(' '));
      }
    }
  }
  assert.ok(calc(month,'steep').dose>calc(month).dose,'profiles');
  return lines;
}
lines.push(...exposureChecks());
