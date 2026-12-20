"""Aggregate completed stages including discarded variants. Reads only this experiment."""
from pathlib import Path
import sys,json,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from batch import items
run=Path(sys.argv[1])
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
groups={}
for folder in [run,run/'rebuild01',run/'rebuild02']:
    if not folder.exists():continue
    for obj,dir in items(folder):
        for stage in ['text','turn','mesh','qa','fix/checked','alt/checked']:
            file=dir/(stage+'.json')
            if file.exists():
                name=('repeat_' if folder!=run else '')+stage.split('/')[0]
                groups.setdefault(name,[]).append(read(file)['seconds'])
records=[read(f) for f in (run/'molmo').glob('*_*.json')]
groups['vision_load']=[read(run/'molmo/load.json')['seconds']]
groups['vision']=[r['seconds'] for r in records]
meters={}
for mode in ['descriptions','visual']:
    path=run/(mode+'-meter.json')
    if path.exists():
        t=read(path)
        groups[mode]=[t['seconds']]
        meters[mode]=dict(uncached=t['input']-t['cached'],cached=t['cached'],output=t['output'],total=t['input']+t['output'])
stats={k:dict(n=len(v),seconds=round(sum(v),3)) for k,v in groups.items()}
totals=dict(stages=stats,aggregate_seconds=round(sum(sum(v) for v in groups.values()),3),
            dsh=meters,molmo=dict(input=sum(r['prompt_tokens'] for r in records),
                                  generated=sum(r['generated'] for r in records),
                                  gpu_mib=max(r['gpu_peak_mib'] for r in records)))
(run/'metrics.json').write_text(json.dumps(totals,indent=2),encoding='utf-8')
print(json.dumps(totals,ensure_ascii=False))
