"""Join the frozen independent key, seven verified answers and the archive."""
import json,runpy,hashlib
from collections import Counter
from roundtrip import read,root,sha,put,Path,here
from round_pairs import seal
seal()
ctl=Path('C:/Deepseek/projection-audit-01/prototype/loop_controller.py')
assert sha(ctl)=='8afb92dc39691907bec83d9bfb5c32a383f552e424c33e7fbc5b0d2bd5cc5066'
api=runpy.run_path(str(ctl))
def unique(pairs):
    if len(dict(pairs))!=len(pairs):
        assert i==2 and [k for k,v in pairs].count('basis')==2
        assert len(dict(pairs))==len(pairs)-1
        duplicates.append([v for k,v in pairs if k=='basis'])
        pairs=[(k,v) for k,v in pairs if k!='basis']+[('basis',duplicates[-1])]
    return dict(pairs)
items=read(here.parent/'gear01/items.json')
old=read(here.parent/'pixal01/scores.json')

answers=read(root/'direct.json')
scores=read(root/'blind.json')
mapping=read(root/'mapping.json')
rows={}
for i,(item,a,c) in enumerate(zip(items,answers,scores,strict=True),1):
    k=item['id']
    d=root/f'case{i}'
    m=read(d/'mesh.json')
    g=read(d/'generation.json')
    lock=read(d/'lock.json')
    assert g['model']==sha(d/'model.glb') and g['graph']==sha(d/'graph.json')
    renderer=here.parent/'pixal01/render.py'
    # The original PowerShell here-string ends in CRLF. Git normalizes it on checkout.
    archived=renderer.read_text(encoding='utf8').removesuffix('\n')+'\r\n'
    assert lock['renderer'] in (sha(renderer),hashlib.sha256(archived.encode()).hexdigest())
    assert mapping[str(i)]==g["model"]
    duplicates=[]
    j=json.loads(a['answer'],object_pairs_hook=unique)
    if duplicates:
        put(d/'duplicate-basis.json',duplicates)
    errors=api['validate_audit'](j)
    _,decision=api['advance'](api['new_state'](k),j)
    put(d/'decision.json',decision)
    put(d/'audit.json',j)
    direct=''.join(j['views'][s]['grade'] for s in 'FLBR')
    assert len(direct)==4 and set(direct)<=set('PXU')
    prev=old['rows'][k]
    r=dict(single=prev['pixal'],direct1=prev['direct'],pixal=c['grade'],direct=direct,
        compatible=c['compatibility'],direct_compatibility=j['compatibility'],action=j['action'],
        route=decision['route'],errors=errors,triangles=m['triangles'],generation=g['seconds'],
        render=lock['seconds'],iou=read(d/'iou.json'),sha256=g['model'],sheet=lock['image'])
    rows[k]=r
    print(k,c['grade'],direct,r['route'],errors)
totals={key:[sum(r[key][j]=='P' for r in rows.values()) for j in range(4)]
    for key in ('pixal','direct','single','direct1')}
pairs=Counter(x+y for r in rows.values() for x,y in zip(r['pixal'],r['direct'],strict=True))
usage={k:sum(r[k] for r in answers) for k in ('fresh','cache','output','total','ms')}
assert usage['total']==usage['fresh']+usage['cache']+usage['output']
usage['usd_offpeak']=round((usage['fresh']*.15+usage['cache']*.003+usage['output']*.6)/1_000_000,9)
timing={k:round(sum(r[k] for r in rows.values()),2) for k in ['generation','render']}
result=dict(rows=rows,passed=totals,pairs=dict(pairs),usage=usage,seconds=timing,lock=sha(root/'control-lock.json'))
print(totals,pairs,usage,timing)
put(here/'scores.json',result)
