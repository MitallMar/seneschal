"""Exercise corners of each exposed design space, with rejection controls."""
import sys,json,contextlib,itertools,io,subprocess
from pathlib import Path
src,out=map(Path,sys.argv[1:3])
sys.path.insert(0,str(src))
import forge,make
out.mkdir(parents=True,exist_ok=False)
cases=[];bad=0
for slug in forge.family['items']:
    r=forge.recipe(slug)
    domains={k:v for k,v in forge.bounds(r).items() if k in r}
    for params in itertools.product(*domains.values()):
        name=slug+'-'+'-'.join(map(str,params))
        dest=out/name
        settings=[f'{k}={v}' for k,v in zip(domains,params)]
        with contextlib.redirect_stdout(io.StringIO()):
            forge.generate(forge.recipe(slug,settings),dest)
        cases.append(dest)
    for k,v in domains.items():
        for x in (v[0]-1,v[1]+1):
            try:forge.recipe(slug,[f'{k}={x}'])
            except ValueError as ex:
                assert k+' outside' in str(ex)
                bad+=1
            else:raise AssertionError((k,x))
    print(slug,len(cases),bad,flush=True)
cmd=[str(make.BLENDER),'-b','-t','2','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',str(src/'audit_mesh.py'),'--',str(out/'all.json'),*map(str,cases)]
with (out/'bounds.log').open('wb') as f:
    run=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
data=json.loads((out/'all.json').read_text())
assert len(data)==len(cases)*2
fail={k:v for k,v in data.items() if any(v[key] for key in ('loose','self_intersection','degenerate','aperture_block'))}
print('BOUNDS',len(data),'rejected',bad,'defects',len(fail),list(fail.items())[:2],flush=True)
assert not fail and run.returncode==0
