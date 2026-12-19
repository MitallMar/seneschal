"""Independent check of raw phase 2 data. Python 3, no dependencies."""
from pathlib import Path
import json
from statistics import mean, median
import sys
import hashlib

root = Path(sys.argv[1]) if len(sys.argv)>1 else Path('../../../out/stage2')
rows = [json.loads(line) for line in (root/'years.ndjson').read_text(encoding='utf-8-sig').splitlines()]
data = {(r['variant'],r['seed'],r['years']):r for r in rows}
assert len(rows)==len(data)==432
seeds = sorted({r['seed'] for r in rows})
cases = list(dict.fromkeys(r['variant'] for r in rows))
assert len(seeds)==8 and len(cases)==16
for r in rows:
    y,seed,v=r['years'],r['seed'],r['variant']
    if v in ['near','switch']:
        assert data['base',seed,y]['hash']==r['hash']
    if v!='loss':
        assert r.get('lost',0)==0
    assert r['return']+r['working']==r['depart']
    assert 0<=r['outposts']<=r['peakPost']<=10
    assert r['take']==sum(r['sites'])
    assert r['form']-r.get('disband',0)-r.get('merge',0)==r['open']
    assert r['members']+r['retired']+r['available']+r.get('lost',0)==70+r.get('newcomers',0)
    assert round(r['empty']*100/r['return'],7)==round(r['pct'],7)
    if v in ['spring','quietSpring'] and y>=20:
        assert 0<=r['seen']<=r['delay']

def col(v,y,k):
    return [data[v,i,y].get(k,0) for i in seeds]

summary={}
keys='depart return empty pct kg multiple wound rescue meet report contract disband merge open city members promoted life explore detour camp trade resume cover outposts peakPost abandoned'.split()
for name in cases:
    for y in (3,10,20,50):
        if (name,seeds[0],y) not in data:continue
        row={}
        for k in keys:
            vals=col(name,y,k)
            row[k]=round(mean(vals),3)
        row['origin']={k:sum(a['status']==k for seed in seeds for a in data[name,seed,y]['origin'])
                       for k in ['closed','jobs','town','site','back','march','distress','camp']}
        if name in ['spring','quietSpring'] and y>=20:
            row['discovery_days']=[round(t/24,2) for t in col(name,y,'seen')]
            row['first_take_days']=[round(t/24,2) for t in col(name,y,'delay')]
        row['diff']={}
        other={'freeSurvey':'dry','quietSpring':'spring'}.get(name,'base')
        for k in ['kg','empty','depart','pct','wound','rescue','open','meet']:
            delta=[a-b for a,b in zip(col(name,y,k),col(other,y,k))]
            row['diff'][k]=[round(f(delta),3) for f in (mean,min,max)]+[sum(i>0 for i in delta)]
        summary[name+str(y)]=row
for entry in (root/'stage1.sha256').read_text(encoding='utf-8-sig').splitlines():
    digest,file=entry.split()
    assert hashlib.sha256((root.parent/file).read_bytes()).hexdigest().upper()==digest.upper()
for series in json.loads((root/'load.json').read_text(encoding='utf-8-sig'))['timings']:
    assert median(series['series'])==series['median']
campaign=json.loads((root/'paired.json').read_text(encoding='utf-8-sig'))
for label,s in campaign['summary'].items():
    group=[r for r in campaign['pairs'] if f"{r['model']}-{r['growth']}-{r['thaw']}"==label]
    assert len(group)==8
    for k in ['depart','returns','empty','pct','kg']:
        assert abs(s[k]-mean(r[k] for r in group))<.00001
print(json.dumps(summary,ensure_ascii=False,indent=2))
