from pathlib import Path
import numpy as np,soundfile as sf,json,librosa
from scipy.signal import resample_poly
exec(Path('timbre.py').read_text(encoding='utf-8-sig').split('refs=')[0])
d=Path('Anna01/intonation')
ref=embed(d.parent/'story/actual.wav')
data={}
for k in ['baseline','balanced','strong','mid','full','lowindex','smooth','noindex']:
 p=d/(k+'.wav')
 x,s=sf.read(p)
 w=resample_poly(x,16000,s)
 f0,flag,_=librosa.pyin(w,sr=16000,fmin=90,fmax=650,frame_length=1024,hop_length=160)
 sim=round(float(ref@embed(p)),3)
 vals=[round(float(i)) for i in np.nanpercentile(f0,[10,50,90])]
 end=[round(float(i)) for i in np.nanpercentile(f0[-110:],[50,90])]
 data[k]=dict(duration=len(w)/16000,cosine=sim,f0=vals,end=end)
 print(k,data[k])
 np.save(d/(k+'.npy'),f0)
 (d/'comparison.json').write_text(json.dumps(data,indent=2))
