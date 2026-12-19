"""Validate the three live UE runs per case and summarise the profiler output."""
import sys,json,csv,statistics as st
import re,math,struct
from pathlib import Path
lab=Path(sys.argv[1])
folder=lab/'UE59/Saved/Profiling/CSV'
def read_csv(path):
 with path.open(encoding='utf-8-sig',errors='replace') as f:
  lines=list(csv.reader(f))
  # UE appends counters as they first appear, then writes a complete second header.
  header=lines[-2]
  assert lines[-1][0]=='[HasHeaderRowAtEnd]' and header[:len(lines[0])]==lines[0]
  end=max(header.index(col) for col in metrics.values())
  rows=lines[1:-2]
  assert all(end<len(r)<=len(header) for r in rows)
  return header,rows
run=sys.argv[2]
assert re.fullmatch('ue[A-Z][0-9]*',run)
d=lab/'evidence'/run
assert (d/'complete.txt').read_text()=='finished 30 groups'
s=json.loads((d/'series.json').read_text())
assert len(s)==30
metrics={'frame':'FrameTime','gpu':'GPUTime','calls':'RHI/DrawCalls','primitives':'RHI/PrimitivesDrawn'}
sets={}
for i,x in enumerate(s):
    case=x['case'];n=x['count'];tag=x['tag']
    assert case in ('CinderPlay','CinderFull','CinderStreet') and n in (0,1,16,48)
    assert tag==f'{run}_{i:02d}_{case}_{n}'
    assert len(x['phases'])==len(x['after'])==len(x['head_delta'])==n
    assert all(abs(a-b)>1e-5 for a,b in zip(x['phases'],x['after']))
    assert all(h>0 for h in x['head_delta'])
    head,rows=read_csv(folder/(tag+'.csv'))
    assert len(rows)==x['frames']==200,(tag,len(rows))
    table={key:[float(t[head.index(col)]) for t in rows[10:-10]] for key,col in metrics.items()}
    assert all(math.isfinite(x) and x>0 for col in table.values() for x in col)
    stats={k:st.median(v) for k,v in table.items()}
    stats['host']=st.median(x['host_ms'])
    assert abs(stats['host']-stats['frame'])<1.6,(tag,stats)
    stats['gpu95']=st.quantiles(table['gpu'],n=100,method='inclusive')[94]
    key=case+'_'+str(n) if n else 'empty'
    item=sets.setdefault(key,{'runs':[]})
    item['runs'].append({k:round(v,5) for k,v in stats.items()})
    if i<10:
        png=d/(tag+'.png')
        assert struct.unpack('>II',png.read_bytes()[16:24])==(1014,550)
        item['image']=png.name
assert len(sets)==10
for key,item in sets.items():
    samples=item['runs']
    assert len(samples)==3 and 'image' in item
    for metric in samples[0]:
        vals=[x[metric] for x in samples]
        item[metric]=round(st.median(vals),3)
        if metric=='gpu':item['range']=[round(min(vals),3),round(max(vals),3)]
    print(key,item['gpu'],item['range'],item['frame'],item['calls'])
for n in (1,16,48):
    play,street,full=[sets[case+'_'+str(n)] for case in ('CinderPlay','CinderStreet','CinderFull')]
    assert full['primitives']>play['primitives'] and play['calls']>street['calls']
    assert abs(play['primitives']/street['primitives']-1)<.01
report=dict(run=run,groups=len(s),samples=200,trim=10,resolution=[1014,550],cases=sets)
(lab/'logs'/(run+'-results.json')).write_text(json.dumps(report,indent=2))
