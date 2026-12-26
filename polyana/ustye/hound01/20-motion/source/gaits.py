"""Hand-scheduled support exchanges. Timings in frames at 60 Hz.

The path integrates a smooth speed ramp. Each support gets a single world
anchor, even where the speed changes. Blend airborne pads and body attitude
only. A boundary contact inherits the exact first/last goal from its cycle.
"""
from functools import lru_cache
from transitions import *
GAITS={
    'stand':(lambda i:Frame(),0),
    'walk':(lambda i:pace(i,False),1.02/60),
    'trot':(lambda i:pace(i,True),1.56/40),
    'run':(run,STRIDE/N)
}
# FL, FR, HL, HR. Each (touch, lift) pair is inclusive.
BRIDGES={
    'walkIn':('stand','walk',36,
        [[(0,6),(15,27)],[(0,14),(25,36)],[(0,19),(36,36)],[(0,9),(22,36)]]),
    'walkOut':('walk','stand',37,
        [[(12,37)],[(0,16),(30,37)],[(0,21),(34,37)],[(0,6),(19,37)]]),
    'trotIn':('stand','trot',31,
        [[(0,11),(31,31)],[(0,3),(13,28)],[(0,3),(13,28)],[(0,11),(31,31)]]),
    'trotOut':('trot','stand',32,
        [[(0,15),(28,32)],[(14,32)],[(14,32)],[(0,15),(28,32)]]),
    'walkTrot':('walk','trot',48,
        [[(12,28),(48,48)],[(0,15),(29,45)],[(0,16),(29,45)],[(0,4),(16,28),(48,48)]]),
    'trotWalk':('trot','walk',48,
        [[(0,16),(30,39)],[(17,31),(42,48)],[(17,32),(48,48)],[(0,16),(30,48)]]),
    'trotRun':('trot','run',38,
        [[(0,13)],[(13,21)],[(12,18),(27,32)],[(0,10),(22,27)]]),
    'runTrot':('run','trot',38,
        [[(4,13),(38,38)],[(9,16),(25,35)],[(19,35)],[(14,22),(38,38)]])
}

def bridge(index,i):
    a,b,n,bands=BRIDGES[index]
    fa,va=GAITS[a]
    fb,vb=GAITS[b]
    def y(frame):
        u=frame/n
        return va*frame+(vb-va)*n*u**3*(1-.5*u)
    def world(f,t,l,source):
        g=f(t if source else t-n).goals[l]
        return g.p+shift(y(t))
    fus=fa(i)
    fut=fb(i-n)
    w=fade(i,0,n)
    r=mix_frame(fus,fut,w)
    r.i=i
    r.root=shift(y(i))
    r.bend+=.018*sin(pi*w)
    r.open+=3*sin(pi*w)
    first,last=fa(0),fb(0)
    for l,windows in zip(LEGS,bands):
        fg=first.goals[l]
        bg=last.goals[l]
        assert fg.g==(windows[0][0]==0) and bg.g==(windows[-1][1]==n),(index,l)
        # World-space target at each physical contact.
        anchors=[]
        for start,end in windows:
            if start==0:p=fg.p
            elif end==n:p=bg.p+shift(y(n))
            elif a=='run' and l[0]=='F' and start<11:
                p=world(fa,start,l,True)
            elif b=='run' and l[0]=='H' and end>=n-11:
                p=world(fb,end,l,False)
            elif b=='trot' and l in ('FR','HL') and end==n-3:
                p=world(fb,end,l,False)
            else:
                p=ball(l)+shift(y(.5*(start+end)))
            anchors.append((start,end,p))
        for start,end,p in anchors:
            if start<=i<=end:
                r.goals[l]=Goal(r.local(p),ground=True)
                break
        else:
            before=[(end,p) for start,end,p in anchors if end<i]
            after=[(start,p) for start,end,p in anchors if start>i]
            if not before:
                # Finish the incoming swing by the authored contact.
                t,wp=after[0]
                g=fus.goals[l]
                if a=='run' and l[0]=='F':
                    r.goals[l]=g
                else:
                    f=fade(i,max(0,t*.32),t)
                    end=r.local(wp)
                    h=.115*sin(pi*f)**1.5
                    p=g.p.lerp(end,f)+v(0,0,h*.36)
                    r.goals[l]=Goal(p,g.q.slerp(Q(),f))
            elif not after:
                t,wp=before[-1]
                g=fut.goals[l]
                if b=='run' and l[0]=='H' or b=='trot' and l in ('FR','HL'):
                    r.goals[l]=g
                else:
                    f=fade(i,t,min(n,t+(n-t)*.69))
                    p=r.local(wp).lerp(g.p,f)+v(0,0,.068*sin(pi*f)**1.5)
                    r.goals[l]=Goal(p,Q().slerp(g.q,f))
            else:
                t0,p0=before[-1]
                t1,p1=after[0]
                high=clamp(.06+.093*(p1-p0).length,.073,.156)
                swung(r,l,p0,p1,t0,t1,high,high*202,outside=.061*side(l))
    return r

def bridges():
    return {key:(n,lambda i,k=key:bridge(k,i),False,[(n,'ready' if b=='stand' else b)]) for key,(a,b,n,_) in BRIDGES.items()}
