from pathlib import Path
import numpy as np,json,csv,re
from scipy.ndimage import uniform_filter1d
p=Path('../Anna_Voice/experiments/Pilot01')
rows=json.loads((p/'catalog.json').read_text(encoding='utf8'))
m=json.loads(Path('Anna01/manifest.json').read_text())
train={x['source'][:-4] for x in m}
assert train=={x['id'] for x in rows if x['split']=='candidate'}
print('first',min(x['start'] for x in rows if x['id'] in train and x['k']=='3_1'))
def stats(y):
 mask=uniform_filter1d(y,7)<-39
 gaps=np.where(np.diff(np.r_[False,mask,False]))[0].reshape(-1,2)
 lengths=[b-a for a,b in gaps if b-a>=20]
 return round(100*sum(lengths)/len(y),2),len(lengths),sum(v>=40 for v in lengths)
cache={k:np.load(p/(k+'.npy'))[1] for k in {x['k'] for x in rows}}
output=[]
for x in rows:
 y=cache[x['k']][x['a']:x['z']]
 syll=len(re.findall('[аоуыэеёиюя]',x['text'].lower()))
 v,g,l=stats(y)
 output.append(dict(id=x['id'],start=x['start'],end=x['end'],dur=x['dur'],train=x['id'] in train,syll_s=round(syll/x['dur'],2),pause_pct=v,gaps=g,long_gaps=l,txt=x['text']))
f=Path('Anna01/phrasing/rate.csv')
with f.open('w',encoding='utf-8-sig',newline='') as h:
 w=csv.DictWriter(h,fieldnames=output[0]);w.writeheader();w.writerows(output)
def report(label,data):
 print(label,len(data),round(sum(x['dur'] for x in data),2),'syll/sec',np.percentile([x['syll_s'] for x in data],[25,50,75]).round(2),'no gap 200/400 ms',sum(x['gaps']==0 for x in data),sum(x['long_gaps']==0 for x in data),'pct',round(sum(x['pause_pct']*x['dur'] for x in data)/sum(x['dur'] for x in data),2))
for cond in [True,False]:report(cond,[x for x in output if x['train'] and x['id'].startswith('3_2')==cond])
for j in range(4):
 a=j*660
 print('continuous',j,stats(cache['3_2'][a*100:(a+660)*100]))
 report(j,[x for x in output if x['id'].startswith('3_2') and a+300<=x['start']<a+960])
for x in output:
 if x['id'] in ['3_2_095640','1_2_001253','3_2_258222']:print(x)
print('possible slow')
for x in sorted([x for x in output if x['train'] and x['syll_s']>2 and x['gaps'] and len(x['txt'])>33],key=lambda x:x['syll_s'])[:8]:print(x['id'],x['txt'][:75])
