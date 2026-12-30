"""Narrow Gate, live-sampled version. Reuse the local Music04 preset."""
from pathlib import Path
import sys, time, random
import numpy as np
import soundfile as sf
import mido
import theme
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'music04'))
import rack

root=Path(sys.argv[1])
stems=root/'sections'
stems.mkdir(exist_ok=True)
rate=48000
unit=60/160/4
offset=.55
rng=random.Random(8781)
tracks=[[] for _ in range(11)]
channels=[1,1,2,0,3,4,5,6,7,8,8]
names=['First violins','Seconds','Violas','Cellos','Basses','Horns','Trombones','Bassoon','Timpani','Drum','Side']
voicing={'Dm':(38,45,53),'Bb':(34,41,50),'F':(29,36,45),'Gm':(31,38,46),
         'C':(36,43,52),'A':(33,40,49),'Eb':(39,46,55)}
def add(i,j,p,l,v,short=True):
    if b==59 or (b==35 and j>=2) or (b==47 and j>=8) or (b==19 and j>=10):return
    if b==58 and j not in (0,4,8):return
    if b==58 and j==8:short=False;l=5
    if b in [3,23] and 8<=j<12:return
    tracks[i].append((b*16+j,p,l,min(124,max(32,v+rng.randint(-4,4))),short))

for b,(h,_) in enumerate(theme.bars):
    r,k,t=voicing[h]
    bridge=20<=b<24
    rush=12<=b<20 or 36<=b<44
    last=b>=48
    thin=44<=b<48
    v=[102,95,101,96,109,66,95,108,113,91,105,78,111,118,116][b//4]
    v+=((b%4)-1)*3
    if b in (23,46,47):v+=18
    line=list(theme.notes(b))
    for j,p,l in line:
        who=7 if b<4 or bridge or thin else 5 if 24<=b<32 or 32<=b<36 else 0
        pitch=p
        if who==5 and p>=65:pitch-=12
        if who==0 and p<55:pitch+=12
        if who==7 and p<36:pitch+=12
        add(who,j,pitch,l,v+7,l<=2)
        if last or 12<=b<16:
            add(5,j,p-12 if p>63 else p,l,v-3,l<=2)
        if who==5 and b!=35:
            add(0,j,p+12 if p<69 else p,l,v-7,l<=2)
    if b==59:continue
    accents=([0,6,12] if b%2==0 else [0,4,10,14])
    if rush: accents=[0,3,6,10,12] if b%2==0 else [0,4,7,10,14]
    if thin: accents=[0,8] if b==44 else [0,4,8,12]
    if bridge: accents=[0] if b<22 else [0,6,12]
    if b==58:accents=[0,4,8]
    bass=r if r<40 else r-12
    for j in accents:
        add(4,j,bass,2.4,v)
        if (b<4 or last or b in (7,11,15,18,19,23,27,31,32,34,35,39,43,46,47)) and (j!=4 or last):
            add(6,j,r+12 if j in (0,12) else k+12,1.8,v-1)
        if j==0 or (b%2==1 and j>6) or last:
            add(8,j,50 if h in ('Dm','Bb','Gm') else 57,1.4,v-4)
        if (j==0 and b not in (5,6,9,13,17,20,21,22,25,26,29,37,41,45)) or (j!=0 and (b in (0,3,11,19,31,34,47,50,54,57,58) or (last and j==6))):
            add(9,j,36 if j==0 else 38,1.2,v+2)
    if bridge or thin:
        if b<22 or b==44:
            add(3,0,r+12,6,v-3,False)
            add(2,0,t+12,8,v-14,False)
            continue
        if b in (22,23,45,46,47):
            for j in range(0,16,2):
                add(3,j,r+12,1.6,v-24+j)
                add(2,j,t+12,1.6,v-28+j)
    else:
        # Alternating string desks make the sixteenth-note rush playable.
        for j in range(0,16,2):
            p=[r,r,k,r+12,r,k,r+12,k][j//2]
            if p<36:p+=12
            add(3,j,p,1.72,v+1 if j in accents else v-20)
            if b>=2:
                up=1 if (rush or last or 32<=b<35) else 0
                add(2,j+up,[t+12,k+12,r+24,k+12][j//2%4],1.4,v-16 if j%4 else v-6)
        if b>=4:
            if rush or last:
                for j in [0,3,6,8,11,14]:
                    add(1,j,[r+36,t+24,k+24][(j//3)%3],1.8,v-13)
            else:
                for j,p in [(0,t+12),(8,k+24)]:add(1,j,p,7.7,v-13,False)
    if b in (3,7,11,15,18,23,27,31,34,39,43,46,56,57):
        for j in range(12,16):add(8,j,57 if j%2 else 56,.7,v-34+(j-12)*12)
    if b in (2,3,8,9,10,11,23,30,31,32,33,34,46,47,56,57) or rush or last:
        for j in ([2,4,7,10,12,15] if b%2==0 else [4,6,9,12,13,14,15]):
            add(10,j,60 if j%2 else 61,.65,v-11 if j in [4,12] else v-36)

def events(i):
    ch=channels[i]
    log=[]
    def evt(t,kind,a,z):
        log.append((bytes([kind+ch,a,z]),t))
    evt(.03,176,11,122)
    lastkey=None
    for j,p,l,v,short in sorted(tracks[i]):
        start=offset+j*unit+rng.uniform(-.008,.008)-(.029 if short else .064)
        if i<8:
            key=(24 if i<4 else 96)+int(short)
            if key!=lastkey:
                evt(start-.032,144,key,95)
                evt(start-.019,128,key,0)
                lastkey=key
            evt(start-.012,176,1,min(124,v+4))
            if l>=5:
                for a in range(1,8):
                    evt(start+a*.1*l*unit,176,1,min(123,v+round(12*np.sin(a*.67))))
        evt(start,144,p,v)
        evt(start+unit*l*(.77 if short else .95),128,p,0)
    return sorted(log,key=lambda x:x[1])

if __name__=='__main__':
    plugin=rack.load()
    plugin.raw_state=Path(sys.argv[2]).read_bytes()
    time.sleep(3)
    midi=mido.MidiFile(type=1,ticks_per_beat=960)
    meta=midi.add_track('Narrow Gate')
    meta.append(mido.MetaMessage('set_tempo',tempo=375000))
    meta.append(mido.MetaMessage('key_signature',key='Dm'))
    for i,name in enumerate(names):
        ev=events(i)
        tr=midi.add_track(name)
        pt=0
        for raw,s in ev:
            tick=round(s*960/.375)
            tr.append(mido.Message.from_bytes(raw,time=tick-pt))
            pt=tick
        x=plugin(ev,93,rate,buffer_size=512)
        assert np.isfinite(x).all() and abs(x).max()>.0001
        sf.write(stems/f'{i:02}.wav',x.T,rate,subtype='FLOAT')
        print(name,len(tracks[i]),round(float(np.std(x)),5),flush=True)
    midi.save(root/'Performance.mid')
