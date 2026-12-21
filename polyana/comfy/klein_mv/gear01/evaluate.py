"""Reproduce the paired judgements offline. This never calls models or publishes assets."""
from pathlib import Path
from collections import Counter
import json,runpy,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from sheets import assemble,sha
sys.path.insert(0,str(here.parent/'geometry01'))
import geometry

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def keep(p,obj):
    if p.exists():assert read(p)==obj
    else:p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

run=Path('outputs/gear07a')
packet=Path('outputs/gear07a-review')
assemble(run)
cl=Path('C:/Deepseek/projection-audit-01/prototype/loop_controller.py')
assert sha(cl)=='8afb92dc39691907bec83d9bfb5c32a383f552e424c33e7fbc5b0d2bd5cc5066'
api=runpy.run_path(str(cl))
control=read(run/'control.json')
assert control==read(here/'control.json')
assert sha(run/'locked.json')=='b31c105fee6e505ff0c22976d4de4ba6a58acdf91d2140d390b4411781928152'
direct=read(packet/'direct.json')
assert len(direct)==7 and set(direct)==set(control)
rows={}
counts=Counter()
totals=Counter()
decisions={}
for i,row in enumerate(read(run/'items.json'),1):
    k=row['id']
    gold=control[k]
    answer=direct[k]['audit']
    totals.update(direct[k]['stats'])
    errors=api['validate_audit'](answer)
    state,decision=api['advance'](api['new_state'](k),answer)
    assert state['status']==decision['route'] or errors
    decisions[k]=decision
    grades=''.join(answer['views'][s]['grade'] for s in 'FLBR')
    counts.update(a+b for a,b in zip(gold['grade'],grades,strict=True))
    o=geometry.analyze_sheet(packet/f'case{i}/views.png')
    keep(packet/f'case{i}/geometry.json',o)
    dims=o['dimensions']
    rows[k]=dict(codex=gold['grade'],direct=grades,compatibility=answer['compatibility'],
                 action=answer['action'],route=decision['route'],schema_errors=errors,
                 width_px=dims['front_width_px'],depth_px=dims['profile_depth_px'],
                 height_px=dims['common_height_px'],warnings=o['warning_codes'])
    print(k,rows[k])
assert sum(counts.values())==28
assert totals['total']==totals['fresh']+totals['cache']+totals['output']
totals['offpeak_usd']=round((totals['fresh']*.15+totals['cache']*.003+totals['output']*.6)/1e6,9)
result=dict(rows=rows,counts=dict(counts),direct=dict(totals))
print(counts,totals)
keep(packet/'decisions.json',decisions)
keep(here/'scores.json',result)
