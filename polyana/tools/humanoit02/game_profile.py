"""Audit independent UE -game profiler captures. No engine paths or raw metadata are exported."""
import csv,json,math,re,statistics as st,sys
from pathlib import Path
from collections import Counter
lab=Path(sys.argv[1]);run=sys.argv[2]
assert lab==Path('C:/Polyana/00/03_Codex/Humanoit02') and re.fullmatch(r'game[A-Z][0-9]*',run)
partial='--partial' in sys.argv
folder=lab/'evidence'/run
plan=json.loads((folder/'plan.json').read_text(encoding='utf-8-sig'))
ids=[r['id'] for r in json.loads(Path(__file__).with_name('residents.json').read_text(encoding='utf8'))]
metrics={'frame':'FrameTime','gpu':'GPUTime','calls':'RHI/DrawCalls','primitives':'RHI/PrimitivesDrawn',
         'render':'RenderThreadTime','game':'GameThreadTime','rhi':'RHIThreadTime','localMB':'GPUMem/LocalUsedMB'}
def parse_name(case):
    if case=='TownLineup':return 'mix',10
    if case=='TownCrowd':return 'mix',48
    if case.startswith('Empty'):return 'empty',int(case[5:])
    base,n=case[4:].rsplit('x',1)
    assert case.startswith('Only') and base in ids
    return base,int(n)
def audit(entry):
    tag=entry['tag'];name=entry['name']
    case,size=parse_name(name)
    n=0 if case=='empty' else size
    assert size in [10,48]
    logfile=folder/(tag+'.log')
    log=logfile.read_text(encoding='utf-8-sig',errors='replace')
    assert 'Log file closed' in log
    assert 'LogWorld: Bringing World /Game/Townsfolk/'+name+'.'+name+' up for play' in log
    for cmd in ('r.ScreenPercentage = "100"','r.MotionBlurQuality = "0"','r.EyeAdaptationQuality = "0"','t.MaxFPS = "0"'):
        assert cmd in log,(tag,cmd)
    assert 'Failed to compile Material' not in log and 'Fatal error:' not in log
    p=lab/'UE59/Saved/Profiling/CSV'/(tag+'.csv')
    with p.open(encoding='utf-8-sig',errors='replace') as f: rows=list(csv.reader(f))
    assert len(rows)==1203 and rows[-1][0]=='[HasHeaderRowAtEnd]'
    header=rows[-2];meta=rows[-1]
    assert header[:len(rows[0])]==rows[0]
    for key,expected in [('systemresolution.resx','1920'),('systemresolution.resy','1080'),('rhiname','D3D12'),('vsyncenabled','0')]:
        assert meta[meta.index('['+key+']')+1]==expected,(tag,key)
    trimmed=rows[501:1101]
    assert len(trimmed)==600
    def column(label):
        index=header.index(label)
        values=[float(row[index]) for row in trimmed]
        assert all(math.isfinite(x) and x>=0 for x in values)
        return values
    ticks='Ticks/SkeletalMeshComponent'
    tasks='AnimationParallelEvaluation/NumberOfTasks'
    for k in (ticks,tasks):
        if k not in header and n==0:continue
        vs=column(k)
        assert st.median(vs)==n,(tag,k,min(vs),st.median(vs),max(vs))
    table={k:column(v) for k,v in metrics.items()}
    for key in ('gpu','frame','calls','primitives'):
        assert min(table[key])>0,(tag,key)
    # GPUMem is sampled asynchronously. Ignore null samples, explicitly report coverage.
    valid=[x for x in table['localMB'] if x>0]
    assert len(valid)>300,(tag,'valid local MB',len(valid))
    table['localMB']=valid
    stats={k:st.median(v) for k,v in table.items()}
    for k in ('gpu','frame'):
        stats[k+'95']=st.quantiles(table[k],n=100,method='inclusive')[94]
    return dict(tag=tag,case=case,size=size,count=n,rep=entry['block'],valid_memory=len(valid),values=stats)
done=set((lab/'logs'/(run+'.out')).read_text(encoding='utf-8-sig').splitlines()) if partial else None
measures=[]
for i,entry in enumerate(plan):
    assert entry['tag']==f"{run}_{i:03d}_{entry['name']}"
    if partial and 'ok '+entry['tag'] not in done:continue
    measures.append(audit(entry))
print('validated',len(measures),'of',len(plan))
if not measures:sys.exit(0)
fields=list(measures[0]['values'])
def median(rows):return {f:st.median(m[f] for m in rows) for f in fields}
def diff(a,b):return {f:a[f]-b[f] for f in fields}
def compact(a):return {k:round(v,5) for k,v in a.items()}
def span(a):return [round(min(a),5),round(max(a),5)]
if not partial:
    assert len(measures)==int((folder/'complete.txt').read_text())==len(plan)
    assert len(list((lab/'UE59/Saved/Profiling/CSV').glob(run+'_*.csv')))==len(plan)
sizes={}
blocks=sorted(set(x['block'] for x in plan))
for size in [10,48]:
    samples=[x for x in measures if x['size']==size]
    weights=Counter(ids[i%10] for i in range(size))
    comparisons=[]
    for rep in blocks:
        phase=[x for x in samples if x['rep']==rep]
        if partial and len(phase)<12:continue
        assert Counter(x['case'] for x in phase)==Counter(ids+['empty','mix'])
        controls={x['case']:x['values'] for x in phase if x['case'] in ids}
        empty,=[x['values'] for x in phase if x['case']=='empty']
        observed,=[x['values'] for x in phase if x['case']=='mix']
        matched={f:sum(weights[c]*controls[c][f] for c in ids)/size for f in fields}
        comparisons.append(dict(rep=rep,matched=matched,mixed=observed,empty=empty,difference=diff(observed,matched),cost=diff(observed,empty)))
    if not comparisons:continue
    summary={k:compact(median([row[k] for row in comparisons])) for k in ('matched','mixed','empty','cost','difference')}
    for k in ('matched','mixed','empty','cost','difference'):
        summary[k+'_span']={f:span([row[k][f] for row in comparisons]) for f in fields}
    summary['delta_pct']={f:round(100*st.median(row['difference'][f]/row['matched'][f] for row in comparisons),3) for f in fields}
    summary['per_model']={case:compact(median([x['values'] for x in samples if x['case']==case])) for case in ids}
    summary['blocks']=[dict(rep=r['rep'],**{k:compact(v) for k,v in r.items() if k!='rep'}) for r in comparisons]
    summary['weights']=dict(weights)
    sizes[str(size)]=summary
    print('size',size,'blocks',len(comparisons),'empty/matched/mixed/delta')
    for f in ['gpu','frame','calls','localMB']:
        print(f,*[round(summary[k][f],4) for k in ('empty','matched','mixed','difference')])
if partial:sys.exit(0)
assert len(sizes)==2
report=dict(run=run,groups=len(measures),samples=1200,trim=[500,100],resolution=[1920,1080],active_samples=600*len(measures),sizes=sizes,
            memory_coverage=span([x['valid_memory'] for x in measures]))
(lab/'logs'/(run+'-results.json')).write_text(json.dumps(report,indent=2))
with (lab/'logs'/(run+'-groups.csv')).open('w',encoding='utf8',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['tag','case','layout','count','rep','memory_n']+fields)
    for x in measures:
        writer.writerow([x[k] for k in ['tag','case','size','count','rep','valid_memory']]+[x['values'][k] for k in fields])
