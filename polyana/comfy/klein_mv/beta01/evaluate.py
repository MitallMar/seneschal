"""Paired scoring. Read the model only after the control key is fixed."""
import sys,json,runpy
from pathlib import Path
from collections import Counter
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from bundle import validate
from generate import originals,root,orig,sha,read,weights,rt
sys.path.insert(0,str(here.parent/'geometry01'))
import geometry
ctl=Path('C:/Deepseek/projection-audit-01/prototype/loop_controller.py')
assert sha(ctl)=='8afb92dc39691907bec83d9bfb5c32a383f552e424c33e7fbc5b0d2bd5cc5066'
api=runpy.run_path(str(ctl))
def put(p,d):
    if p.exists():assert read(p)==d
    else:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def strict(s):
    def pairs(xs):
        assert len(dict(xs))==len(xs),'duplicate key'
        return dict(xs)
    return json.loads(s,object_pairs_hook=pairs)
def check():
    lock=read(root/'control-lock.json')
    assert lock['mapping']==sha(root/'mapping.json')
    assert lock['ratings']==sha(root/'blind.json')
    for f,h in read(root/'blind-hashes.json').items():assert sha(root/f)==h
    assert sha(orig/'locked.json')=='b31c105fee6e505ff0c22976d4de4ba6a58acdf91d2140d390b4411781928152'
    assert sha(orig/'control.json')==read(orig/'locked.json')['control'].lower()
    controls=read(root/'blind.json')
    baseline=read(here.parent/'gear01/scores.json')['rows']
    prior=read(here.parent/'gear02/scores.json')['items']
    mapping=read(root/'mapping.json')
    answers=read(root/'direct.json')
    assert len(answers)==len(controls)==len(mapping)==7
    assert controls==read(here/'blind.json')
    results={}
    timing={v:[] for v in ['base6','base4','beta4']}
    for arm,(rel,h) in weights.items():assert sha(rt/rel)==h
    for i,o,raw in originals():
        k=o['id']
        a=mapping[k]
        test=controls[k]
        r=answers[i-1]
        answer=strict(r['answer'])
        verdict=''.join(answer['views'][s]['grade'] for s in 'FLBR')
        errors=api['validate_audit'](answer)
        _,decision=api['advance'](api['new_state'](k),answer)
        put(root/'beta4'/f'case{i}'/'decision.json',decision)
        chosen=prior[k]['codex']
        pick=prior[k]['versions'][chosen-1]['grade'] if chosen else prior[k]['baseline']
        data=dict(base6=baseline[k]['codex'],direct6=baseline[k]['direct'],pick=pick,
                  direct=verdict,action=answer['action'],compatibility=answer['compatibility'],
                  route=decision['route'],errors=errors,dimensions={})
        for arm in timing:
            if arm=='base6':
                rec=read(raw/'run.json')
                path=Path(f'outputs/gear07a-review/case{i}/views.png')
            else:
                d=root/arm/f'case{i}'
                path=d/'views.png'
                validate(arm,i)
                rec=read(d/'run.json')
                evidence=read(d/'verified.json')
                assert rec['angles']==[0,90,180,270] and rec['weights']==Path(weights[arm][0]).name
                assert evidence['input']==sha(raw/'condition.png')==sha(d/'condition.png')
                assert evidence['worker']==sha(here.parent/'mv_worker.py')
                assert evidence['item']==k and evidence['sha256']==weights[arm][1]
                for angle in rec['angles']:
                    assert sha(d/f'angle_{angle:03}.png')==evidence['angles'][str(angle)]
                data[arm]=test['A' if a==arm else 'B']
            timing[arm].append((rec['seconds'],rec['peak_torch_mib']))
            geom=geometry.analyze_sheet(path)
            data['dimensions'][arm]=[geom['panels'][s]['bbox']['width'] if geom['panels'][s].get('bbox') else None for s in 'FLBR']
        for field in ('base6','base4','beta4','direct','pick','direct6'):
            assert len(data[field])==4 and set(data[field])<=set('PXU')
        results[k]=data
        print(k,{s:v for s,v in data.items() if s!='dimensions'})
    summary={}
    for col in ('base6','base4','beta4','direct','pick','direct6'):
        values=[x[col] for x in results.values()]
        summary[col]=[sum(v[j]=='P' for v in values) for j in range(4)]
    pairs=Counter(x+y for record in results.values() for x,y in zip(record['beta4'],record['direct'],strict=True))
    t={a:{'seconds':round(sum(v[0] for v in entries),2),'peak_torch_mib':max(v[1] for v in entries)} for a,entries in timing.items()}
    cost={k:sum(r[k] for r in answers) for k in ('fresh','cache','output','total','ms')}
    assert cost['total']==cost['fresh']+cost['cache']+cost['output']
    cost['usd_offpeak']=round((cost['fresh']*.15+cost['cache']*.003+cost['output']*.6)/1_000_000,9)
    score=dict(rows=results,passed=summary,pairs=dict(pairs),generation=t,usage=cost)
    print(summary,pairs,t,cost)
    put(here/'scores.json',score)
if __name__=='__main__':check()
