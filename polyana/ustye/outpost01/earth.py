"""Fallen rock, river cut, parent rock, silt. Rootcause stone bank."""
from fort import *
from faults import chisel
from scipy.spatial import ConvexHull
import fast_simplification as fs
RECS={}
def piece(i,budget):
    if (i,budget) not in RECS:
        n,p,f=next(glb(R/'Source/Strata'/f'stone{i}.glb'))
        p,f=fs.simplify(p,f.astype('i'),target_count=budget)
        p0=(p-p.min(axis=0))/np.ptp(p,axis=0)-.5
        RECS[i,budget]=chisel(p0,i),f
    return RECS[i,budget]
def stone(k,x,y,z,w,d,h,budget=210,angle=None,roll=0,pitch=0,idx=None,t=None):
    if idx==None:idx=rand.randrange(24)
    p,f=piece(idx,budget)
    if angle==None:angle=u(0,tau)
    p=(p*[w,d,h])@rot(roll,pitch,degrees(angle)).T
    add(k,p+[x,y,z],f,u(.69,1.12) if t==None else t)
def grid(k,nx,ny,pfn,omit=None,reverse=False,t=1):
    p=[pfn(i,j) for j in range(ny+1) for i in range(nx+1)]
    f=[]
    for j in range(ny):
        for i in range(nx):
            if omit and omit(i,j):continue
            a=i+(nx+1)*j;b=a+1;c=a+nx+1;d=c+1
            if (i+j)%2:f.extend([(a,b,c),(b,d,c)])
            else:f.extend([(a,b,d),(a,d,c)])
    if reverse:f=[(a,c,b) for a,b,c in f]
    add(k,p,f,t)
def scree(x,y):
    # Silt lobes have built up on the remains. Abrasion thins on the old road.
    z=surface(x,y)
    z+=.051*sin(2.42*x+1.24*y)+.027*sin(3.76*y-5.3*x)+.028*sin(2.13*y+1.7*x)
    if y<16:
        D=abs(x-centre(y))
        z+=clamp((D-.95)/1.93)*.21
        z+=.18*math.exp(-((y-10.7)**2)*.48)
        if D<2.1:z=min(z,road(y)+.019+.054*sin(x*2.7+y*.8))
    if x>7.45 and x<11.63 and 17.45<y<27.9:
        w=clamp(min(11.63-x,x-7.45)*1.12)*clamp(min(y-17.45,27.9-y)*.57)
        z=min(z,z+(1.95+.025*(y-18)-z)*w) if z>1.95 else z
    if y>28:z+=clamp((y-34)/2)*max(0,(y-33)*.41+.36*sin(x*1.12))
    # A scoured foot path emerges below the cascade on the east.
    if 8.19<x<11.62 and 17.68<y<23.7:
        w=clamp(min(x-8.19,11.62-x)*1.32)*clamp(min(y-17.68,23.7-y)*1.22)
        goal=1.573+clamp((x-8.55)/1.44)*.333+.03*sin(x*3+y*3)
        z=z*(1-w)+goal*w
    if 11.1<x<13.64 and 16.4<y<24.:
        w=clamp(min(y-16.4,24-y))*clamp((13.64-x)*1.1)
        z=z*(1-w)+min(z,1.93+(x-11.1)*1.03+max(0,y-19.5)*.51)*w
    return z
def terrain():
    layer('09 Alluvium')
    # Hole and vault cover are kept separate, preserving a free volume under the square.
    def cut(i,j):
        x=-19+.25*(i+.5);y=-5+.25*(j+.5)
        return (-6.01<x<6.01 and 14.49<y<(22.61 if x<2.1 else 26.42))
    def height(i,j):
        x=-19+i*.25;y=-5+j*.25
        dx,dy=u(-.069,.069),u(-.069,.069)
        if abs(abs(x)-6)<.01 and 14<=y<=30:dx=0
        if abs(y-14.5)<.01 or abs(y-29.5)<.01:dy=0
        zz=scree(x+dx,y+dy)+u(-.024,.024)
        if abs(x)<=6.52 and y>=22:
            start=22.5 if x<2.1 else 26.5
            w=clamp(min(6.6-abs(x),.65)*1.62)*clamp((30.5-y)/2.8)
            zz=(1-w)*zz+w*(1.359+.11*sin(x*.93+y*.53)+.14*clamp((y-start)/3.2))
            if abs(y-start)<.15:zz-=.23
        return x+dx,y+dy,zz
    grid('soil',152,194,height,cut)
    grid('stone',54,61,lambda i,j:(-6.75+i*.25,14+j*.25,-3.14+.047*sin(i*1.7+j*.57)+u(-.049,.039)))
    # Sloped failure face of the foreground lip covers the footing of the broken flagstones.
    grid('soil',48,14,lambda i,j:(-6+i*.25,14.18+j*.296+u(-.21,.21),
                                     (scree(-6+i*.25,14.2)-.08)*(1-j/14)+(-3.16+.38*sin(i*.36))*j/14+u(-.11,.14)))

    # Jagged cap of earth above the first vault.

    # Broken ground joining the west tower, and a shallow runnel under the road.
    grid('water',14,137,lambda i,j:(streamx(-4+j*.184)+.19*(i-7),-4+j*.184,waterz(-4+j*.184)+.011*sin(i+j*.4)+u(-.009,.009)-.22*max(0,abs(i-7)-4.5)))
    grid('water',62,9,lambda i,j:(-11.94+i*.45,5.88+(j-4)*.23+.14*sin(i*.35),-1.186+.0076*i+u(-.007,.007)-.19*max(0,i-33)-.13*max(0,4-i)-.12*max(0,abs(j-4)-2)))
    # Foundation under the front part of the roadway.
    for i in range(10):
        y=2+i*.87
        box('ash',centre(y),y,road(y)-.54,4.0,.91,.85,.009,(9.32,0,0),.61)
    # Furthest visible surfaces close the abyss at grazing angles.
    grid('stone',39,49,lambda i,j:(i-19,j-5,-3.78-.065*cos(i*2+j)))
def cave():
    layer('10 Host rock')
    # Folded sheets of cavern skin behind the outcrops.
    for side in (-1,1):
        def wall(i,j):
            y=i*.52-6
            z=j*.53-4.1
            x=16.48+1.11*sin(y*.27+.5)+.54*cos(1.48*y+z*.12)+.41*sin(y*.87-z*.49)+u(-.19,.19)
            return side*x,y+u(-.135,.135),z+u(-.13,.13)
        grid('cliff',99,47,wall,reverse=side>0)
    grid('cliff',70,45,lambda i,j:(-18+i*.53,39.86+.84*sin(i*.21+j*.13)+u(-.37,.37),-2+j*.59))
    for side in (-1,1):
        for i in range(19):
            y=-3+i*2.55+u(-.58,.58)
            x=side*(15.88+1.36*sin(y*.26))
            if side<0 and 15<y<26:x-=1.01
            if side==1 and 18<y<29:x+=1.38
            for j in range(2):
                h=u(8.7,15.4)
                stone('cliff',x+side*j*.95,y,2.1+j*8.15,u(3.1,5.7),u(3.8,6.42),h,810,
                      u(-.42,.27),u(-18,10),u(-12,13))
            if not ((side<0 and 10<y<24) or (side==1 and 19<y<28)):
                stone('stone',x-side*1.07,y,level(x,y)+.44,u(2.62,4.23),u(2.1,4.1),u(2.3,6.4),440,u(-.7,.7),u(-23,23),u(-19,22))
    for i in range(15):
        stone('cliff',-17+i*2.48,39.69+u(-.56,1.31),6.4,u(4.1,8.5),u(3,5.4),u(10,24),940,u(-.31,.31),u(-15,15),u(-18,18))
    layer('11 Fall')
    for i in range(135):
        y=u(8.7,30.8)
        f=clamp(1-abs(y-19.8)/10.8)
        x=u(11.6-f*(1.15 if y>17 else 3.1),15.9)
        s=u(.41,2.63)*(.65+.38*f)
        stone('stone',x,y,scree(x,y)+.054*s,1.15*s,u(.74,1.42)*s,u(.69,1.6)*s,178 if s<1.6 else 520,u(-.7,.2),u(-26,22),u(14,39))
    # A toppled shelf of rock has punched through the east flank.
    for x,y,z,d in [(12.05,18.42,5.28,3.98),(11.89,20.65,4.27,2.67),(11.41,16.9,3.96,2.81),(8.33,17.92,2.23,1.87),(13.9,21.32,6.93,4.16)]:
        stone('stone',x,y,z,d*1.17,d*1.21,d*.84,1300,-.34,21,-24)
    for i in range(55):
        x=u(-6.34,6.34);y=u(33.83,39.8)
        s=u(.36,1.85)
        stone('stone',x,y,scree(x,y)-.12,s,s*.86,s*1.2,168)
    for i in range(40):
        y=u(-1,20.6);x=streamx(y)+pick([-1,1])*u(.6,1.48)
        s=u(.38,1.64)
        stone('wet',x,y,waterz(y)+u(-.43,.04),s,s*u(.79,1.43),s*u(.39,1.2),274)
    # Load-bearing rubble ramp towards the vault and missing floor slabs.
    layer('12 Breakdown')
    for j in range(60):
        x=u(-5.84,2.96);y=u(14.86,19.24)
        z=1.5-clamp((y-14.36)/4.3)*4.65
        d=u(.43,1.87)
        stone('stone',x,y,z-.19,d,d*u(.7,1.28),d*.78,134)
    for j in range(27):
        x=pick([-1,1])*u(5.36,6.47);y=u(15,22)
        d=u(.51,1.57)
        stone('stone',x,y,u(.79,1.02),d,d*1.31,d*.84,148)
def reserves():
    layer('10 Host rock')
    for i in range(71):
        y=u(32,40);x=pick([-1,1])*u(5,15)
        s=u(1.6,4.8)
        stone('cliff',x,y,scree(x,y)-.49,s,s*u(.72,1.5),s*u(1.13,1.72),316,u(-.7,.74),u(-25,13),u(-25,24))
    for j in range(27):
        t=pick([-1,1]);y=u(-1,37);x=t*u(14.73,16.28)
        stone('cliff',x,y,u(5,8),u(.81,3.8),u(1.3,4),u(7,14),416,u(-.45,.31),u(-7,12),u(-8,7))
def geology():
    rand.seed(2567);terrain();cave();reserves()
