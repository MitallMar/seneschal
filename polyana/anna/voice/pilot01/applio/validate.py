from pathlib import Path
import numpy as np, faiss, soundfile as sf,json,hashlib
l=Path('logs/Anna01')
index=faiss.read_index(str(l/'Anna01.index'))
m=json.loads(Path('Anna01/manifest.json').read_text())
for x in m:
 f=Path('Anna01/data')/x['file']
 assert hashlib.sha256(f.read_bytes()).hexdigest()==x['sha256']
t=[];n=0;seconds=0
for f in (l/'sliced_audios').glob('*.wav'):
 x=sf.info(f);assert x.samplerate==40000
 seconds+=x.duration
 ft=np.load(l/'extracted'/(f.stem+'.npy'))
 assert ft.shape[1]==768 and np.isfinite(ft).all()
 n+=len(ft)
 y=np.load(l/'f0_voiced'/(f.name+'.npy'))
 assert np.isfinite(y).all()
 t.extend(y[y>0].tolist())
assert n==index.ntotal
print(len(m),seconds,n,index.d,np.percentile(t,[10,50,90]))
