"""Render the ten Salt Arch parts via an activated local Berlin Free Orchestra rack."""
from pathlib import Path
import sys, time, math
import numpy as np
import soundfile as sf
import arch
import rack

RATE = 48000
CHANNEL = (1,1,2,0,3,4,5,6,7,8)
OFFSET = .6


def performance(i, drum):
    channel = CHANNEL[i]
    out = []
    def note(t,n,v,length):
        out.append((bytes([144+channel,n,v]),t))
        out.append((bytes([128+channel,n,0]),t+length))
    def cc(t,k,v):
        out.append((bytes([176+channel,k,v]),t))
    cc(.02,11,122)
    cc(.03,1,96)
    src=arch.events[i]
    ends={n:[] for _,n,_ in src}
    for tick,n,v in src:
        if not v:ends[n].append(tick)
    old=None
    for tick,n,v in src:
        if not v:continue
        length=(ends[n].pop(0)-tick)/1920
        short=length < .27 or (i in (3,4,6) and length<.6)
        t=OFFSET+tick/1920-(.035 if short else .08)
        if i<8:
            key=(24 if i<4 else 96)+int(short)
            if key!=old:
                note(t-.03,key,100,.018)
                old=key
            level=min(120,round(12+v*.92))
            cc(t-.017,1,level)
            if not short and length>.39:
                for j in range(1,9):
                    cc(t+length*j/10,1,min(125,level+round(12*math.sin(j*.52))))
        if i==9:n=drum
        note(t,n,v,length)
    return sorted(out,key=lambda pair: pair[1])


if __name__=='__main__':
    base=Path(sys.argv[1])
    directory=base/sys.argv[2]
    directory.mkdir(exist_ok=True)
    a=rack.load()
    a.raw_state=(base/'ensemble3.bin').read_bytes()
    time.sleep(3)
    for index in map(int,sys.argv[4:]):
        if index == 10:
            ev=[]
            for ch,n,v in [(0,50,96),(1,77,91),(1,69,85),(2,62,97),
                           (3,38,98),(4,62,77),(5,45,64),(6,50,80),(7,50,96),(8,36,88)]:
                if ch<7:
                    key=24 if ch<3 else 96
                    ev.extend([(bytes([144+ch,key,90]),.1),(bytes([128+ch,key,0]),.16)])
                t=.6-(.08 if ch<7 else .025)
                ev.extend([(bytes([176+ch,1,v]),.25),(bytes([144+ch,n,v]),t),
                           (bytes([128+ch,n,0]),1.47)])
            result=a(sorted(ev,key=lambda x:x[1]),5,RATE,buffer_size=512)
            print('Cadence',abs(result).max())
            sf.write(directory/'Cadence.wav',result.T,RATE,subtype='FLOAT')
            continue
        ev=performance(index,int(sys.argv[3]))
        result=a(ev,68, RATE,buffer_size=512)
        peak=float(abs(result).max())
        print(arch.parts[index],peak,float(np.std(result)),flush=True)
        if not np.isfinite(peak) or peak<.0001:raise ValueError(index)
        sf.write(directory/f'{index:02}.wav',result.T,RATE,subtype='FLOAT')
