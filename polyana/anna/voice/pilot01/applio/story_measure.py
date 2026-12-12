from timbre import embed
from pathlib import Path
import numpy as np,soundfile as sf,json,librosa
from scipy.signal import resample_poly
d=Path('Anna01/story')
names=['actual','result','rvc5','rvc10']
base=embed(d/'actual.wav')
data={}
for k in names:
 p=d/(k+'.wav')
 x,s=sf.read(p)
 w=resample_poly(x,16000,s)
 y=w[15360:] if k=='actual' else w
 f0,flag,_=librosa.pyin(y,sr=16000,fmin=90,fmax=650,frame_length=1024,hop_length=160)
 sim=round(float(base@embed(p)),3)
 vals=[round(float(i)) for i in np.nanpercentile(f0,[10,50,90])]
 end=[round(float(i)) for i in np.nanpercentile(f0[-110:],[50,90])]
 data[k]=dict(duration=len(w)/16000,cosine=sim,f0=vals,end=end)
 print(k,data[k])
 np.save(d/(k+'.npy'),f0)
(d/'comparison.json').write_text(json.dumps(data,indent=2))
