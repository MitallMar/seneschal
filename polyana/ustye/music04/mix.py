"""Balance the recorded parts and wrap the room tail across the downbeat."""
import sys,subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter,sosfilt

base=Path(sys.argv[1])
dest=base/sys.argv[2]
source=base/(sys.argv[3] if len(sys.argv)>3 else 'Stems')
dest.mkdir(exist_ok=True)
sr=48000
n=sr*64
mix=np.zeros((sr*68,2))
levels=[1,-5,-3,3,-1,-7,-8,1,-1,-9]
pan=[-.17,-.05,.09,.12,.1,-.08,.08,0,-.04,0]
for i,(db,p) in enumerate(zip(levels,pan)):
    audio,rate=sf.read(source/f'{i:02}.wav')
    assert rate==sr and audio.shape==mix.shape and np.isfinite(audio).all()
    assert np.max(abs(audio))>.005
    mix+=audio*10**(db/20)*np.sqrt([1-p,1+p])
mix=sosfilt(butter(2,29,btype='highpass',fs=sr,output='sos'),mix,axis=0)
mix[:2400]*=np.linspace(0,1,2400)[:,None]
mix[-24000:]*=np.linspace(1,0,24000)[:,None]
mix=np.tanh(mix*1.42)*.9
start=int(.48*sr)
loop=mix[start:start+n].copy()
tail=mix[start+n:]
loop[:len(tail)]+=tail
loop[-start:]+=mix[:start]
ending,rate=sf.read(source/'Cadence.wav')
assert rate==sr and len(ending)==5*sr
song=np.pad(mix,((0,sr),(0,0)))
song[n:]+=np.tanh(ending*.95)*.87
song[-sr:]*=np.linspace(1,0,sr)[:,None]
scale=.88/max(abs(loop).max(),abs(song).max())
for title,pcm in [('SaltArch',song[start:]),('SaltArch-Loop',loop)]:
    wav=dest/(title+'.wav')
    sf.write(wav,pcm*scale,sr,subtype='PCM_24')
    subprocess.run(['ffmpeg','-v','error','-n','-i',str(wav),'-metadata','title=У соляной арки',
                    '-c:a','libmp3lame','-q:a','1',str(wav.with_suffix('.mp3'))],check=True)
    print(title,len(pcm)/sr,np.std(pcm*scale),abs(pcm*scale).max())
print('boundary step',abs(loop[-1]-loop[0]).max())
