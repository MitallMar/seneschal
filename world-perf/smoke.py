"""Offline smoke test on a synthetic fixture. Never call Harness."""
import runpy
import sys
import time
from pathlib import Path

job=Path(sys.argv[1]).resolve()
d=runpy.run_path(str(job/'dispatch.py'))
d['preflight']()
p=d['probe']
base=job/'validation'
for name in ['runner','result']:
    (base/name).mkdir(parents=True,exist_ok=False)
p.__globals__.update(RUN=base/'runner',OUT=base/'result')
fixture={
    'test.mjs':"export function test(){return Array.from({length:12},(_,i)=>'fixture'+i)}",
    'sim.mjs':"""
export function create(c,m){return {...c,day:0,members:c.teams*10,initial:1,grown:0,stock:1,cargo:0,delivered:0,moves:0}}
export function advance(w,d){w.day+=d; w.grown+=d; w.delivered+=d; w.moves+=d;}
export function restore(w,m){return {...w}}
export function snapshot(w){return {...w}}
"""}
end=time.monotonic()+60
try:
    p(dict(fixture,**{'sim.mjs':fixture['sim.mjs'].replace('w.grown+=d','w.grown+=0')}),end)
except ValueError as exc:
    assert 'mass' in str(exc),str(exc)
else:
    raise AssertionError('mass leak not caught')
print('Rejected inconsistent ledger.')
print(p(fixture,end).splitlines()[0])
