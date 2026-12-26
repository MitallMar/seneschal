"""Contact-preserving time remap, heavy broadside turns and braced holds."""
from math import *
from anatomy import *
import clips
from clips import swung,curve
from form import CFG

B=CFG["brace"]
FAC=CFG["factors"]
params=('hip','front','bend','twist','bank','tilt','neck','look','aim','head','roll','open','ears','flick','tail','wave','wag','delay','hip_turn','collapse')


def sample(a,b,f):
    """First interpolate the pose controls. Sample world-space paw targets before solving IK."""
    if f<1e-8:f=0.
    if f>.99999999:f=1.
    r=Frame()
    r.root=a.root.lerp(b.root,f)
    r.yaw=blend(a.yaw,b.yaw,f)
    for k in params:setattr(r,k,blend(getattr(a,k),getattr(b,k),f))
    for leg in LEGS:
        r.slide[leg]=blend(a.slide[leg],b.slide[leg],f)
        f0,f1=a.goals[leg],b.goals[leg]
        x=a.world(f0.p);y=b.world(f1.p)
        q=(Z(a.yaw)@f0.q).slerp(Z(b.yaw)@f1.q,f)
        r.goals[leg]=Goal(r.local(x.lerp(y,f)),Z(-r.yaw)@q,f0.g and f1.g)
    return r


def retime(key,old):
    n,fn,loop,events=old
    if key in CFG['stride_seconds']:
        length=round(60*CFG['stride_seconds'][key])
    elif key in ('strike','miss'):
        length=24+round((n-17)*FAC['jump'])
    else:
        group=key if key in ('start','stop','alert') else (
            'turn' if key.startswith(('left','right')) else
            'gait' if key.startswith(('walk','trot','run')) else 'default')
        length=round(n*FAC[group])
    # Preserve the frame of contact even when the subsequent recovery differs.
    def stamp(i):
        if key in ('strike','miss'):
            return round(i*24/17) if i<=17 else 24+round((length-24)*(i-17)/(n-17))
        return round(length*i/n)
    def original(i):
        if key in ('strike','miss'):
            return i*17/24 if i<=24 else 17+(i-24)*(n-17)/(length-24)
        return n*i/length
    cache={}
    def at(j):
        if j not in cache:cache[j]=fn(j)
        return cache[j]
    def pose(i):
        t=original(i)
        j=min(int(t),n-1)
        r=sample(at(j),at(j+1),t-j)
        r.i=i
        # The heavy animal settles through the forequarters as it brakes.
        if key=='stop':
            load=curve(t,[(0,0),(7,.59),(16,1.),(24,.43),(38,0)])
            r.front.z-=.043*load
            r.front.y+=.036*load
            r.hip.z+=.021*load
            r.tail-=8*load
            r.neck-=5*load
        if key=='start':
            wind=curve(t,[(0,0),(11,1.),(22,.6),(32,0.)])
            r.front.z-=.055*wind
            r.hip.y-=.034*wind
            r.neck-=5*wind
        return r
    return (length,pose,loop,[(stamp(i),name) for i,name in events])


def foot(leg,sgn):
    # Both forefeet spread. The hind pair counters the push of the near shoulder.
    s=side(leg)
    front=leg[0]=='F'
    return ball(leg)+v(s*(B["spread_front"] if front else B["spread_rear"]),
        (B["step"] if front else -.065)+sgn*s*(.049 if front else -.04),0)


def stance(r,s,k):
    r.hip+=v(-s*.041,-.086,-.113)*k
    r.front+=v(s*.072,.03,-B["drop"])*k
    r.twist-=s*17*k
    r.aim-=s*54*k
    r.look-=s*38*k
    r.neck-=6*k
    r.bank+=s*9*k
    r.tilt-=s*8*k
    r.head+=5*k
    r.open+=11*k
    r.roll+=s*6*k
    r.ears+=9*k
    r.tail-=4*k
    r.wag-=s*21*k
    r.delay-=s*9*k
    r.bend+=.027*k


def block(i,s):
    n=B["block_frames"]
    r=Frame();r.i=i
    # Three diagonal support exchanges instead of spinning around four fixed feet.
    t=i/n*3
    r.yaw=s*B["turn"]/3*(t-.055*sin(2*pi*t))
    q=fade(i,0,15)*fade(i,n,n-17)
    pulse=sin(2*pi*t)*q
    r.hip+=v(.037*s*pulse,-.018*q,-.067*q-.023*abs(pulse))
    r.front+=v(-.026*s*pulse,-.028*q,-.066*q-.013*abs(pulse))
    r.tail+=13*q
    r.wag+=s*19*pulse
    r.aim+=s*21*q
    r.look+=s*13*q
    r.bank-=s*6*q
    r.tilt+=5*pulse
    stance(r,s,fade(t,1.3,3.))
    step=min(int(t),2)
    for leg in LEGS:
        lead=(leg in ('FL','HR'))==(s>0)
        a=step*n//3+(0 if lead else n//6)
        before=s*B['turn']*step/3
        after=s*B['turn']*(step+1)/3
        x=ball(leg)
        to=foot(leg,s)
        part=(0.,.04,.38,1.)
        p=x.lerp(to,part[step]);h=x.lerp(to,part[step+1])
        swung(r,leg,Z(before)@p,Z(after)@h,a,a+n//6,.128 if leg[0]=='F' else .116,18,before,after,side(leg)*.042)
    return r


def watch(i,s):
    n=B['watch_frames'];u=2*pi*i/n
    r=Frame();r.i=i;stance(r,s,1.)
    r.front.z+=.012*(1-cos(u))
    r.hip.x+=.019*sin(u)
    r.open+=4*(1-cos(u))
    r.aim-=s*7*sin(u)
    r.ears+=6*sin(3*u)
    r.tail+=4*(1-cos(u))
    r.delay-=s*13*sin(u)
    for leg in LEGS:r.goals[leg]=Goal(foot(leg,s),ground=True)
    return r


def pin(i,s):
    r=Frame();r.i=i;stance(r,s,1.)
    # One surge, closing jaws, a sustained counter-pull and a late release.
    pressure=curve(i,[(0,0),(9,-.33),(19,.82),(25,1),(39,.68),(56,.62),(69,.66),(79,.43),(99,0)])
    grip=curve(i,[(0,0),(22,0),(32,1),(50,.88),(68,.95),(79,.63),(94,0)])
    r.front+=v(s*(.154*pressure-.074*grip),.051*pressure,-.073*pressure+.023*grip)
    r.hip+=v(-s*.038*pressure,-.041*grip,-.048*grip)
    r.bank+=s*8*pressure
    r.look-=s*15*pressure
    r.aim+=s*(-20*pressure+19*grip)
    r.twist-=s*5*pressure
    r.head+=7*pressure+4*grip
    r.roll+=s*9*grip
    r.open=curve(i,[(0,11),(9,17),(17,36),(21,30),(25,3),(57,4),(70,2),(78,22),(88,14),(99,11)])
    r.tail+=9*pressure
    r.wag+=s*11*pressure
    for leg in LEGS:r.goals[leg]=Goal(foot(leg,s),ground=True)
    return r


def release(i,s):
    n=B['release_frames']
    r=Frame();r.i=i
    fade_out=1-fade(i,0,n)
    stance(r,s,fade_out)
    r.front.x+=.03*s*sin(i*2*pi/n)
    for leg in LEGS:
        a=0 if (leg in ('FL','HR'))==(s<0) else n//2
        swung(r,leg,foot(leg,s),ball(leg),a,a+n//2,.105,16,0,0,.03*side(leg))
    return r


def all_clips(full,controls):
    out={k:retime(k,v) for k,v in clips.library(full,controls).items()}
    for label,sign in [('Left',1),('Right',-1)]:
        for name,fn,loop,events in [
            ('block',block,False,[(64,'plant'),(96,'barrier')]),
            ('watch',watch,True,[]),('pin',pin,False,[(25,'grip'),(70,'let_go')]),
            ('release',release,False,[(50,'ready')])]:
            out[name+label]=(B[name+'_frames'],lambda i,fn=fn,s=sign:fn(i,s),loop,events)
    return out
