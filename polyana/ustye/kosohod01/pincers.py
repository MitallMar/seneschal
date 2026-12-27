"""Separate right and left pincer designs around the original palm/finger pivots."""
from limbs import *

def scoop(s,side):
    right=side=='R'
    bone='palm.'+side
    finger='finger.'+side
    c=s.head[bone]
    e=s.head[finger]
    d,f=(V(-265,-677,115),V(-277,-670,176)) if right else (V(315,-622,194),V(319,-625,231))
    u=unit((d-c)*[1,1,0])
    v=np.cross(Z,u)*(1 if right else -1)
    def loc(x,y,z):
        return c+u*x+v*y+Z*z
    # Lower working edge. Negative transverse coordinates are outside the grip.
    def blade(name,key,mat,a,profile,b,upper=False):
        section=np.array([[.0,-1.],[.57,-.88],[.94,-.46],[1.,.04],[.78,.65],[.42,.97],
                          [.025,1.],[-.50,.88],[-.925,.55],[-1.,-.12],[-.84,-.64],[-.51,-.89]])
        rng=np.random.default_rng(seed(name))
        rings=[]
        for i,(x,y,half,bottom,top) in enumerate(profile):
            t=section.copy()
            if s.relief and right:
                load=min(1.,max(0.,(x+10)/63.),max(0.,(281-x)/82.))
                if not upper:
                    y-=11.*load
                    half+=10.*load
                    t[[8,9],0]-=.036*load
                    t[[7,8],1]+=.14*load
                    if i in (5,9,12):
                        t[8,0]+=.09
                        t[8,1]-=.12
                else:
                    top+=5*load
                    half+=8*load
            if upper:t[:,1]*=-1
            q=(top+bottom)/2
            h=(top-bottom)/2
            striation=rng.uniform(-1,1,(len(t),3))*[min(4.5,half*.083),half*.057,h*.08]
            rings.append(np.array([loc(x,y+p*half,q+r*h) for p,r in t])+striation)
        s.loft(name,key,mat,a,rings,b,smooth=.4,weight=1.36 if right else 1.05)

    def teeth(key,mat,steps,upper=False):
        for j,(x,y,z,dx,dy,h,r) in enumerate(steps):
            base=loc(x,y,z)
            tip=loc(x+dx,y+dy,z+h)
            # Uneven, wedge-shaped enamel. The root disappears into the parent.
            s.shaft(('Rake.' if upper else 'Tooth.')+side+str(j),key,mat,base,tip,
                    [(.15,r,r*1.1),(.41,r*.92,r*.96),(.75,r*.46,r*.51),(.933,2.4,2.1)],
                    n=7,p=.64,up=v,rough=.084,smooth=.33,weight=1.36)
    if right:
        blade('Shovel',bone,'spade',loc(-30,0,2),[
            (-15,0,50,-52,49),(9,-5,83,-80,73),(41,-11,94,-90,72),
            (73,-16,99,-99,57),(89,-19,101,-102,30),(109,-24,96,-101,-5),
            (134,-28,96,-103,-31),(164,-32,84,-103,-39),(187,-37,85,-98,-41),
            (208,-37,81,-92,-46),(220,-28,64,-89,-48),(234,-29,67,-86,-48),
            (260,-17,53,-76,-48),(273,-11,37,-68,-45),(287,-6,19,-53,-41.8)],d)
        blade('Cutter',finger,'finger',e,[
            (54,1,31,9,65),(74,7,52,-3,79),(99,15,64,1,93),
            (125,23,68,12,95),(154,28,63,18,89),(184,28,57,20,78),
            (202,24,54,18,70),(224,20,46,16,58),(245,14,37,16,48),
            (263,7,27,15,39),(275,3,14,17,28)],f,True)
        teeth(bone,'bite',[(128,-10,-44,7,-2,32,14),(157,-10,-54,7,-1,43,15),
                           (187,-10,-57,7,-2,40,14),(216,-9,-61,5,-2,34,13),
                           (241,-10,-62,5,-1,28,10),(262,-8,-57,3,2,19,8)])
        teeth(finger,'bite2',[(144,20,33,7,0,-34,14),(174,22,33,7,-1,-30,13),
                              (204,19,31,5,0,-28,13),(231,16,26,4,0,-22,10),
                              (252,12,24,3,0,-15,7)],True)
    else:
        blade('SmallPalm',bone,'minor',loc(-21,0,3),[
            (-6,0,39,-28,31),(15,0,57,-47,48),(42,-6,59,-58,51),
            (60,-11,64,-63,41),(76,-18,59,-67,16),(91,-22,54,-69,-6),
            (115,-25,49,-69,-21),(133,-28,43,-67,-28),(162,-26,37,-60,-31),
            (191,-18,30,-51,-31),(213,-9,16,-40,-29)],d)
        blade('SmallFinger',finger,'smallHorn',e,[
            (53,1,26,8,41),(70,13,37,2,54),(95,19,39,9,57),
            (127,23,37,15,56),(155,20,31,16,46),(177,15,25,12,37),
            (198,7,17,10,26),(212,0,7,9,16)],f,True)
        teeth(bone,'smallTooth',[(101,0,-33,4,0,25,9),(129,-1,-42,7,0,28,10),(161,-5,-43,3,1,21,8)])
        teeth(finger,'smallTooth',[(113,3,20,6,0,-18,9),(144,2,22,4,0,-16,8)],True)

def hook(s):
    a,b,c=[s.head[t+'.R'] for t in ('arm','wrist','palm')]
    palm='palm.R'
    finger='finger.R'
    e=s.head[finger]
    u=unit(V(160,-150,0))
    n=V(u[1],-u[0],0)
    d=V(-450,-520,740)
    f=e+norm(d-8*Z-e)*u
    # A long ridged shank. Cut away the inside corner to make a seat for the pale finger.
    s.shaft('Reach','wrist.R','stem',b,c-33*Z-9*u,
        [(.063,32,31),(.127,52,55),(.223,58,56,-4,1,.21),
         (.367,54,49,-5,1,.24),(.48,48,52,-2,-2,.08),(.712,47,45,2,-3,-.08),
         (.865,45,43,5,-4,-.17),(.918,38,39,0,-3,-.17),(.96,26,28,0,-2,-.12)],
         n=12,up=n,p=.63,rough=.058,smooth=.32,weight=1.14)
    hinge(s,'Carpus.R',palm,c-10*u-9*Z,Z,39,True)
    def arc(name,bone,mat,rows,end):
        pts=np.array([c+u*x+Z*z for x,z,*_ in rows]+[end])
        rings=[]
        for j,(x,z,width,depth) in enumerate(rows[1:],1):
            t=unit(pts[j+1]-pts[j-1])
            transverse=np.cross(t,n)
            q=polar(13,.73,.11*math.sin(j*.6))
            rings.append(pts[j]+q[:,0,None]*depth*n+q[:,1,None]*width*transverse)
        s.loft(name,bone,mat,pts[0],rings,end,smooth=.46,weight=1.39)
    arc('Sickle',palm,'hook',[
        (3,-15,0,0),(-5,5,33,31),(-12,23,39,38),(-21,53,43,42),
        (-21,92,42,38),(-6,124,39,36),(17,147,36,35),(48,158 if s.relief else 162,32,31),
        (77,162 if s.relief else 165,25,29),(102,162 if s.relief else 165,22,26),(129,165,21,23),
        (154,157,17,20),(175,143,14,17),(193,128,11,14),
        (205,112,8,11),(214,95,4.7,7),(217,87,2.1,4)],d)
    arc('Latch',finger,'ivory',[
        (8,-2,0,0),(21,0,21,24),(40,-4,29,30),(58,0,24,29),(84,6,18,24),
        (107,10,16,23),(128,12,15,21),(149,11,13,18),(174,7,11,15),
        (194,3,8,12),(210,.9,5,9),(224,0,2.4,5)],f)
    s.oval('Knuckle',finger,'hide',e,V(21,34,21),14,9,axes=[u,-n,Z],smooth=.8,weight=1.22)
    for sign in (-1,1):
        s.oval('Pivot'+str(sign),finger,'lid',e+n*sign*26,V(16,12,16),12,7,axes=[u,-n,Z],
               p=.8,grain=.045,smooth=.7,weight=1.1)
