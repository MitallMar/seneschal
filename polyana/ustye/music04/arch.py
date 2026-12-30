"""At Salt Arch. 32 bars, concert pitch. Run with an output directory."""
from pathlib import Path
import random
import sys
import mido

parts = ['Violin I', 'Violin II', 'Violas', 'Celli', 'Basses', 'Horns',
         'Trombones', 'Bassoon', 'Timpani', 'Bass drum']
programs = [48, 48, 48, 48, 48, 60, 57, 70, 47, 0]
ticks = 960
bars = 32
events = [[] for _ in parts]
rng = random.Random(3262)


def emit(i, beat, note, length, velocity):
    start = max(0, round(ticks * beat) + rng.randint(-16, 16))
    end = min(start + int(length * ticks), int((beat + length + .01) * ticks), bars*4*ticks-1)
    vel = min(124, max(1, velocity+rng.randint(-4, 4)))
    events[i].extend([(start, note, vel), (end, note, 0)])


# Each bass supports its own voicing. E natural and B natural colour the G chord.
chords = dict(d=(38,45,53,62), b=(34,41,50,62), c=(36,43,52,60),
              a=(33,40,49,61), g=(31,38,47,59), f=(29,36,45,57),
              e=(40,47,55,64), m=(31,38,46,58))
changes = 'ddba'+'ddcbgfca'+'mbca'+'ddcbgfca'+'dbgc'+'bmda'
assert len(changes)==bars
# The short pickup and falling minor third come back under the horns.
theme = [
 [(74,1.5),(69,.5),(74,.5),(77,.5),(76,1)],
 [(74,.75),(72,.25),(69,1.5),(65,.5),(69,1)],
 [(67,.5),(72,.5),(76,1),(79,1.5),(76,.5)],
 [(77,2),(74,.75),(72,.25),(70,1)],
 [(71,.5),(74,.5),(79,1.5),(81,.5),(79,1)],
 [(77,1.5),(76,.5),(72,1),(69,1)],
 [(67,.5),(72,.5),(76,.5),(79,.5),(84,1),(79,1)],
 [(81,1),(76,.5),(73,.5),(69,1),(73,1)]]


def phrase(i, start, notes, shift, v):
    pos = start
    for pitch, beats in notes:
        emit(i,pos,pitch+shift,beats*.92-.024,v+(5 if pos%2==0 else -3))
        pos += beats
    assert pos == start+4


for b,h in enumerate(changes):
    t = b*4
    root,fifth,third,top = chords[h]
    bridge = 12<=b<16
    v = [76,87,83,91,99,81,106,98][b//4] + (b%4)*3
    # Accents move across the bar in groups of 3+3+2.
    for j in ([0,3,6] if bridge else [0,2,3,5,6] if b%4==3 else range(8)):
        if b==31 and j>3: continue
        note = [root,fifth,root,root+12,fifth,root,third, fifth][j]
        if note < 36: note += 12
        emit(3,t+j*.5,note,.32 if j in (0,3,6) else .19,v if j in (0,3,6) else v-23)
    for j in ([0] if bridge or b==31 else [0,1.5,3]):
        emit(4,t+j,root,.8 if j==0 else .44,v-5)
    if b>=2 and not bridge:
        for j in ([.5,1.5,2.5] if b%2==0 else [0,1,1.5,3]):
            emit(2,t+j,third+12,.29,v-15)
    if 4<=b<12 or 16<=b<24:
        phrase(0 if b<12 else 5,t,theme[(b-4)%12],0 if b<12 else -12,v)
        emit(1,t,top,1.85,v-24)
        emit(1,t+2,fifth+24,1.72,v-20)
        if b>=16:
            for j,n in enumerate([top+12,third+24,fifth+24,top+12]):
                emit(0,t+.5+j,n,.41,v-23)
        elif b%4 in (1,3):
            emit(5,t+2,top,1.8,v-10)
    if b<4 or bridge or b>=28:
        phrase(7,t,[(root+12,1.5),(fifth+12,.5),(third+12,1),(fifth+12,1)],0,v-6)
    if bridge:
        emit(2,t,top,3.8,v-20)
        emit(0,t+2,third+24,1.72,v-23)
    if 24<=b<30:
        phrase(0,t,[(top+12,1.5),(fifth+24,.5),(third+24,1),(top+12,1)],0,v)
        emit(1,t,fifth+24,3.7,v-15)
        emit(5,t,top,2.7,v)
    if b in (0,2,3,7,11,15,16,19,23,24,25,26,27,28,29,30,31):
        emit(6,t,root+12,1.13 if b%2==0 else .52,v-3)
        if b%2: emit(6,t+1.5,fifth+12,.37,v-9)
    if b%2==0 or b in (3,15,23,27,31):
        emit(8,t,50 if h in 'dbm' else 57,.4,v)
    if b in (0,4,10,16,22,24,26,28,30): emit(9,t,36,.5,v+6)
    if b in (3,11,15,23,27,31):
        for j in range(4 if b!=31 else 6):
            emit(8,t+2+j*.25,57,.18,60+j*10)


def write(dest):
    mf=mido.MidiFile(type=1,ticks_per_beat=ticks)
    tempo=mf.add_track('Salt Arch')
    tempo.append(mido.MetaMessage('set_tempo',tempo=500000))
    tempo.append(mido.MetaMessage('time_signature',numerator=4,denominator=4))
    tempo.append(mido.MetaMessage('key_signature',key='Dm'))
    for i,name in enumerate(parts):
        tr=mf.add_track(name)
        tr.append(mido.Message('program_change',channel=i,program=programs[i]))
        prev=0
        active=set()
        for tick,n,v in sorted(events[i]):
            if v:
                assert n not in active
                active.add(n)
            else: active.remove(n)
            tr.append(mido.Message('note_on' if v else 'note_off',channel=i,note=n,velocity=v,time=tick-prev))
            prev=tick
        assert not active
        tr.append(mido.MetaMessage('end_of_track',time=bars*4*ticks-prev))
    mf.save(dest)
    print(mido.MidiFile(dest).length, [len(e)//2 for e in events])


if __name__=='__main__':
    write(Path(sys.argv[1])/'SaltArch.mid')
