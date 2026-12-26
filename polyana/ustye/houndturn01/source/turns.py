"""Grounded microturn and spring turns. Body and goals in metres, Euler control angles in degrees."""
from anatomy import *
from clips import swung,curve
PROFILE=json.loads((Path(__file__).parent/'profile.json').read_text(encoding="utf-8-sig"))
assert FPS==PROFILE['fps']==60

def hermite(a,b,va,vb,s):
    t=clamp(s)
    return blend(a,b,smooth(t))+t*(1-t)*((1-t)*va-t*vb)

def step(i,side_sign,n):
    r=Frame();r.i=i
    a=side_sign*45.
    k=i/n
    w=sin(2*pi*k)
    load=sin(pi*k)**2
    r.yaw=a*(k-sin(2*pi*k)/tau)
    r.front=v(-.023*side_sign*w,.014*load,-.041*load-.012*w*w)
    r.hip=v(.017*side_sign*w,-.016*load,-.047*load)
    r.bank=-side_sign*5*load
    r.tilt=side_sign*3*load
    r.twist=side_sign*9*load
    r.look=side_sign*14*load
    r.aim=side_sign*22*load
    r.wag=-side_sign*18*load;r.delay=-side_sign*12*load
    r.tail=7*load;r.neck=4*load;r.ears=-7*load
    for leg in LEGS:
        lead=(leg in ('FL','HR'))==(side_sign>0)
        first=0 if lead else n//2
        pt=ball(leg)
        swung(r,leg,pt,Z(a)@pt,first,first+n//2,.086 if leg[0]=='F' else .079,14,0,a,.052*side(leg))
    return r

def jump(i,s,degrees,p):
    r=Frame();r.i=i
    a=p['load'];f=p['flight'];b=a+f;n=b+p['catch']
    amount=degrees/180.
    pre=p['turn_in'];post=p['turn_out']
    u=clamp((i-a)/f)
    # Quicker through the tucked part. Angular velocity is continuous across both contacts.
    change=degrees-pre-post
    omega=.67*change/f
    wind=3.+amount*2.
    if i<a:
        r.yaw=s*hermite(-wind,pre,0,omega*(a-4), (i-4)/(a-4)) if i>=4 else -s*wind*fade(i,0,4)
    elif i<=b:
        r.yaw=s*(pre+change*(u-.33*sin(tau*u)/tau))
    else:
        cut=b+min(7,n-b-3)
        r.yaw=s*hermite(degrees-post,degrees,omega*(cut-b),0,(i-b)/(cut-b))
    # Take the translation into flight with constant horizontal velocity. The root
    # reaches its final position before the hind feet finish settling.
    total=v(-s*p['lateral'],p['forward'],0)
    if i<a:travel=2.*clamp((i-a+4)/4)**2
    elif i<=b:travel=2.+i-a
    else:travel=f+4-2.*clamp((b+4-i)/4)**2
    r.root=total*(travel/(f+4.))
    # Ballistic midpoint of the two girdles, with a preparatory dip and soft absorption.
    speed=PROFILE['gravity']*f/(2*FPS**2)
    compression=p['compression']
    start=a-5
    bottom=b+5
    if i<=start:h=-compression*fade(i,0,start)
    elif i<a:h=hermite(-compression,0,0,5*speed,(i-start)/5)
    elif i<=b:h=speed*f*u*(1-u)
    elif i<=bottom:h=hermite(0,-compression*.87,-5*speed,0,(i-b)/5)
    else:h=-compression*.87*(1.-fade(i,bottom,n))
    # The eyes look into the turn before the trunk, then stabilise on arrival.
    def key(*pairs):return curve(i,pairs)
    lean=key((0,0),(start,.36),(a,.82),(a+.43*f,1),(b,.42),(bottom,-.22),(n,0))
    lead=key((0,0),(start,.77),(a,1),(a+.43*f,.56),(b-3,.14),(b+3,-.24),(n,0))
    back=key((0,0),(start,-.33),(a,.58),(a+.55*f,1),(b,.73),(bottom,.24),(n,0))
    pitch=key((0,0),(start,-.035),(a,.066),(a+.38*f,.024),(b,-.055),(bottom,-.016),(n,0))
    bow=sin(pi*u)**2
    twist=lead*(12+amount*3.)
    hiprot=-back*(9+2*amount)
    r.hip=v(-s*.041*back,-.042*fade(i,0,start)*fade(i,a+2,start),h-pitch*.5)
    r.front=v(-s*.052*lead,.02*lean,h+pitch*.5)
    r.twist=s*twist
    r.hip_turn=s*hiprot
    r.bank=-s*(10+3*amount)*lean
    r.tilt=s*(.6*back-lean)*11
    r.bend=.046*bow+.013*lean
    r.look=s*(24.+4*amount)*lead
    r.aim=s*(36.+6*amount)*lead
    r.neck=key((0,0),(start,-6),(a,5),(a+.47*f,-4),(b,3),(bottom,-5),(n,0))
    r.head=key((0,0),(start,3),(a,-4),(b-4,6),(b,2),(bottom,4),(n,0))
    r.roll=s*(6*lean+2*lead)
    r.open=key((0,0),(a,9),(a+.4*f,16),(b,8),(n,0))
    r.ears=key((0,0),(a,-16),(a+.44*f,-23),(b,9),(bottom,-4),(n,0))
    r.flick=3*s*lead
    r.tail=key((0,0),(start,8),(a,-9),(a+.46*f,4),(b,15),(bottom,-5),(n,0))
    r.wave=key((0,0),(a,-13),(a+.4*f,10),(b,6),(bottom,-11),(n,0))
    r.wag=s*key((0,0),(start,13),(a,-17),(a+.52*f,-41),(b,-17),(bottom,17),(n,0))
    r.delay=s*key((0,0),(a,4),(a+.53*f,-29),(b,-24),(bottom,-3),(n,0))
    for leg in LEGS:
        front=leg[0]=='F'
        outer=side(leg)==s
        # The inside forepaw leads. Stagger extension through the shoulder and hock.
        leave=a-(3 if outer else 4) if front else a-(0 if outer else 1)
        land=b+(1 if outer else 0) if front else b+(4 if outer else 3)
        home=ball(leg)
        old=home
        new=total+Z(s*degrees)@home
        if i<=leave:
            r.goals[leg]=Goal(r.local(old),Z(-r.yaw),True)
        elif i>=land:
            r.goals[leg]=Goal(r.local(new),Z(s*degrees-r.yaw),True)
        else:
            rise=fade(i,leave,a+min(f*.42,7))
            extend=fade(i,b-min(f*.43,8),land)
            fold=rise*(1-extend)
            kick=fade(i,leave,a+4)*fade(i,b-1,a+4)
            bank=side(leg)*(.024 if outer else .013)
            offset=(.168 if front else .131)*(.77+.21*amount)
            tucked=home+v(bank,(-offset if front else offset),p['fold']*(1. if front else .85))
            tuck_yaw=s*(twist if front else hiprot)
            q=Z(tuck_yaw)@X(-28 if front else -16)
            pt=Z(tuck_yaw)@tucked
            pos=pt+v(0,0,h)
            if rise<1:
                pos=r.local(old).lerp(pos,rise)
                q=Z(-r.yaw).slerp(q,rise)
            if extend>0:
                pos=pos.lerp(r.local(new),extend)
                q=q.slerp(Z(s*degrees-r.yaw),extend)
            # Unload toes then pick them up. Do not let the wrist fold into the floor.
            pos.z=max(home.z+.075*fold,pos.z)
            # Outside forelimb folds first, inside forelimb opens for landing.
            # The hind pair trails after the last pushing foot and then catches up.
            phase=1 if outer else -1
            if front:
                reach=fade(i,a+.38*f,b-2)*fade(i,land,land-5)
                pos.y+=-.052*phase*fold+(.074 if outer else .156)*reach
                pos.z+=.038*phase*fold+.012*reach
                q=q@X(-7.*phase*fold+18*reach)
            else:
                pos.y-=(.15 if outer else .077)*kick
                pos.y+=phase*.042*fold
                pos.z-=.022*phase*fold
                q=q@X(9*phase*fold)
            pos.z=max(home.z+.055*fold,pos.z)
            r.goals[leg]=Goal(pos,q,False)
    return r

def library():
    out={}
    for s,tag in [(1,'Left'),(-1,'Right')]:
        m=PROFILE['step45']
        out['step'+tag+'45']=(m,lambda i,s=s:step(i,s,m),False,[(m,'ready')])
        for angle,params in PROFILE['jumps'].items():
            a=params['load'];b=a+params['flight'];n=b+params['catch']
            events=[(a,'takeoff'),((a+b)//2,'apex'),(b,'touch'),(b+4,'planted'),(n,'ready')]
            out['leap'+tag+angle]=(n,lambda i,s=s,k=int(angle),p=params:jump(i,s,k,p),False,events)
    return out
