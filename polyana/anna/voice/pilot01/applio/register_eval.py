from pathlib import Path
import numpy as np,soundfile as sf,json,librosa
from scipy.signal import stft,istft,resample_poly
from scipy.ndimage import gaussian_filter1d
d=Path('Anna01/register')
for src,dst in [('B','T'),('L','LT')]:
 x,s=sf.read(d/(src+'.wav'))
 f,t,z=stft(x,s,nperseg=1600,noverlap=1280,nfft=2048)
 env=gaussian_filter1d(gaussian_filter1d(20*np.log10(abs(z)+1e-6),10,axis=0),2,axis=1)
 offset=np.minimum(f/.94/(f[1]-f[0]),len(f)-1.001)
 a=offset.astype(int);frac=(offset-a)[:,None]
 delta=env[a]*(1-frac)+env[a+1]*frac-env
 mask=np.interp(f,[0,320,700,3900,6000,20000],[0,0,1,1,0,0])[:,None]
 weight=gaussian_filter1d((np.max(abs(z[(f>150)&(f<600)]),axis=0)>.006).astype(float),2)
 gain=mask*weight*(np.clip(delta,-4,4)-np.interp(f,[0,900,2600,5000],[0,0,.8,.8])[:,None])
 _,y=istft(z*10**(gain/20),s,nperseg=1600,noverlap=1280,nfft=2048)
 y=y[:len(x)];y*=np.std(x)/np.std(y)
 assert abs(y).max()<1
 sf.write(d/(dst+'.wav'),y,s,subtype='PCM_24')
exec(Path('timbre.py').read_text(encoding='utf-8-sig').split('refs=')[0])
ref=embed(d.parent/'story/spoken.wav')
data={}
for k in ['live','B','L','D','T','LT']:
 p=d/(k+'.wav') if k!='live' else d.parent/'story/spoken.wav'
 x,s=sf.read(p)
 w=resample_poly(x,16000,s)
 f0,_,_=librosa.pyin(w,sr=16000,fmin=90,fmax=650,frame_length=1024,hop_length=160)
 np.save(d/(k+'.npy'),f0)
 start=348 if k=='live' else 451
 body=760 if k=='live' else 830
 hz=lambda x:round(float(np.nanmedian(x)),1)
 f,t,z=stft(w,16000,nperseg=640,noverlap=480)
 t=t[:len(f0)];z=z[:,:len(t)]
 valid=np.isfinite(f0[:len(t)])&(t<body*.01)&(abs(z[f<650]).max(0)>.01)
 power=abs(z[:,valid])**2
 ratio=10*np.log10(power[(f>1200)&(f<4000)].sum()/power[(f>150)&(f<1200)].sum())
 data[k]=dict(seconds=len(x)/s,first=hz(f0[:start]),body=hz(f0[:body]),all=hz(f0),end=hz(f0[-110:]),similarity=round(float(ref@embed(p)),3),balance=round(float(ratio),2))
 print(k,data[k])
 (d/'metrics.json').write_text(json.dumps(data,indent=2))
