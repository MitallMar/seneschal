from pathlib import Path
import numpy as np,soundfile as sf,json
from scipy.signal import resample_poly,welch
base=Path('Anna01')
d=base/'softness';d.mkdir(exist_ok=True)
sr=48000
def read(k):
 y,s=sf.read(base/(k+'.wav'))
 return resample_poly(y,sr,s)
def norm(y):return y*.075/np.std(y)
def db(p):return 10*np.log10(p+1e-14)
def report(y):
 y=norm(y)
 f,p=welch(y,sr,nperseg=2048)
 bounds=[0,150,500,1200,3000,5000,8000,10000,12000,15000,18000,20000]
 bands=[round(float(db(p[(f>=a)&(f<b)].sum()/p.sum())),1) for a,b in zip(bounds,bounds[1:])]
 levels=db(np.mean(y[:len(y)//480*480].reshape(-1,480)**2,axis=1))
 return dict(bands=bands,start=levels[:22].round().astype(int).tolist(),end=levels[-25:].round().astype(int).tolist(),pct=np.percentile(levels,[5,10,25,50,90,95]).round(1).tolist())
if __name__=='__main__':
 for k in ['story/spoken','story/result','story/rvc5','intonation/full','register/T']:
  x=read(k);print(k,report(x))
 for k in ['story/spoken','story/result','register/T']:
  x=read(k)
  print(k,'Phrases', [report(x[int(a*sr):int(b*sr)])['bands'][5:9] for a,b in ([(0,3.32),(3.48,7.53),(7.7,12.86)] if k=='story/spoken' else [(0,4.49),(4.5,8.15),(8.2,14)])])
