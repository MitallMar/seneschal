"""Balance the SINE performance before matching listening levels."""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter,sosfilt
d=Path(sys.argv[1])
sr=48000
levels=[1,-4,-6,4,-2,-2,-6,8,-2,-10,-9]
pan=[-.14,-.07,0,.1,.13,-.1,.07,-.04,.04,0,-.08]
out=np.zeros((sr*93,2))
for i,(level,p) in enumerate(zip(levels,pan)):
    a,r=sf.read(d/'sections'/f'{i:02}.wav')
    assert a.shape==out.shape and sr==r
    a=sosfilt(butter(2,[80,90,80,54,30,66,40,47,32,28,83][i],btype='highpass',fs=sr,output='sos'),a,axis=0)
    if i==0: a[int(36.55*sr):int(48.55*sr)]*=.63
    out+=a*10**(level/20)*np.sqrt([1-p,1+p])
out=out[int(.48*sr):int(90.48*sr)]
out[-sr:]*=np.linspace(1,0,sr)[:,None]
sf.write(d/'strings.wav',np.tanh(out*1.12)*.94,sr,subtype='FLOAT')
