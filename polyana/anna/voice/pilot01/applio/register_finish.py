from pathlib import Path
import numpy as np,soundfile as sf
from scipy.signal import butter,sosfiltfilt
d=Path('Anna01/register')
for key,target in [('control','B'),('lower','L'),('deep','D')]:
 y,s=sf.read(d/(key+'.wav'));t=np.arange(len(y))/s
 # Gentle broad correction, no gain on sibilants
 band=sosfiltfilt(butter(2,[1300,2500],fs=s,btype='bandpass',output='sos'),y)
 z=y-.16*band
 z*=10**(np.interp(t,[0,7.9,8.35,9.3,10.6,11.86,12.24,12.62,12.76,13.4,13.7],[-.65,-.65,.85,.1,0,.4,1,1,2.4,2.6,0])/20)
 a,b,n=round(s*12.335),round(s*12.561),round(s*.025)
 w=np.linspace(0,1,n)
 z=np.r_[z[:a],z[a:a+n]*(1-w)+z[b:b+n]*w,z[b+n:]]
 assert abs(z).max()<.94
 sf.write(d/(target+'.wav'),z,s,subtype='PCM_24')
