"""Angular walking segments around protected pivots. Eight independent endpoints."""
from stone import *

def hinge(s,name,bone,pt,direction,r,short=False):
    w=unit(direction)
    # Accordion folds of the flexible cuticle, carried with the outgoing segment.
    h=r*(.91 if short else 1.03)
    s.shaft(name,bone,'hide',pt-w*h,pt+w*h,
        [(t,r*a,r*a*.99,0,0,t*.12) for t,a in
         [(.07,.55),(.19,.88),(.28,.99),(.36,.88),(.44,1.),(.52,1.04),
          (.6,.92),(.71,1.),(.8,.87),(.915,.58)]],
        n=11,p=.89,rough=.032,roll=.1,smooth=.81,weight=.82)

def legs(s):
    feet=[(710,-390),(820,-140),(800,180),(650,420)]
    for sign,side in [(-1,'R'),(1,'L')]:
        for j,(x,y) in enumerate(feet):
            k=side+str(j+1)
            thigh,shin,nail=[p+'.'+k for p in ('merus','propus','tip')]
            a,b,c=[s.head[t] for t in (thigh,shin,nail)]
            d=V(sign*x,y,0.)
            f=sign*np.array([1.,-.7,.45,-1.])[j]
            # Broken proximal plates with a slight dorsal kink.
            s.shaft('Coxa.'+k,thigh,'scute',a,b,[
                (.042,30,31),(.18,42,45,5*sign if j==0 else 0),(.28,46,51,10*f if j==0 else 3*f,2,-.12),
                (.46,47,56,1*f,6,.05),(.71,43,56,0,5,.11),
                (.813,44,51,-1*f,5,.09),(.86,40,44,0,5,.02),
                (.902,33,36,0,2,.0)],n=9,p=.63,rough=.084,roll=-.18*f,smooth=.34)
            hinge(s,'Knee.'+k,shin,b,unit(b-a)+unit(c-b),47)
            s.shaft('Tibia.'+k,shin,'stone',b,c,[
                (.1,30,31,0,2),(.155,44,42,0,3,-.08),(.221,51,50,0,4,.06),
                (.36,51,53,4*f,6,.09),(.63,44,46,2*f,9,.01),
                (.73,39,42,0,8,-.095),(.813,37,38,0,7,-.12),
                (.865,31,30,0,4,.0),(.91,24,25,0,1,.0)],
                n=9,p=.58,rough=.093,roll=.11*f,smooth=.34)
            hinge(s,'Hock.'+k,nail,c,c-b,30)
            # Curved rock picker. Its last point is the exact contact, in both poses.
            u=unit(V(d[0],d[1],0))
            bend=[23,17,17,22][j]
            v,w,_=frame(d-c,u)
            path=[]
            for t,r in [(.085,18),(.167,23),(.25,23.5),(.43,20.5),(.61,16),(.78,9.),(.907,4.4),(.966,1.9)]:
                q=c+(d-c)*t+bend*4*t*(1-t)*(1.-.68*max(0.,(t-.49)/.51))*u
                # Slightly flattened wear face and keeled back.
                row=polar(9,.83,.03+t*.32)
                path.append(q+(row[:,0,None]*v*.85+row[:,1,None]*w)*r)
            s.loft('Pick.'+k,nail,'claw',c,path,d,smooth=.59)

def arms(s):
    for sign,side in [(-1,'R'),(1,'L')]:
        upper,fore,palm=['arm.'+side,'wrist.'+side,'palm.'+side]
        a,b,c=[s.head[x] for x in (upper,fore,palm)]
        s.shaft('Humerus.'+side,upper,'stone',a,b,[
            (.09,29,34,-8*sign,0),(.19,40,47,-25*sign,0),(.31,48,59,-33*sign,1),
            (.55,57,67,-27*sign,-6,.12),(.75,61,62,-7*sign,0,.03),
            (.827,59,61,-4*sign,1,-.04),(.89,46,47,0,0,-.08),(.92,41,40)],
            n=11,p=.63,rough=.065,roll=.21*sign,smooth=.37)
        hinge(s,'Elbow.'+side,fore,b,unit(b-a)+unit(c-b),56,True)
        if side=='R' and s.hook: continue
        s.shaft('Forearm.'+side,fore,'plate',b,c,[
            (.113,34,37),(.207,56,51),(.297,68,64,3*sign,4,.04),
            (.54,73,71,6*sign,4,.06),(.677,72,65,4*sign,4,-.01),
            (.742,64,58,2*sign,4,.07),(.813,52,48),(.9,37,33)],
            n=11,p=.61,rough=.059,roll=.14*sign,smooth=.36)
        hinge(s,'Carpus.'+side,palm,c,(c-b),63,True)
