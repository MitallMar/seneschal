"""Shared editable hard shell, layered sheet fracture and walking limbs."""
from motion import *
from surface import Surface, tint, rgb, blend, expo
import importlib

def palette(hexcode, seed=0, amount=.18):
    def color(p,j,i):
        drift=sin(9*p.x+6*p.y-12*p.z+seed)+.5*sin(26*p.y+9*p.x-7*p.z)+.4*cos(35*p.x-56*p.z)
        return tint(hexcode,1+amount*drift)
    return color

def shell(mesh,r):
    h=r.h
    mat=r.spec["palette"]
    def rock(c):
        return palette(mat[c])
    # Smaller underplate with the edge of the two larger dorsal slabs above it.
    width,length=r.spec["shell"]
    mesh.oval("hull","body",rock("inner"),(0,0,.444*h),(width*.91,length*.90,.248*h),32,12,p=.78)
    if r.id=="K03":
        mesh.oval("underlip","body",rock("joint"),(0,0,.587*h),(width*.975,length*.962,.165*h),33,9,p=.74,smooth=False)
    else:
        mesh.oval("underlip","body",rock("joint"),(0,0,.552*h),(width*.941,length*.913,.139*h),33,9,p=.81,smooth=False)
    for i in range(6):
        mesh.oval("sternum"+str(i),"body",rock("band"),(0,length*(.59-i*.213),h*(.21+.012*(i-2.5)**2)),
                  (width*(.36-.018*abs(i-2)),length*.148,.065*h),12,5,p=.78,smooth=False)
    if r.id=="K03":
        plates(mesh,r)
    else:
        importlib.import_module(r.id.lower()).mantle(mesh,r)
    # Mouthparts nestled in shadow. Small reflected pin light is physical geometry.
    for side,s in zip("RL",(-1,1)):
        for i in range(3):
            x=s*(.10+i*.125)*width
            mesh.oval("mouth"+side+str(i),"body",rock("band"),(x,-length*(.916-i*.022),h*(.37+.018*i)),
                      (.089*width,.123*length,.087*h),10,6,world_axes(-12,10*s,6*s),p=.8,smooth=False)
        mesh.oval("orbit"+side,"body",rock("joint"),(width*.249*s,-length*.957,.503*h),
                  (.119*width,.125*length,.092*h),16,7,p=.77,smooth=False)
        mesh.oval("eye"+side,"body","261713",(.249*width*s,-1.036*length,h*.505),
                  (.077*width,.100*length,.063*h),16,10)
        mesh.oval("iris"+side,"body","7c4219",(.257*width*s,-1.121*length,h*.508),
                  (.039*width,.023*length,.032*h),16,7)
        mesh.oval("pupil"+side,"body","22120e",(.257*width*s,-1.145*length,h*.51),
                  (.029*width,.012*length,.031*h),14,6)
        mesh.oval("spark"+side,"body","ffecc7",(.257*width*s-.013*h,-1.157*length,h*.524),
                  (.008*h,.006*h,.008*h),10,5)
        mesh.oval("brow"+side,"body",rock("claw"),(s*.243*width,-.976*length,.586*h),
                  (.17*width,.105*length,.048*h),12,5,world_axes(-7.,-9*s,-11*s),p=.63,smooth=False)
        mesh.tube("mandible"+side,"body",rock("claw"),V((.129*width*s,-.972*length,.411*h)),
                  V((.046*width*s,-1.123*length,.334*h)),[(.14,.026*h,.032*h),(.36,.033*h,.030*h),(.78,.016*h,.017*h,0,-.015*h)],8)
        for i in range(3):
            angle=.44+.34*i
            mesh.oval("back"+side+str(i),"body",rock("band"),(width*s*.8*cos(angle),length*.815*sin(angle),.43*h),
                      (.132*width,.19*length,.127*h),10,6,world_axes(0,3,-s*angle*55),p=.78,smooth=False)

def plates(mesh,r):
    width,length=r.spec["shell"]
    h=r.h
    mat=r.spec["palette"]
    # Two distinct top shells. The contact is a kinked fracture, not a second painted line.
    for side,sign in [("R",-1),("L",1)]:
        def line(y):
            return .064-.235*y+.039*sin(y*8+.27)+.011*sin(y*15)
        border=[]
        for i in range(25):
            a=pi*(i/24-.5)
            y=sin(a)
            x=expo(cos(a),.83)
            y=expo(y,.91)
            v=.028*sin(3.21*i+.3*sign)+.025*cos(1.59*i)+.013*sin(9*i)
            border.append((x*(1+v),y+.015*sin(i*1.78)*abs(y),False))
        for i in range(1,16):
            y=1.-i/8
            border.append((0.,y,True))
        if sign<0:
            border.reverse()
        rows=[]
        cx=.246*sign+line(.054)
        cy=.054
        for j,(scale,level) in enumerate([(.82,.48),(.932,.555),(.986,.603),(1.,.651),
                         (.968,.681),(.862,.768),(.681,.859),(.439,.928),(.196,.965)]):
            row=[]
            for i,(x,y,is_seam) in enumerate(border):
                relief=.010*cos(3*i+.21*j)+.007*sin(2.33*i+1.12*j)
                f=.40 if is_seam else 1.
                rough=1+relief*(1.-abs(level-.64))*.75
                py=lerp(cy,y,scale)
                inside=(.18 if is_seam else .385)
                px=line(py)+sign*(.012+inside*(1.-scale)+scale*x*rough*(1.-sign*line(py)))
                z=level+.019*x-.019*abs(y)+.015*sin(5*x+y)+relief
                if is_seam:
                    # Each side rises to a ridge at the join and the lower dark plate fills the slit.
                    z+=.185*max(0.,1-abs(y))*(1-abs(4.5*(level-.80)))
                    z=max(level-.045,z)
                if j>=5:
                    rho=sqrt(px*px+py*py)
                    z=min(.995,.99-.30*rho**1.65+.011*sin(8*px+2*py)+.012*sin(9*py-4*px)+relief*.65)
                    if sign==1:
                        z-=.028
                    if j==5 and not is_seam:
                        z=max(.693,z)
                if j in [2,3]:
                    z-=.026*max(0.,-y)
                row.append(V((width*px,length*py,h*min(.994,z))))
            rows.append(row)
        def shade(p,j,i):
            base=["joint","band","band","rock","dust","rock","rock","rock","rock","rock"][j]
            t=.76+.13*sin(p.x*12+p.y*7)+.09*cos(i*.65+.27*j)
            return tint(mat[base],t*(1 if sign<0 else .87))
        mesh.loft("plate."+side,"body",shade,(width*cx,0,h*.46),rows,(width*cx,cy*length,h*(1 if sign<0 else .94)))
    # An interior mineral layer shows through the open seam.
    mesh.oval("fault","body",palette(mat["joint"]),(.074*width,0,h*.699),
              (.245*width,.86*length,h*.217),18,10,world_axes(0,0,20),p=.93,smooth=False)

def joint(mesh,name,bone,pt,size,mat,axis=None):
    if axis is None:
        mesh.oval(name,bone,palette(mat["joint"]),pt,(size,size*.97,size),12,7,p=.88)
    else:
        d=V(axis).normalized()
        mesh.tube(name,bone,palette(mat["joint"]),pt-d*size*1.01,pt+d*size,
                  [(.1,size*.69,size*.68),(.29,size*.93,size*.92),(.42,size,size),
                   (.47,size*.96,size*.97),(.58,size*1.04,size*1.05),(.71,size*.92,size*.9),(.9,size*.65,size*.67)],
                  12,p=.86,smooth=True)

def segment(mesh,label,bone,a,b,R,mat,seed,arm=False):
    """Irregular tapered sheath, bevels and a broken edge near each joint."""
    def warp(p,i,j):
        gain=.016*sin(7.*i+seed*.5)+.011*cos(3.3*j+i*.4+seed)
        return p+(b-a)*gain
    def pigment(p,j,i):
        k=1+.088*sin(seed+i*11)+.09*cos(.81*seed+p.z*22)
        key=["joint","claw","rock","rock","rock","rock","band","joint"][j]
        if j==2 and (int(seed)+i)%4 in (0,1):
            key="dust"
        return tint(mat[key],k*(1.12 if arm else .94))
    def ring(t,w,h,dx,dy,angle):
        return t,w*R,h*R,dx*R,dy*R,angle
    mesh.tube(label,bone,pigment,a,b,[
        ring(.082,.57,.60,0,0,0),ring(.143,.84,.83,-.027,.023,0),
        ring(.189,.96,1.02,-.018,.04,.05),ring(.47,.99,1.17,.036,.10,.08),
        ring(.69,.88,1.07,.08,.096,.02),ring(.838,.82,.86,.036,.025,-.03),
        ring(.9,.64,.706,0,0,-.042)],10,up=Z,p=.78,warp=warp)

def legs(mesh,r):
    mat=r.spec["palette"]
    for ix,(key,(a,b,c,d,pole)) in enumerate(r.legs.items()):
        h=r.h
        R=h*(.109 if ix%4<3 else .101)
        u,v,w="merus."+key,"propus."+key,"tip."+key
        joint(mesh,"hip."+key,u,a,R*.89,mat)
        segment(mesh,u,u,a,b,R,mat,ix*.77)
        joint(mesh,"knee."+key,v,b,R*.85,mat,c-a)
        segment(mesh,v,v,b,c,R*.87,mat,ix*.81+4.)
        joint(mesh,"ankle."+key,w,c,R*.58,mat,d-b)
        def claw(p,j,i):
            return tint(mat[["joint","band","claw","claw","claw","band","joint"][j]],1+.19*sin(i*.88))
        # Taper to one real vertex, used as the stance anchor.
        mesh.tube(w,w,claw,c,d,[(.11,R*.55,R*.55),(.24,R*.54,R*.55,0,.23*R),
            (.42,R*.41,R*.45,0,.45*R),(.62,R*.29,R*.33,0,.40*R),
            (.83,R*.16,R*.18,0,.21*R),(.944,R*.052,R*.066,0,.082*R)],9,p=.93)

def sculpt(r):
    mesh=Surface(r.id)
    shell(mesh,r)
    legs(mesh,r)
    importlib.import_module(r.id.lower()).tools(mesh,r)
    return mesh
