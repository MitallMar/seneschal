"""One-shot choreography. Starting or finishing a loop happens on an exact shared pose."""
from clips import *

def mix_frame(p,q,t):
    # During swing only. Any planted pads are set explicitly in world space later.
    r=Frame()
    for key in ('hip','front','bend','twist','bank','tilt','neck','look','aim','head','roll','open','ears','flick','tail','wave','wag','delay'):
        setattr(r,key,blend(getattr(p,key),getattr(q,key),t))
    return r

def alert(i):
    r=Frame()
    u=i/108
    # Nose and chest lead, ears orient in succession, tail and pelvis follow.
    a=curve(i,[(0,0),(13,1),(32,.96),(57,.62),(69,.85),(108,0)])
    gaze=curve(i,[(0,0),(11,18),(36,17),(56,-12),(68,-11),(83,2),(108,0)])
    breath=.5-.5*cos(2*tau*u)
    r.hip=v(-.001*gaze,-.024*a,.005*breath)
    r.front=v(-.0012*gaze,.017*a,.031*a+.009*breath)
    r.neck=11*a+2.5*breath
    r.head=8*a+breath
    r.aim=gaze
    r.look=gaze*.59
    r.twist=gaze*.27
    r.roll=.3*gaze
    r.open=4*breath
    r.ears=-13*a
    r.flick=12*sin(7*tau*u)*exp(-((u-.22)/.06)**2)
    r.tail=7*a
    r.wag=11*sin(tau*u)*a
    r.delay=-7*cos(tau*u)*a
    return r

def pace(i,fast):
    r=Frame()
    n,d,hold,offsets=(40,1.56,17,[0,20,20,0]) if fast else (60,1.02,36,[15,45,0,30])
    speed=d/n
    w=tau*(i%n)/n
    phase=w-.7
    r.root=shift(speed*i)
    amplitude=.048 if fast else .026
    r.hip=v((.015 if fast else .031)*sin(phase),.009*sin(2*w+.2),amplitude*.71*cos(2*w+.18)-.014)
    r.front=v(-(.017 if fast else .031)*sin(phase+.3),.006*sin(2*w+2),amplitude*cos(2*w-.53)-.017)
    r.tilt=-4.5*sin(phase)
    r.twist=5.5*sin(phase)
    r.bank=4.4*sin(phase+.3)
    r.head=1.5+3*sin(2*w-.62)
    r.open=6+2*sin(2*w+.17)
    r.neck=2*sin(2*w)
    r.aim=-4.7*sin(phase+.2)
    r.ears=3*sin(w)
    r.tail=10+5*sin(2*w-.75)
    r.wag=12*sin(w-.4)
    r.delay=7*sin(w-1.6)
    for l,a in zip(LEGS,offsets):
        k=(i-a)%n
        center=ball(l)
        if k<=hold:
            r.goals[l]=Goal(center+shift(speed*(hold*.5-k)),ground=True)
        else:
            f=(k-hold)/(n-hold)
            h=sin(pi*f)**1.5
            high=(.153 if fast else .095)*(1.12 if l[0]=='F' else 1)
            p=center+v(side(l)*.033*h,speed*(hold*.5-k)+smooth(f)*d,h*high)
            r.goals[l]=Goal(p,X(-(32 if fast else 23)*h*cos(pi*f)))
    return r

def launch(i):
    """First stride from a stationary stance. End at exact phase zero of run."""
    v0=STRIDE/N
    seq=i-46
    fly=run(seq)
    crouch=Frame()
    a=fade(i,0,14)
    crouch.hip=v(.018*a,-.093*a,-.219*a)
    crouch.front=v(-.009*a,.026*a,-.092*a)
    crouch.bend=.025*a
    crouch.head=3*a
    crouch.neck=-4*a
    crouch.tail=18*a
    crouch.wag=-14*a
    crouch.ears=15*a
    crouch.open=7*a
    r=mix_frame(crouch,fly,fade(i,13,35))
    r.i=i
    def travel(frame):
        return v0*(max(frame-13,0)**2/34 if frame<30 else (frame-21.5))
    r.root=shift(travel(i))
    for l,lift,land in zip(LEGS,(21,25,11,15),(35,38,35,30)):
        p=ball(l)
        if i>=land:
            r.goals[l]=fly.goals[l]
        elif l[0]=='H':
            target=run(land-46).goals[l].p+shift(travel(land))
            swung(r,l,p,target,lift,land,.13,29,outside=.083*side(l))
        elif i<=lift:
            r.goals[l]=Goal(r.local(p),ground=True)
        else:
            f=fade(i,lift,land)
            g=fly.goals[l]
            r.goals[l]=Goal(r.local(p).lerp(g.p,f)+v(0,0,.049*sin(pi*f)),Q().slerp(g.q,f))
    return r

def stop(i):
    """One bracing stride, then two short recovery steps. No reset of the route."""
    v0=STRIDE/N
    D=14*v0
    fly=run(i)
    braking=Frame()
    a=curve(i,[(0,0),(13,1),(21,.88),(34,.29),(48,0)])
    braking.hip=v(-.033*a,-.11*a,-.224*a)
    braking.front=v(.006*a,-.04*a,-.083*a)
    braking.bend=.045*a
    braking.neck=13*a
    braking.head=12*a
    braking.open=15*a
    braking.tail=-16*a
    braking.wave=-6*a
    braking.wag=19*a
    braking.ears=10*a
    r=mix_frame(fly,braking,fade(i,2,13))
    r.i=i
    def travel(frame):
        return D-v0*(22-min(22,frame))**2/32 if frame>6 else frame*v0
    r.root=shift(travel(i))
    for l,land,lift,settle in zip(LEGS,(4,9,20,16),(15,26,30,22),(28,38,42,33)):
        f=l[0]=='F'
        goal=ball(l)
        if f:
            planted=run(land).goals[l].p+shift(travel(land))
        else:
            planted=goal+v(.072*side(l),D-(.08 if l=='HR' else .17),0)
        if i<=land and f:
            r.goals[l]=fly.goals[l]
        elif i<land:
            # Trailing legs fold under the hips while the front pads absorb the impulse.
            t=fade(i,1,land-2)
            g=fly.goals[l]
            lift_height=.014*sin(pi*t)
            r.goals[l]=Goal(g.p.lerp(r.local(planted),t)+v(0,0,lift_height),g.q.slerp(Q(),t))
        else:
            swung(r,l,planted,goal+shift(D),lift,settle,.104 if f else .084,19,outside=.06*side(l))
    return r

def pivot(i,sign,count):
    """Steer 30 degrees at a time using alternating diagonal support."""
    n=20*count
    r=Frame()
    r.i=i
    envelope=fade(i,0,11)*fade(i,n,n-11)
    r.yaw=sign*30*(i/20-sin(pi*i/10)*.055)
    wave=sin(pi*i/10)
    r.hip=v(.029*sign*wave,-.025*envelope,-.072*envelope-.016*abs(wave))
    r.front=v(-.019*sign*wave,-.021*envelope,-.052*envelope-.022*abs(wave))
    r.neck=2*envelope
    r.aim=sign*26*envelope
    r.look=sign*18*envelope
    r.twist=sign*9*envelope
    r.bank=-sign*6*envelope+4*wave
    r.tilt=sign*4*envelope+3*wave
    r.ears=-4*envelope
    r.open=6*envelope
    r.wag=-sign*30*envelope
    r.delay=-sign*11*envelope
    r.tail=11*envelope
    step=min(i//20,count-1)
    for l in LEGS:
        leading=(l in ('FL','HR'))==(sign>0)
        a=step*20+(0 if leading else 10)
        before=sign*30*step
        after=before+sign*30
        p=ball(l)
        swung(r,l,Z(before)@p,Z(after)@p,a,a+10,.099 if l[0]=='F' else .087,18,before,after,side(l)*.033)
    return r

def react(i,interrupt=False):
    """A hit can also replace a held wind-up. Neither variant fires the bite event."""
    a=prepare(30) if interrupt else Frame()
    r=mix_frame(a,Frame(),fade(i,0,15))
    flash=curve(i,[(0,0),(5,1),(9,.73),(18,-.21),(31,0)])
    weight=curve(i,[(0,0),(9,1),(17,.74),(31,0)])
    r.front+=v(.107*flash,-.103*flash,-.101*weight)
    r.hip+=v(.062*weight,-.054*weight,-.055*weight)
    r.twist-=13*flash
    r.neck+=9*flash
    r.look-=14*flash
    r.aim-=34*flash
    r.roll-=17*flash
    r.head+=14*flash
    r.open+=11*weight
    r.tail+=15*weight
    r.wag+=28*weight
    r.bank+=13*flash
    r.ears+=9*flash
    r.i=i
    p=ball('FL')
    swung(r,'FL',p,p,3,18,.122,26,outside=-.119)
    return r

def fall(i):
    r=Frame()
    r.i=i
    impact=curve(i,[(0,0),(6,1),(10,.92),(19,.43),(31,.22),(54,0)])
    hit=fade(i,0,10)
    fold=fade(i,4,25)
    r.hip=v(.037*hit,-.065*hit,-.162*hit-.09*fold)
    r.front=v(.071*hit,-.086*hit,-.182*hit-.089*fold)
    r.head=11*impact-4*fold
    r.neck=-9*fold
    r.aim=-19*impact-6*fold
    r.look=-8*impact
    r.open=16*impact+6*fold
    r.ears=11*hit
    r.tail=24*hit+21*fold
    r.wag=28*impact
    r.delay=12*fold
    r.collapse=curve(i,[(0,0),(7,0),(16,28),(24,68),(28,85),(33,81),(39,84),(54,84)])
    for leg in LEGS:
        p=ball(leg)
        lift=fade(i,8 if side(leg)<0 else 13,24 if side(leg)<0 else 30)
        t=(.23 if leg[0]=='F' else .14)*lift
        r.goals[leg]=Goal(p+v(-.025*side(leg)*lift,t*side(leg),(.052 if side(leg)<0 else .03)*lift),
                          X(-26*lift),i<=7)
    return r

def extras():
    clips={
        'alert':(108,alert,True,[(13,'notice')]),
        'walk':(60,lambda i:pace(i,False),True,[]),
        'trot':(40,lambda i:pace(i,True),True,[]),
        'start':(46,launch,False,[(13,'push'),(46,'run')]),
        'stop':(48,stop,False,[(4,'brace'),(22,'halt'),(48,'ready')]),
        'hit':(31,react,False,[(0,'flinch'),(31,'ready')]),
        'interrupt':(31,lambda i:react(i,True),False,[(0,'cancel'),(31,'ready')]),
        'fall':(54,fall,False,[(7,'collapse'),(28,'land'),(54,'still')])}
    for prefix,sign in [('left',1),('right',-1)]:
        for angle in [90,180]:
            steps=angle//30
            clips[prefix+str(angle)]=(20*steps,lambda i,s=sign,k=steps:pivot(i,s,k),False,[(20*steps,'ready')])
    return clips
