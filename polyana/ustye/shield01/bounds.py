"""Each extreme combination, chosen preview, default and negative inputs."""
import itertools, sys, subprocess
from pathlib import Path
from bridge import fresh,FAMILY,HERE,BLENDER,save,read,sha,require
from forms import recipe
from forge import make_raw
from equipment.pipeline import run_logged

def test(out):
    root=fresh(out)
    cases={}
    rejected=0
    for code,item in FAMILY.items():
        limits=item['limits']
        for k,(lo,hi) in limits.items():
            for value in (lo-1,hi+1,float('nan')):
                try:
                    recipe(code,{k:value})
                except ValueError as ex:
                    require(k in str(ex),'wrong rejection')
                    rejected+=1
                else:
                    raise AssertionError((k,value))
        variants=[{},item['sample']]+[dict(zip(limits,row)) for row in itertools.product(*limits.values())]
        for j,var in enumerate(variants):
            path=fresh(root/(code+'-'+str(j)))
            r=make_raw(code,path,var)
            cases[path.name]=dict(parameters=var,raw=r['checks'])
        print(code,len(variants),flush=True)
    folders=[root/k for k in cases]
    cmd=[BLENDER,'-b','-t','2','--factory-startup','--disable-autoexec','--python-exit-code','1',
         '--python',HERE/'atelier.py','--','audit',*folders]
    with (root/'audit.log').open('xb') as f:
        p=run_logged(cmd,f)
    log=(root/'audit.log').read_text('utf-8',errors='replace')
    require(p.returncode==0 and log.count('SHIELD_OK audit')==len(folders),log[-900:])
    for d in folders:
        cases[d.name].update(joints=read(d/'joint.json'),audit=read(d/'geometry.json'))
    report=dict(recipes=len(cases),meshes=len(cases)*2,rejected=rejected,
                source={n:sha(HERE/n) for n in ('family.json','forms.py','atelier.py','bounds.py')})
    print(report)
    save(root/'bounds.json',dict(report,cases=cases))

if __name__=='__main__': test(Path(sys.argv[1]))
