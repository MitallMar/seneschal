"""Report false alarms, misses, abstentions and hits separately."""
from pathlib import Path
from collections import Counter
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pack import read,slots,sha,here

def tally(keys, grades):
    if keys.keys()!=grades.keys():
        raise ValueError('missing IDs')
    counts=Counter()
    for k,obj in keys.items():
        if len(obj['grade'])!=4 or len(grades[k])!=4:
            raise ValueError('need four decisions')
        for a,b in zip(obj['grade'],grades[k]):
            if a not in 'PX' or b not in 'PXU':
                raise ValueError('unknown grade')
            counts[a+b]+=1
    return {k:counts[k] for k in ('XX','PX','XP','PP','XU','PU')}

def score(root,series):
    run=root/('gearblind01' if series=='old' else 'gearblind02')
    packet=root/'gearblind02-packets'/series
    lock=read(packet/'locked.json')
    assert sha(run/'control.json')==lock['key'] and sha(run/'items.json')==lock['items']
    keys=read(run/'control.json')
    direct=read(packet/'direct.json')
    data={'Direct':{k:v['grade'] for k,v in direct.items()}}
    if series=='old':
        for stage in ['grade','recheck']:
            data[stage]={k:''.join(o['decision']['verdicts'][s] for s in slots) for k,o in read(run/(stage+'.json')).items()}
    counts={label:tally(keys,g) for label,g in data.items()}
    stats={field:sum(row['stats'][field] for row in direct.values()) for field in ('fresh','cache','output','total','ms')}
    stats['usd_offpeak']=round((stats['fresh']*.15+stats['cache']*.003+stats['output']*.6)/1e6,9)
    rows={k:dict(Codex=o['grade'],**{label:g[k] for label,g in data.items()}) for k,o in keys.items()}
    return dict(control=sha(packet/'locked.json'),rows=rows,counts=counts,stats=stats)

if __name__=='__main__':
    control={'a':{'grade':'PXXP'}}
    assert tally(control,{'a':'XXUP'})==dict(XX=1,PX=1,XP=0,PP=1,XU=1,PU=0)
    for bad in [{},{'a':'PX'},{'a':'P?XX'}]:
        try: tally(control,bad)
        except ValueError: pass
        else: raise AssertionError('bad control accepted')
    results={s:score(Path('outputs'),s) for s in ['old','new']}
    assert results['old']['counts']['recheck']==dict(XX=4,PX=1,XP=1,PP=2,XU=5,PU=7)
    payload=json.dumps(results,indent=2)+'\n'
    print(payload)
    if '--save' in sys.argv:
        target=here/'scores.json'
        if target.exists(): assert read(target)==results
        else: target.write_text(payload,encoding='utf-8')
