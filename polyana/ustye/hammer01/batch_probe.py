"""One-factor probes through Sculta, no GLB files written. Validate changed part names too."""
import sys,json,time,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import forge
def test():
    data=json.loads((forge.ROOT/'family.json').read_text(encoding='utf-8')); measured=[]
    for slug in data['items']:
        base=forge.recipe(slug)
        for key,(a,b) in data['limits'].items():
            if key not in base:continue
            if key=='half' and 'span' in base:a=max(a,base['span']/2+47)
            for value in (a,b):
                spec=forge.recipe(slug,[key+'='+str(value)])
                if spec==base:continue
                for low in (False,True):
                    h=forge.Hammer(spec,low);inp=h.build()
                    start=time.perf_counter()
                    p=subprocess.run([str(forge.SC),'eval','--strict','--scene','--no-fs','-'],input=inp,capture_output=True,encoding='utf-8')
                    took=round((time.perf_counter()-start)*1000,3)
                    ok=not p.returncode and p.stdout.count('WT=ok')==len(h.parts)
                    measured.append(dict(slug=slug,key=key,value=value,low=low,ms=took,ok=ok))
                    if not ok:print(slug,key,value,low,p.stderr[:150],p.stdout[:70])
    for name,args in [('brus',['turns=1']),('svod',['half=112','span=148']),('fork',['split=55']),('brus',['rise=58'])]:
        try:forge.recipe(name,args)
        except ValueError:continue
        raise AssertionError(args)
    a=forge.Hammer(forge.recipe('svod'));b=forge.Hammer(forge.recipe('svod2'));a.build();b.build()
    diff=sorted(n for n,v in a.parts.items() if b.parts[n]!=v)
    print('changed',len(diff),diff)
    assert len(diff)>1 and not any('grip' in n or 'cheek' in n or 'haft' in n or 'mark' in n for n in diff)
    print('strict',len(measured),'failures',sum(not r['ok'] for r in measured),'negative 4')
    if len(sys.argv)>1:Path(sys.argv[1]).write_text(json.dumps(measured,indent=2),encoding='utf-8')
    assert all(r['ok'] for r in measured)
if __name__=='__main__':test()
