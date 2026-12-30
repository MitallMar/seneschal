"""Level-match without compressing. Never reveal the key on stdout."""
import json,secrets,subprocess,sys,hashlib,os
from pathlib import Path
import soundfile as sf
import numpy as np

def measure(path):
    p=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(path),'-af',
                      'loudnorm=print_format=json','-f','null','-'],capture_output=True,check=True)
    stats=json.loads(p.stderr[p.stderr.rfind(b'{'):p.stderr.rfind(b'}')+1])
    return float(stats['input_i']),float(stats['input_tp'])

base=Path(sys.argv[1])
dest=base/'Listen'
dest.mkdir(exist_ok=True)
assert not any(dest.iterdir()) and not (base/'answer.json').exists()
sources=[base/'strings.wav',base/('Gate'+sys.argv[2]+'_00001.flac')]
data=[measure(path) for path in sources]
goal=min(-17.,*(i-tp-1.6 for i,tp in data))
order=secrets.choice([[0,1],[1,0]])
key={}
for label,idx in zip('AB',order):
    src=sources[idx]
    x,r=sf.read(src)
    assert r==48000 and x.shape[1]==2 and 89*r<len(x)<=90*r
    x[-2400:]*=np.linspace(1,0,2400)[:,None]
    x=np.pad(x,((0,r*90-len(x)),(0,0)))
    x*=10**((goal-data[idx][0])/20)
    assert np.isfinite(x).all() and abs(x).max()<1
    file=dest/(label+'.wav')
    sf.write(file,x,r,subtype='PCM_24')
    i,tp=measure(file)
    assert abs(i-goal)<.15 and tp<=-1 and sf.info(file).frames==4320000
    key[label]=dict(source=src.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                    LUFS=i,dBTP=tp)
with (base/'answer.json').open('x') as f:json.dump(key,f,indent=2)
for file in dest.glob('*.wav'):os.utime(file,(1704067200,1704067200))
assert len(set(f.stat().st_size for f in dest.glob('*.wav')))==1
print('LUFS target',round(goal,2),'delta',round(abs(key['A']['LUFS']-key['B']['LUFS']),2))
