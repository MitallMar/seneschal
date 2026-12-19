"""Audit actual PIE deliveries, then compare mixed crowds with weighted matched groups in each block."""
import csv,json,math,sys,re,struct,statistics as st
from collections import Counter
from pathlib import Path
lab=Path(sys.argv[1])
folder=lab/'UE59/Saved/Profiling/CSV'
ids=[v['id'] for v in json.loads(Path(__file__).with_name('residents.json').read_text(encoding='utf8'))]
metrics={'frame':'FrameTime','gpu':'GPUTime','calls':'RHI/DrawCalls','primitives':'RHI/PrimitivesDrawn',
         'render':'RenderThreadTime','game':'GameThreadTime','rhi':'RHIThreadTime','localMB':'GPUMem/LocalUsedMB'}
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

s=json.loads((d/'series.json').read_text())
pilot='pilot' in sys.argv[3:]
limit=10 if pilot else 130
assert len(s)==limit and (d/'complete.txt').read_text()==f'finished {limit} groups'
assert len(list(folder.glob(run+'_*.csv')))==limit
measures=[];shots=[];dims=set();changes=[]
for i,x in enumerate(s):
    case=x['case'];n=x['count'];tag=x['tag'];size=x['layout'];r=x['rep'];shift=x['shift']
    assert size in (10,48) and n in (0,size)
    assert tag==f'{run}_{i:03d}_{size}_{case}_{shift}'
    assert len(x['phases'])==len(x['after'])==len(x['head_delta'])==len(x['names'])==n
    assert (case=='empty')==(n==0)
    if case=='mix':assert x['names']==[ids[(t+shift)%len(ids)] for t in range(n)]
    else:assert case in [*ids,'empty'] and x['names']==[case]*n
    assert all(abs(a-b)>1e-5 for a,b in zip(x['phases'],x['after'])),tag
    assert all(h>0 and math.isfinite(h) for h in x['head_delta']),tag
    changes.extend(x['head_delta'])
    head,rows=read_csv(folder/(tag+'.csv'))
    assert len(rows)==x['frames']==(110 if pilot else 200),(tag,len(rows))
    table={key:[float(t[head.index(col)]) for t in rows[10:-10]] for key,col in metrics.items()}
    for key,col in table.items():
        assert all(math.isfinite(z) and z>=0 for z in col),(key,tag)
        if key in ['gpu','frame','calls','primitives']:assert min(col)>0
    stats={k:st.median(v) for k,v in table.items()}
    stats['host']=st.median(x['host_ms'])
    assert abs(stats['host']-stats['frame'])<1.6,(tag,stats)
    for k in ('gpu','frame'):
        stats[k+'95']=st.quantiles(table[k],n=100,method='inclusive')[94]
    measures.append(dict(tag=tag,case=case,size=size,count=n,rep=r,shift=shift,values=stats))
    if x['shot']:
        png=d/(tag+'.png')
        dims.add(struct.unpack('>II',png.read_bytes()[16:24]))
        shots.append(png.name)
assert len(dims)==1 and len(shots)==(10 if pilot else 26)
print('validated',len(measures),'groups',len(changes),'motions',dims)
if pilot:sys.exit(0)
fields=list(measures[0]['values'])
def median(rows):
    return {f:st.median(m[f] for m in rows) for f in fields}
def diff(a,b):
    return {f:a[f]-b[f] for f in fields}
def compact(a):
    return {k:round(v,5) for k,v in a.items()}
def span(a):
    return [round(min(a),5),round(max(a),5)]
sizes={}
for size in [10,48]:
    samples=[x for x in measures if x['size']==size]
    assert len(samples)==65
    combos=[];population=Counter()
    for rep in range(5):
        phase=[x for x in samples if x['rep']==rep]
        assert Counter(x['case'] for x in phase)==Counter(ids+['empty','mix','mix'])
        controls={x['case']:x['values'] for x in phase if x['case'] in ids}
        empty,=[x['values'] for x in phase if x['case']=='empty']
        for mixed in (x for x in phase if x['case']=='mix'):
            weights=Counter(ids[(i+mixed['shift'])%10] for i in range(size))
            population.update(weights)
            assert len(weights)==10
            matched={f:sum(weights[c]*controls[c][f] for c in ids)/size for f in fields}
            observed=mixed['values']
            combos.append(dict(rep=rep,shift=mixed['shift'],weights=weights,matched=matched,mixed=observed,empty=empty,
                 difference=diff(observed,matched),cost=diff(observed,empty)))
    assert population==Counter({case:size for case in ids})
    summary={k:compact(median([row[k] for row in combos])) for k in ('matched','mixed','empty','cost','difference')}
    for k in ('matched','mixed','empty','cost','difference'):
        summary[k+'_gpu_span']=span([row[k]['gpu'] for row in combos])
    # Treat a block, rather than a single frame, as a replicate for direction checks.
    blocks=[st.mean(row['difference']['gpu'] for row in combos if row['rep']==r) for r in range(5)]
    summary['block_delta']=[round(m,5) for m in blocks]
    summary['blocks_positive']=sum(x>0 for x in blocks)
    summary['gpu_ratio_pct']=round(100*st.median(row['difference']['gpu']/row['matched']['gpu'] for row in combos),3)
    summary['per_model']={case:compact(median([x['values'] for x in samples if x['case']==case])) for case in ids}
    sizes[str(size)]=summary
    print(size,'empty / predicted / mixed / paired delta',*[summary[k]['gpu'] for k in ('empty','matched','mixed','difference')],summary['block_delta'])
    print(size,'game / render / RHI / GPU / calls / frame',*[summary['mixed'][f] for f in ('game','render','rhi','gpu','calls','frame')])
report=dict(run=run,groups=len(s),samples=200,trim=10,resolution=list(next(iter(dims))),shots=shots,
            movement_checks=len(changes),active_samples=180*len(s),sizes=sizes)
(lab/'logs'/(run+'-results.json')).write_text(json.dumps(report,indent=2))
with (lab/'logs'/(run+'-groups.csv')).open('w',encoding='utf8',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['tag','case','layout','count','rep','shift']+fields)
    for x in measures:
        writer.writerow([x[k] for k in ['tag','case','size','count','rep','shift']]+[x['values'][k] for k in fields])
