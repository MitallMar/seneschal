"""Join the frozen independent key, seven verified answers and the archive."""
import json,runpy,hashlib
from collections import Counter
from run import read,root,sha,put,Path,here
from compare import sources,seal
seal()
ctl=Path('C:/Deepseek/projection-audit-01/prototype/loop_controller.py')
assert sha(ctl)=='8afb92dc39691907bec83d9bfb5c32a383f552e424c33e7fbc5b0d2bd5cc5066'
api=runpy.run_path(str(ctl))
def unique(pairs):
    assert len(dict(pairs))==len(pairs)
    return dict(pairs)
items=read(here.parent/'gear01/items.json')
old=read(here.parent/'beta01/scores.json')
picks=read(here.parent/'gear02/scores.json')['items']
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
    renderer=here/'render.py'
    # The original PowerShell here-string ends in CRLF. Git normalizes it on checkout.
    archived=renderer.read_text(encoding='utf8').removesuffix('\n')+'\r\n'
    assert lock['renderer'] in (sha(renderer),hashlib.sha256(archived.encode()).hexdigest())
    for arm,digest in mapping[str(i)].values():assert digest==sha(sources(i)[arm])
    j=json.loads(a['answer'],object_pairs_hook=unique)
    errors=api['validate_audit'](j)
    _,decision=api['advance'](api['new_state'](k),j)
    put(d/'decision.json',decision)
    put(d/'audit.json',j)
    direct=''.join(j['views'][s]['grade'] for s in 'FLBR')
    assert len(direct)==4 and set(direct)<=set('PXU')
    prev=old['rows'][k]
    r={t:prev[t] for t in ['base6','base4','beta4','pick']}
    r.update(pixal=c['grade'],direct=direct,preferred=mapping[str(i)][c['best']][0],pick_index=picks[k]['codex'],
        compatible=c['compatibility'],ready=c['ready'],direct_compatibility=j['compatibility'],
        action=j['action'],route=decision['route'],errors=errors,triangles=m['triangles'],
        generation=g['seconds'],render=lock['seconds'],iou=lock['iou'],widths=[b[2]-b[0] for b in lock['boxes']],
        sha256=g['model'],sheet=lock['image'])
    rows[k]=r
    print(k,c['grade'],direct,r['route'],r['preferred'],errors)
totals={key:[sum(r[key][j]=='P' for r in rows.values()) for j in range(4)]
    for key in ('pixal','direct','base6','base4','beta4','pick')}
pairs=Counter(x+y for r in rows.values() for x,y in zip(r['pixal'],r['direct'],strict=True))
usage={k:sum(r[k] for r in answers) for k in ('fresh','cache','output','total','ms')}
assert usage['total']==usage['fresh']+usage['cache']+usage['output']
usage['usd_offpeak']=round((usage['fresh']*.15+usage['cache']*.003+usage['output']*.6)/1_000_000,9)
timing={k:round(sum(r[k] for r in rows.values()),2) for k in ['generation','render']}
result=dict(rows=rows,passed=totals,pairs=dict(pairs),usage=usage,seconds=timing,lock=sha(root/'control-lock.json'))
print(totals,pairs,usage,timing)
put(here/'scores.json',result)
