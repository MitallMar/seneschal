from pathlib import Path
import numpy as np,soundfile as sf,json,librosa
from scipy.signal import resample_poly
r=Path('../Anna_Voice/experiments/Pilot01/control')
z={}
for p in sorted(r.glob('*.wav')):
 x,s=sf.read(p);w=resample_poly(x,16000,s)
 y=librosa.pyin(w,sr=16000,fmin=90,fmax=650,frame_length=1024,hop_length=160)[0]
 z[p.name]=np.nanpercentile(y,[10,50,90]).round().tolist()
print(z)
Path('Anna01/register/references.json').write_text(json.dumps(z,indent=2))
