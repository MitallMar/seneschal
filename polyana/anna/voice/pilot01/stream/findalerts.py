import numpy as np,soundfile as sf
from scipy.signal import fftconvolve,find_peaks
from scipy.ndimage import uniform_filter1d
k='3_2'
s=np.load('score_'+k+'.npy')
print('dips',[(i,round(float(s[i]),2)) for i in find_peaks(-s,distance=6,height=-.50)[0]])
x=sf.read('raw/3_2.wav',dtype='float32')[0].mean(1)
# Match repeated alert sounds from the local mix after pre-emphasis.
from scipy.signal import resample_poly
x=np.diff(resample_poly(x,40,441))
for a,b in [(1792.7,1794),(1796,1797.5),(2224.8,2225.8),(2357.5,2358.5),(2428.3,2429.3),(117,119),(655,657)]:
 p=x[int(a*4000):int(b*4000)]
 c=fftconvolve(x,p[::-1],mode='valid')/(np.maximum(uniform_filter1d(x*x,len(p))[len(p)//2:len(p)//2+len(x)-len(p)+1],1e-10)*len(p)*(p@p))**.5
 peaks=find_peaks(c,distance=16000,height=.11)[0]
 print(a,[(round(i/4000,2),round(float(c[i]),2)) for i in sorted(peaks,key=lambda i:-c[i])[:25]])
