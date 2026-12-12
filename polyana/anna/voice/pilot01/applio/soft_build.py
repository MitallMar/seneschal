from soft_stats import *
from scipy.signal import stft,istft
from scipy.ndimage import gaussian_filter1d
import hashlib
x=norm(read('register/T'))
live=norm(read('story/actual'))
t=np.arange(len(x))/sr
# Before 1st vowel and across sentence boundaries; preserve consonants.
env=np.interp(t,[0,.037,.051,.097,.18,.36,3.98,4.18,4.33,4.44,4.515,4.565,4.7,7.77,7.92,8.05,8.16,8.27,8.31,8.43,12.75,13.07,13.18,13.24,13.32,13.44,13.514],
[-15,-13,-6,-2.8,-1.2,0,0,-1.1,-3,0,0,-2.7,0,0,-1,0,1.1,0,-2.5,0,0,0,-1.6,-.6,1.1,2,-14])
def ramp(y):
 return y*10**(gaussian_filter1d(env,200)/20)
f,tt,z=stft(x,sr,nperseg=1536,noverlap=1296)
# Low and mid frequencies are preserved. Avoid over-bright sibilants.
freq=np.interp(f,[0,2600,3600,5200,7600,10500,14500,17000,24000],[0,0,1.2,2.4,3.2,3.2,2.2,0,0])
hi=db(np.sum(abs(z[(f>5000)&(f<12000)])**2,axis=0))
soft=np.interp(gaussian_filter1d(hi,2),[-80,-55,-43,-34,-23],[.25,1,1,.65,.22])
weight=np.interp(tt,[0,4.2,4.55,7.95,8.3,14],[1.45,1.45,.64,.64,1.02,1.02])
gain=freq[:,None]*weight*soft
_,air=istft(z*10**(gain/20),sr,nperseg=1536,noverlap=1296)
air=air[:len(x)]
def breath(a,b,g):
 y=live[round(a*sr):round(b*sr)].copy()*10**(g/20)
 w=np.sin(np.linspace(0,np.pi/2,1200))**2
 y[:1200]*=w;y[-1200:]*=w[::-1]
 return y
intro=breath(.327,.915,-10)
pause=breath(8.57,8.755,-7)
tail=breath(13.655,13.85,-6)
body=ramp(air)
hybrid=np.r_[intro,np.zeros(960),body,np.zeros(len(tail))]
off=len(intro)+960
for start,y in [(4.35,pause),(13.433,tail)]:
 i=round(start*sr)+off
 hybrid[i:i+len(y)]+=y
def bands(y):
 f,p=welch(norm(y),sr,nperseg=2048)
 return [round(float(db(p[(f>=a)&(f<b)].sum()/p.sum())),2) for a,b in [(5000,12000),(3000,5000),(12000,16000)]]
data={}
for k,y in [('live',read('story/spoken')),('vox',read('story/result')),('before',x),('edges',ramp(x)),('air',air),('both',body),('breath',hybrid)]:
 y=norm(y)
 assert abs(y).max()<.94 and np.isfinite(y).all()
 sf.write(d/(k+'.wav'),y,sr,subtype='PCM_24')
 start=off if k=='breath' else 0
 z=y[start:];end=3.32 if k=='live' else 4.49
 data[k]=dict(seconds=len(y)/sr,offset=start/sr,bands=bands(z),first=bands(z[:round(end*sr)]),peak=round(float(abs(y).max()),4))
 print(k,data[k])
(d/'stats.json').write_text(json.dumps(data,indent=2))
