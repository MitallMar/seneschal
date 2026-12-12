import numpy as np,soundfile as sf,json,hashlib
from pathlib import Path
src=Path('../Anna_Voice/experiments/Pilot01')
rows=json.loads((src/'catalog.json').read_text(encoding='utf8'))
out=Path('Anna01/data');out.mkdir(exist_ok=True)
manifest=[]
for x in rows:
 if x['split']!='candidate':continue
 p=src/'candidate'/(x['id']+'.wav')
 w,s=sf.read(p)
 assert s==44100 and np.isfinite(w).all() and len(w)==441*(x['z']-x['a'])
 def parts(i,j):
  if j-i<=650:return [(i,j)]
  middle=(i+j)//2
  m=min(range(middle-39,middle+40),key=lambda q:np.mean(w[(q-2)*441:(q+2)*441]**2))
  return parts(i,m)+parts(m,j)
 for idx,(i,j) in enumerate(parts(0,len(w)//441)):
  y=w[i*441:j*441].copy()
  y[:88]*=np.linspace(0,1,88);y[-88:]*=np.linspace(1,0,88)
  dst=out/(p.stem+'_'+str(idx)+'.wav')
  sf.write(dst,y,s,subtype='PCM_24')
  manifest.append(dict(source=p.name,file=dst.name,start=i/100,end=j/100,sha256=hashlib.sha256(dst.read_bytes()).hexdigest()))
assert len({x['source'] for x in manifest})==260
print(len(manifest),sum(x['end']-x['start'] for x in manifest))
Path('Anna01/manifest.json').write_text(json.dumps(manifest,indent=2))
