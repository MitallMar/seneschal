"""Keratin islands with buried edges and radial tooth combs around a real funnel."""
from shape import *

def scutes(lite=False):
    armor=Part('Horn')
    def plaque(s0,s1,theta,width,twist,rise,index,steps=15,cols=10):
        if lite:steps,cols=max(7,round(steps*.66)),max(5,round(cols*.64))
        prev=None
        for i in range(steps+1):
            t=i/steps;row=[]
            for j in range(cols+1):
                u=j/cols;a=u*2-1
                ragged=.1*sin(a*8+2*t+index)+.03*cos(22*a+t)-.25*a*a
                f=t+t**4*.25*ragged-(1-t)**3*.15*ragged
                s=s0+(s1-s0)*f
                angle=theta+twist*(t-.5)+.095*sin(4*t+index)
                angle+=width*a*(.55+.45*sin(pi*(.17+.85*t))+.09*sin(i*2.7+j*.4+index)+.03*cos(15*t))
                c=sin(t*pi)**.44*sin(u*pi)**.51
                chipped=.0025*sin(angle*34-2*s)+.0023*cos(40*s+angle*4)+.0017*sin(80*s+5*a)
                h=(rise+.003)*c-.003+.75*chipped
                h+=(.014*t**3+.0025*sin(7*t+2*u))*sin(pi*u)**.43
                if i==0 or i==steps or j==0 or j==cols:h=-.0105
                q=profile(s,angle,h)
                row.append(armor.point(q,bones(s),.88+.12*c))
            if i:armor.bridge(prev,row,'armor',prev_t,t,circular=False)
            prev=row;prev_t=t
    # Branches are asymmetric and broken up at the inside of the neck.
    plaque(.295,.68,-1.62,.20,.64,.016,2,12,6)
    plaque(.268,.48,.12,.34,.82,.017,4,10,7)
    plaque(.69,.887,-1.58,.18,-.07,.012,4,13,6)
    plaque(.31,.57,-3.04,.23,.7,.013,8,11,6)
    plaque(.47,.73,1.36,.27,-.32,.012,3,11,7)
    plaque(1.02,1.248,1.48,.53,-.37,.016,0,17,10)
    plaque(1.09,1.246,.35,.30,.11,.015,8,11,6)
    plaque(1.27,1.63,.88,.62,.56,.022,2,18,11)
    plaque(1.40,1.746,2.24,.52,.008,.013,1,16,10)
    plaque(1.15,1.366,2.86,.34,-.5,.018,6,13,7)
    plaque(1.53,1.752,-.20,.32,-.35,.012,2,11,6)
    return armor.arrays()

def combs(lite=False):
    teeth=Part('Teeth')
    gums=Part('Gums')
    w={'Valve':1.}
    def edge(d):
        return np.interp(d,[-.005,.019,.051,.091,.130,.16,.183],[.138,.133,.124,.111,.098,.078,.053])
    p,q,t=tube(TIP)
    for i in range(12):
        angle=i*2*pi/12+.063+.029*sin(i*1.53)
        prev=None
        nr=9 if lite else 17
        for j in range(nr+1):
            f=j/nr
            depth=.004+.154*f
            a=angle-.044+.14*f
            row=[]
            nc=2 if lite else 4
            for k in range(nc+1):
                x=k/nc
                h=.0115*(sin(pi*x)**.53)*(sin(pi*f)**.42)-.003
                pt=mouth(depth,edge(depth)-h,a+(x-.5)*.242)
                row.append(gums.point(pt,w,.87+.11*sin(pi*f)))
            if prev:gums.bridge(prev,row,'throat',.27+.54*(f-1/nr),.27+.54*f,circular=False)
            prev=row
        for j in range(7):
            f=j/6.
            depth=.012+.126*f+.0007*sin(j*5+i)
            a=angle-.036+.12*f
            out=cos(a)*X+sin(a)*q
            side=-sin(a)*X+cos(a)*q
            org=mouth(depth,edge(depth)+.0015,a)
            h=(.024+.004*cos(j*2.3+i))*(.92+.19*sin(f*pi))
            lo=[];hi=[]
            nt=4 if lite else 5
            for k in range(nt):
                b=2*pi*k/nt
                lo.append(teeth.point(org+.0095*cos(b)*side+.009*sin(b)*t,w,.65))
                hi.append(teeth.point(org-out*h*.56+.0075*cos(b)*side+(.0079*sin(b)-.003)*t,w,.95))
            # Tip leans toward the throat. The base penetrates the soft gum intentionally.
            t1=teeth.point(org-h*out-.010*t+.002*sin(i)*side,w,1.03)
            teeth.bridge(lo,hi,'tooth',.005,.53,True)
            teeth.end(hi,t1,'tooth',.53,.985,True)
            base=teeth.point(org+.002*out,w,.45)
            teeth.end(lo,base,'tooth',.005,.001)
    return [gums.arrays(),teeth.arrays()]

def foot_armor(body,n,lite=False):
    plates=Part('RootHorn')
    for j in range(5):
        a0=(2*pi*j-1.24)/5
        a0-=.018+.031*sin(3*a0)+.048*sin(2*a0)
        prev=None
        for i in range(11):
            v=i/10
            row=[]
            nr=6 if lite else 8
            for k in range(nr+1):
                u=k/nr;edge=(u-.5)*2
                a=a0+edge*(.204+.087*sin(pi*v)+.031*sin(v*9+j))+.088*v+.028*sin(6*v+j)
                z=3.0+v*(6.55+.65*cos(j*4))+.45*sin(5*edge+j)*v**3-.28*cos(9*u)*v**4
                s0=int(z);s1=s0+1
                loc=n*a/(2*pi);b=int(np.floor(loc))
                def point_at(layer):
                    start=1+n*layer
                    return interp(body.v[start+b%n],body.v[start+(b+1)%n],loc-b)
                p=interp(point_at(s0),point_at(s1),z-s0)
                c=(sin(pi*v)*sin(pi*u))**.35
                h=.030*c-.003+.002*sin(6*k-i+j)+.002*cos(7*u+v*5)
                if i in (0,10) or k in (0,nr):h=-.006
                normal=unit(np.array([(1-v)*cos(a)*.75,(1-v)*sin(a)*.75,.15+sin(pi*v*.82)]))
                row.append(plates.point(p+h*normal,bones(p[2]),.70+.30*c))
            if prev:plates.bridge(prev,row,'armor',v-.10,v,circular=False)
            prev=row
    return plates.arrays()
