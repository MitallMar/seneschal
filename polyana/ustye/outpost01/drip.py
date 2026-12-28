"""Limestone accretion: a stepped travertine fall, curtains and ceiling pendants."""
from erosion import *
def horn(k,p,h,rad,segments=8,sides=8,bend=None,concave=False,t=1):
    if bend==None:bend=[u(-.058,.058)*abs(h),u(-.047,.047)*abs(h)]
    v=[];f=[];phase=u(0,tau);phase2=u(0,tau)
    for j in range(segments+1):
        a=j/segments
        size=rad*(.021+.97*(1-a)**(.78 if concave else 1.56))*(1+.085*sin(phase2+11*a)+.035*sin(29*a+phase))
        if concave:size*=.71+.28*math.exp(-a*27)+.14*math.exp(-((a-.76)/.13)**2)
        for i in range(sides):
            ang=i*tau/sides
            r=size*(1+.13*sin(3*ang+phase+a*.9)+.052*sin(6*ang+phase2+a*.52))
            v.append((p[0]+bend[0]*a**.8+r*cos(ang),p[1]+bend[1]*a**.8+r*sin(ang),p[2]+a*h))
            if j:
                x=(j-1)*sides+i;y=(j-1)*sides+(i+1)%sides
                f.extend([(x,y,y+sides),(x,y+sides,x+sides)])
    for i in range(1,sides-1):
        f.extend([(0,i+1,i),(sides*segments,sides*segments+i,sides*segments+i+1)])
    if h<0:f=[(a,c,b) for a,b,c in f]
    add(k,v,f,t)
from flow import cascade
def mineral():
    rand.seed(669)
    layer('17 Flowstone')
    # The left tower merges with the cavern wall in three ages of deposition.
    cascade()
    for x,y,z,w,length in [(-12.68,20.3,7.77,1.94,2.46),(-11.76,18.91,5.38,1.12,1.43),(-12.42,19.07,5.57,2.17,2.15),(-13.07,16.49,2.83,1.83,1.43)]:
        for i in range(23):
            m=(i/22-.5)*w
            horn('calcite',(x+m*.78,y+.58*m,z+u(-.14,.17)),-u(.27,length),u(.062,.186),7,8,t=u(.64,.99))
    # Thin skins and broken teeth under the leaks of the interior galleries.
    for i in range(21):
        a=u(.25,pi-.13)
        p=(-3.89+1.68*cos(a),22.33,-.55+1.68*sin(a))
        horn('lime',p,-u(.16,.83),u(.043,.112),6,7,t=u(.49,.81))
    for j in range(13):
        a=u(.55,pi-.55)
        p=(1.02+2.01*cos(a),u(32.17,32.66),5.24+2.01*sin(a))
        horn('calcite',p,-u(.15,.83),u(.065,.142),7,8,t=u(.37,.75))
    # Do not place new columns on the open stair or player lanes.
    bases=Cast(exclude=('water',))
    coords=[]
    for x,y,r,h,n in [(-3.86,16.06,.38,.72,13),(-8.66,21.64,.52,1.24,14),(-6.51,23.21,.43,.59,7),
                        (3.17,27.28,.72,1.29,13),(3.72,27.78,.42,.85,7),(8.64,16.48,.5,.75,12),
                        (-10.17,26.61,1.12,2.81,21),(-11.32,28.17,1.21,4.18,22),(11.77,12.42,1.49,1.94,14),
                        (-12.76,11.31,.86,1.31,11),(-11.53,7.13,.45,.57,12),(-3.81,19.91,.56,.67,11),
                        (-5.29,23.74,.44,.49,9),(-.74,30.52,.41,.69,9),(13.32,28.87,.88,2.71,11)]:
        for j in range(n):
            phi=u(0,tau);off=u(.0,r)
            X=x+off*cos(phi);Y=y+off*sin(phi)
            scale=h*u(.26,1)*(1-.47*off/r)
            coords.append((X,Y,scale,u(.116,.26)*scale+.04))
    for i,((x,y,h,r),z) in enumerate(zip(coords,bases.height([v[:2] for v in coords]))):
        if z>8 or z<-3.3:continue
        horn('calcite',(x,y,z-.18*h),h*1.22,r,9,10,t=u(.5,.91))
    # Broken fall growing down from the projecting brow of the cavern.
    layer('18 Ceiling')
    for xl,yl,zl,width,ht in [(-11.51,12.95,15.76,6.53,3.39),(-13.31,9.25,14.74,4.11,3.73),
                (-12.3,21.7,14.92,4.96,3.05),(-10.2,33.2,13.96,9.63,3.22),
                (4.11,38.2,14.9,14.65,4.37),(12.48,30.77,13.91,6.49,2.92),
                (13.19,12.41,16.13,4.93,3.33)]:
        stone('cliff',xl,yl,zl+1.06,width*1.51,5.03,3.97,670,.23,4,8)
        for j in range(55):
            width0=u(.087,.38)
            x=xl+u(-.52,.51)*width
            y=yl+u(-1.36,1.21)
            horn(pick(['lime','stone','stone','calcite']),(x,y,zl+u(.5,1.1)),
                 -u(1.09,1.31+ht*(.67+width0))*1.07,width0,8,7,t=u(.37,.79))
