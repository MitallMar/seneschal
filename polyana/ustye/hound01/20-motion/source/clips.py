"""Portable motion curves, sampled at the simulation frequency.

Library clips retain Mesh2Motion timing, body motion, face and tail cues.
All attacks and changes of direction use our own choreography.
"""
from anatomy import *
samples=json.loads((DIR.parent/'donor'/'samples.json').read_text())
N=34
STRIDE=2.45

def curve(t,keys):
    """Shape-preserving cubic. Keys with repeated values force a stop."""
    if t<=keys[0][0]:return keys[0][1]
    if t>=keys[-1][0]:return keys[-1][1]
    def velocity(i):
        if i==0 or i==len(keys)-1:return 0
        a,b,c=keys[i-1:i+2]
        p=(b[1]-a[1])/(b[0]-a[0])
        q=(c[1]-b[1])/(c[0]-b[0])
        return (2*p*q)/(p+q) if p*q>0 else 0
    for i,((a,u),(b,w)) in enumerate(zip(keys,keys[1:])):
        if t<=b:
            r=(t-a)/(b-a)
            return blend(u,w,smooth(r))+(b-a)*r*(1-r)*((1-r)*velocity(i)-r*velocity(i+1))

def lines(t,*keys):
    return [curve(t,[(k[0],k[i]) for k in keys]) for i in range(1,len(keys[0]))]

def donor(variant,clip,t):
    rows=samples[variant][clip]
    data=rows[0]
    def key(row):
        def a(p,q):
            return degrees(atan2(row[q][2]-row[p][2],row[q][1]-row[p][1]))
        return [row['hips'][1],row['hips'][2],row['spine_3'][2],a('spine_3','head'),a('head','nose'),
            a('head','nose')-a('mouth','mouth_tip'),(a('tail_1','tail_4')%360)-180]
    keys=[key(row) for row in rows]
    if clip=='run':
        def foot(row,leg):return row[('front_leg_foot_' if leg[0]=='F' else 'back_leg_toe_')+leg[-1].lower()][1:3]
        keys=[(*d,*(x for leg in LEGS for x in foot(row,leg))) for d,row in zip(keys,rows)]
    seq=[(i,*d) for i,d in enumerate(keys)]
    end=len(keys)-1
    if clip=='run':
        seq.insert(0,(-1,*keys[-2]))
        seq.append((end+1,*keys[1]))
    return lines(t*end,*seq),keys

def swung(j,leg,from_world,to_world,start,end,height,flex=24,yaw0=0,yaw1=0,outside=.0):
    """Locked world-space endpoints. Leg flexion vanishes with velocity at support."""
    f=clamp((j.i-start)/(end-start))
    w=smooth(f)
    h=sin(pi*f)**1.5
    p=from_world.lerp(to_world,w)+v(outside*h*.5,0,height*h)
    ori=Z(blend(yaw0,yaw1,w)-j.yaw)@X(-flex*h*cos(pi*f))
    j.goals[leg]=Goal(j.local(p),ori,not 0<f<1)

def run(i,variant='fox'):
    t=(i%N)/N
    r=Frame()
    r.root=shift(STRIDE*i/N)
    (hy,hz,cz,neck,head,jaw,tail,*points),keys=donor(variant,'run',t)
    def mean(k):return sum(row[k] for row in keys[:-1])/(len(keys)-1)
    r.hip=v(-.016*sin(tau*t),.41*(hy-mean(0))-.044*cos(tau*t),.55*(hz-mean(1))-.053)
    r.front=v(.016*sin(tau*t+.5),-.40*(hy-mean(0))+.044*cos(tau*t),.59*(cz-mean(2))-.084)
    r.bend=.049*cos(tau*(t-.49))+.009
    r.bank=4.8*sin(tau*(t-.04))
    r.tilt=-4*sin(tau*(t+.12))
    r.twist=3.0*sin(tau*(t+.11))
    r.neck=(neck-mean(3))*.45+4
    r.head=(head-mean(4))*.43+4
    r.open=max(2,13+.51*(jaw-mean(5))+5*cos(tau*t))
    r.ears=4*cos(tau*t)
    r.aim=-r.twist*.35
    r.tail=(tail-mean(6))*.34+9
    r.wave=-8*sin(tau*t)
    r.wag=-6*sin(tau*t)
    r.delay=-7*cos(tau*t)
    r.i=i
    for n,(leg,(start,end)) in enumerate(zip(LEGS,[(4,11),(9,15),(23,28),(18,23)])):
        k=(i-start)%N
        f=leg[0]=='F'
        stance=end-start
        speed=STRIDE/N
        c=ball(leg)+shift((.087 if f else -.012)+side(leg)*(.022 if f else -.061))
        if k<=stance:
            r.goals[leg]=Goal(c+shift(speed*(stance*.5-k)),ground=True)
        else:
            u=(k-stance)/(N-stance)
            h=sin(pi*u)**1.55
            y=(stance*.5-k)*speed+STRIDE*smooth(u)
            sy,sz=points[n*2:n*2+2]
            # Blend end-effector cues only in flight. Never inherit donor sliding.
            travel=(sy-mean(7+n*2))*.64
            y=blend(y,travel,h*.38)
            z=(.276 if f else .28)*h+max(0,sz-.045)*.24*h
            path={
                'FL':[(.13,.135,.077,-29),(.34,.295,.13,-43),(.49,.434,.19,-40),
                      (.65,.855,.264,-28),(.807,1.269,.224,-14),(.861,1.208,.179,-7)],
                'FR':[(.13,.126,.074,-30),(.30,.194,.121,-38),(.53,.386,.169,-42),
                      (.65,.55,.229,-31),(.795,1.012,.230,-22),(.89,.926,.177,-10)],
                'HL':[(.19,-1.018,.231,-30),(.29,-.92,.258,-36),(.49,-.444,.21,-33),
                      (.72,-.095,.182,-17),(.84,-.032,.105,-4)],
                'HR':[(.14,-1.007,.16,-27),(.24,-.842,.267,-44),(.42,-.408,.218,-39),
                      (.62,-.116,.152,-24),(.8,-.165,.096,-11)]
            }[leg]
            support=stance*speed*.5
            fy,fz,ang=lines(u,(-.05,c.y-support+.05*speed*(N-stance),.05,0),
                            (0,c.y-support,0,0),*path,(1,c.y+support,0,0),
                            (1.05,c.y+support-.05*speed*(N-stance),.05,0))
            p=v(c.x+side(leg)*(.062 if f else .042)*h,blend(fy,c.y+y,.08*h),c.z+blend(fz,z,.125*h))
            q=X(ang)
            r.goals[leg]=Goal(p,q)
    return r

def bite(i,variant='fox'):
    r=Frame()
    t=i/50
    (hy,hz,cz,neck,head,jaw,tail),keys=donor(variant,'bite',t)
    y,z,c,n,h,j,w=keys[0]
    r.hip=v(0,(hy-y)*.57,(hz-z)*.64)
    r.front=v(0,(hy-y)*.7,(cz-c)*.78)
    r.neck=(neck-n)*.66
    r.head=(head-h)*.68
    r.open=clamp((jaw-j)*.76,0,35)
    r.tail=(tail-w)*.6*fade(i,50,37)
    r.wave=5*sin(tau*t)
    r.roll=4*sin(tau*t)
    r.ears=6*sin(tau*t)
    return r

def prepare(i):
    r=Frame()
    u=fade(i,0,30)
    r.hip=v(.028*u,-.095*u,-.154*u)
    r.front=v(-.012*u,-.067*u,-.201*u)
    r.bend=.037*u
    r.neck=-11*u
    r.head=10*u
    r.aim=1.5*u
    r.open=16*u
    r.ears=14*u
    r.wag=11*u
    r.tail=-9*u
    r.wave=-8*u
    r.tilt=6*u
    r.bank=-7*u
    r.twist=-7*u
    r.roll=-6*u
    peak=sin(pi*u)
    r.head+=5*peak
    r.hip.y-=.03*peak
    return r

def attack(i,miss):
    r=Frame()
    r.i=i
    a=1 if miss else 0
    end=74 if a else 61
    # Common launch and contact frame, then either brace or slide past the target.
    D=1.38 if a else 1.08
    if i<=17:
        y=(.78/289)*i*i
    else:
        u=clamp((i-17)/(13 if a else 7))
        y=.78+(D-.78)*(2*u-u*u)
    r.root=shift(y)
    r.hip.x=.028*fade(i,9,0)
    r.front.x=-.012*fade(i,9,0)
    r.yaw=(-21 if a else 7)*fade(i,17,37)
    # Poses use nonuniform timings so weight reaches palms before the rump.
    r.hip.y,r.hip.z,r.front.y,r.front.z,r.bend=lines(i,
        (0,-.095,-.154,-.067,-.201,.037),(5,-.05,-.13,.019,-.082,.025),
        (11,.025,-.03,.099,.063,-.017),(17,.07,.07,.144,-.028,-.022),
        (21,.085,.064,.125,-.109,-.008),(25,.082,-.011,.092,-.14-.078*a,.016),
        (33,.052,-.121,.057,-.084-.085*a,.04),(44,.012,-.072,.022,-.032-.05*a,.016),
        (end,0,0,0,0,0))
    r.neck,r.head,r.open,r.roll,r.aim=lines(i,
        (0,-11,10,16,-6,1.5),(7,6,13,31,-5,1.7),(13,6,14,39,-5,0),
        (16,-3,6,33,-4,0),(17,-6,-2,24,-4,0),
        (18,-9,-5,12,-5,0),(19,-11,-8,3,-6,0),(20,-11,-8,0,-6,0),(25,-11-14*a,-5-8*a,2,-10-5*a,-10-10*a),
        (33,5-21*a,6,8,7+8*a,16+18*a),(42,3,2,7,5,8+14*a),(end,0,0,0,0,0))
    r.tilt,r.bank,r.twist,r.wag,r.tail,r.wave,r.ears=lines(i,
        (0,6,-7,-7,11,-9,-8,14),(12,-4,-1,-1,6,17,-6,19),(17,0,0,0,0,18,0,11),
        (24,10,-10,-6,-6,-11,7,8),(32,13,-13,-6,-24-26*a,-2,-17,0),
        (45,-4,5,4,13+17*a,13,-4,-4),(end,0,0,0,0,0,0,0))
    r.aim+=r.yaw*-.4*fade(i,17,28)*fade(i,end,44)
    for leg,(lift,land,lift2,land2) in zip(LEGS,[(2,20,36,49),(4,22,44,55),(10,28,47,58),(8,26,38,51)]):
        p=ball(leg)
        # The leading paw plants furthest from the body during braking.
        fore=leg[0]=='F'
        mid=p+v((.047 if fore else .035)*side(leg),D+(.111 if fore else -.163)+side(leg)*.092,0)
        if i<=lift:
            r.goals[leg]=Goal(r.local(p),Z(-r.yaw),True)
        elif i<land:
            # Follow the advancing trunk, with extra reach near touch-down.
            peak=.215 if fore else .23
            u=(i-lift)/(land-lift)
            h=sin(pi*u)**1.4
            fac=fade(i,17,land)
            if leg=='FL':
                reach,high,ang=lines(i,(2,0,0,0),(6,.041,.104,-31),(9,.386,.216,-23),
                    (13,.788,.222,-12),(16,.593,.156,-5),(19,.304,.065,0),(20,.08,0,0))
            elif leg=='FR':
                reach,high,ang=lines(i,(4,0,0,0),(8,-.12,.15,-43),(13,-.11,.175,-38),
                    (17,.226,.183,-23),(20,.304,.104,-6),(22,.14,0,0))
            elif leg=='HL':
                reach,high,ang=lines(i,(10,-.27,0,0),(14,-.572,.201,-30),(17,-.58,.266,-42),
                    (23,-.242,.189,-20),(28,0,0,0))
            else:
                reach,high,ang=lines(i,(8,-.17,0,0),(12,-.402,.173,-23),(15,-.219,.239,-41),
                    (20,.203,.157,-13),(26,.04,0,0))
            aim=p+shift(y)+v(side(leg)*.061*h,reach,0)
            q=p.lerp(aim,fade(i,lift,lift+3)).lerp(mid,fac)+v(0,0,high)
            r.goals[leg]=Goal(r.local(q),Z(-r.yaw)@X(ang))
        else:
            if a:
                lift2+=5
                land2+=8
            final=shift(D)+Z(-21 if a else 7)@p
            swung(r,leg,mid,final,lift2,land2,.121 if fore else .109,21,0,-21 if a else 7,side(leg)*.055)
    return r

def library(full=False,controls=True):
    clips={
        'run':(N,run,True,[]),
        'bite':(50,bite,False,[(26,'jaw_open'),(39,'jaw_close')]),
        'prepare':(30,prepare,False,[(30,'hold')]),
        'strike':(61,lambda i:attack(i,False),False,[(17,'contact'),(25,'brace'),(61,'ready')]),
        'miss':(74,lambda i:attack(i,True),False,[(17,'pass'),(27,'vulnerable'),(51,'recover'),(74,'ready')])
    }
    if full:
        from transitions import extras
        clips.update(extras())
        from gaits import bridges
        clips.update(bridges())
    if controls:
        clips.update(runDog=(N,lambda i:run(i,'dog'),True,[]),biteDog=(50,lambda i:bite(i,'dog'),False,[]))
    return clips
