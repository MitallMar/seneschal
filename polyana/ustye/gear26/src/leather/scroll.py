"""Travel blanket. The close version is one coiled strip with plump rounded selvages."""
from math import sin, cos, pi
import numpy as np
from pattern import g, clamp, lin, metric_curve
from atlas import bell, sat
from cut import trim


TAU = 2*pi
Y, Z = 98., 222.
END = -2.74


def radius(x,t):
    a = abs(x)
    step = g((a-109)/18)
    bulge = 1.8*g((a-139)/28)+2.4*g((a-79)/18)
    wrinkle = 1.61*sin(x*.047+3*t)+2.02*cos(x*.068-4*t)+1.1*cos(x*.12+6*t)
    cord = -4.15*g((a-137+13*sin(3*t+1))/7)
    r = 58+10*(x/225)**2 - 7*step + (wrinkle+cord+bulge)*(1-step)
    return r


def xy(x,t,r):
    return x,Y+cos(t)*r+1.5*sin(x*.037),Z+sin(t)*r+1.8*cos(.021*x)


def heavy(s):
    turns = 3.25
    counts = 78
    distances = lin(0,turns,counts)
    stations = [-224,-214,-181,-146,-132,-122,-109,-95,-83,-67,-38,0,39,68,84,95,109,122,135,149,181,214,224]
    top, underside, selvage = [], [], [[],[]]
    def skin(p):
        x = p.x-p.w/2
        p.tint(1-.23*bell((abs(x)-109)/20.)+.09*bell((abs(x)-139)/16.))
        p.tint(1-.43*sat((p.h-p.y-350)/90))
        r = 9*np.sin((p.h-p.y)*.038+x*.03)
        p.tint(1-.135*bell((abs(x)-141+r)/6.7)+.096*bell((abs(x)-153+r)/9.))
        p.raise_mm += .51*bell((abs(x)-153+r)/9.)
        p.thread(p.dx-7,p.y,diameter=1.09,pitch=5.)
    def lip(p):
        p.tint(.53+.49*bell(((p.x-p.w*.5)/(.28*p.w))))
        p.tint(.85+.15*sat(p.v*2))
    for k in distances:
        t = END+(k-turns)*TAU
        # A steeper ramp at the bottom of each turn makes a gently flattened coil.
        n = int(turns-k)
        f = 1 - ((turns-k)-n)
        a = clamp(f/.23)
        ramp = a*a*(3-2*a)
        factor = 1.-(n+1-ramp)*.245
        outer, inner = [], []
        for i,x in enumerate(stations):
            wave = 1.74*sin(3*t+.47*k)+.93*cos(6*t-1.11*k)+1.06*sin(2*t+1.21*k)
            undulate = wave*(abs(x)/224)**12
            r = radius(x,t)
            outer.append(xy(x+undulate,t,r*factor))
            inner.append(xy(x+undulate,t,max(1.7,r*(factor-.218))))
        top.append(outer)
        underside.append(inner)
        for i,j,sign in [(0,0,-1),(1,-1,1)]:
            p,q=outer[j],inner[j]
            row=[p]
            for h in (.18,.5,.82):
                row.append(tuple(p[m]+(q[m]-p[m])*h + (sign*5.2*sin(h*pi) if m==0 else 0) for m in range(3)))
            selvage[i].append(row+[q])
    # Separate large UV for the exposed turn. The first turns mostly face one another.
    for j,k,density in [(0,53,.34),(53,counts,1.14)]:
        length = (k-j)*13.2
        uv = [[(x+224,(n-j)*13.2) for x in stations] for n in range(j,k+1)]
        s.grid(top[j:k+1],s.chart(448,length,'linen',density,skin),uv)
    uv = [[(x+224,j*9) for x in stations] for j in range(len(top))]
    s.grid(underside,s.chart(448,counts*9,'linen',.24,lambda p:p.tint(.64)),uv)
    for ring in selvage:
        s.grid(ring,s.chart(19,counts*9,'linen',1.06,lip))
    for j in (0,-1):
        endwall = []
        for m in range(5):
            q = m/4
            row = []
            for i,(p,b) in enumerate(zip(top[j],underside[j])):
                if i==0:
                    row.append(selvage[0][j][m])
                elif i==len(stations)-1:
                    row.append(selvage[1][j][m])
                else:
                    row.append(tuple((1-q)*a+q*z for a,z in zip(p,b)))
            endwall.append(row)
        s.grid(endwall,s.chart(448,16,'linen',.45))


def light(s):
    def skin(p):
        x = p.x-p.w/2
        p.tint(1-.27*bell((abs(x)-109)/20.) +.065*bell((abs(x)-146)/21))
    def endwall(p):
        x,y = p.u-.5,p.v-.5
        t = np.arctan2(y,x)
        r = np.sqrt(x*x+y*y)
        d = np.sin(r*8*pi - t*.5 + .13*np.sin(4*t))
        p.tint(1 - .5*(d**6)-.43*bell(r/.052))
        p.raise_mm += 2.5*d*d
    xlist = [-230,-192,-128,-109,-90,0,90,109,128,192,230]
    angles = lin(0,TAU,12)
    rows = [[xy(x,t,radius(x,t)) for x in xlist] for t in angles]
    uv = [[(x+230,t*58) for x in xlist] for t in angles]
    s.grid(rows,s.chart(460,TAU*58,'linen',1,skin),uv)
    for i in [0,-1]:
        chart=s.chart(138,138,'linen',1,endwall)
        def proj(q):
            return (69+q[1]-Y,69+q[2]-Z)
        center = (xlist[i],Y,Z)
        for a,b in zip(rows,rows[1:]):
            s.face([center,a[i],b[i]],chart,[(69,69),proj(a[i]),proj(b[i])],False)


def blanket(s):
    s.start('Wool roll')
    if s.lod:
        light(s)
    else:
        heavy(s)
    for k in (-1,1):
        x = k*109
        s.start('Blanket harness '+str(k))
        steps = 12 if s.lod else 32
        ts = lin(pi,-pi,steps)[:-1]
        path=[]
        for t in ts:
            r = radius(x,t)+3.6+1.31*g(t/.25)
            _,y,z=xy(x,t,r)
            path.append((y,z))
        length = metric_curve(path)
        mark = length[steps//2]
        s.ribbon(x,path,31,4.2,'harness',1 if s.lod else 3,closed=True,
                 ink=trim(31,(mark-33,),edge=2.92,mark=mark),density=1.26)
        s.start('Roll buckle '+str(k))
        _, y, z = xy(x,0,radius(x,0)+7.2)
        s.buckle(x,y,z,42,37,5.63)
