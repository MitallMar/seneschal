"""Small-scale cut marks, buried hinges and wet clefts, sized to be read from standing height."""
from erosion import *
from pilgrims import shape
def link(k,center,heading,pitch,roll,major=.108,minor=.059,r=.016,n=18,m=7):
    a=[];f=[]
    for i in range(n):
        t=tau*i/n
        q=np.array([minor*cos(t),major*sin(t),0])
        q=q/np.linalg.norm(q)
        for j in range(m):
            phi=tau*j/m
            a.append([major*cos(t)+r*cos(phi)*q[0],minor*sin(t)+r*cos(phi)*q[1],r*sin(phi)])
            p=i*m+j;b=((i+1)%n)*m+j
            c=((i+1)%n)*m+(j+1)%m;d=i*m+(j+1)%m
            f.extend([(p,b,c),(p,c,d)])
    add(k,np.array(a)@rot(roll,pitch,heading).T+center,f,u(.64,.99))
def evidence():
    rand.seed(4831)
    layer('20 Gate furniture')
    # A bronze pintle, retaining plates and one severed length of heavy chain in the silt.
    for i in range(2):
        x=[-2.64,2.64][i]
        if i:
            shape('bronze',[(x,8.35,z,r,r) for z,r in [(.69,.139),(.96,.147),(1,.17),(1.073,.164),(1.083,.112),(1.24,.104),(1.26,.084)]],19,.81)
            link('bronze',(x+.165,8.35,1.076),2,12,74,.187,.134,.023,24,8)
            for j in range(4):
                link('metal',(x+.365+.153*j,8.35+.019*j,1.01-.012*max(0,j-2)),5,3+6*j,7+74*(j%2),r=.019)
        for k in (-1,1):
            box('metal',x+k*.524,7.66,.794,.072,.16,.343,.012)
            for off in (-.11,.105):
                site.part('bronze','cyl(0.026,0.043,segs=9,z0=0) | rot(90,0,0)',(x+k*.524,7.599,.794+off))
    # A matching anchor inside the gate and a single pivot in the right watch.
    for x,y,z in [(-1.32,31.674,3.21),(3.36,31.674,4.52),(9.304,22.996,3.64)]:
        site.part('bronze','cyl(0.059,0.179,segs=12,z0=0) | rot(90,0,0)',(x,y+.065,z))
        link('bronze',(x,y-.122,z-.113),90,91,21,.14,.091,.022)
    # The upper tower was repaired once. A row of iron staples holds split blocks.
    for z in [3.91,4.66,5.08]:
        for shift in [-.12,.12]:
            box('metal',6.022,24.53+shift,z,.19,.054,.123,.012)
        box('bronze',5.942,24.53,z,.067,.335,.106,.011)
    # Parapet coping crushed into flagstones by the fall.
    for x,y,z,rz in [(-7.73,14.62,1.44,.63),(-3.58,28.96,2.095,-.42),(6.31,9.21,.56,.67),(-9.31,27.23,1.86,.19)]:
        brick('band',x,y,z,1.65,.53,.42,rz,1.72,lean=(3,-4))
        for dx in [-.117,.117]:
            X,Y=place(x,y,rz,0,dx)
            box('trim',X,Y,z+.197,1.49,.061,.092,.012,(3,-4,degrees(rz)))
def vein():
    # River bank scree; the water is never a rectangular lake on the ground.
    layer('21 Seep')
    rand.seed(368)
    for i in range(340):
        y=u(-2,17.92);sg=pick([1,-1])
        x=streamx(y)+sg*u(.71,1.56)
        w=u(.09,.73)
        shard(pick(['wet','wet','stone']),x,y,waterz(y)-w*.037,w,w*u(.73,1.33),w*u(.62,1.04),u(0,pi),u(-19,16),u(-14,17))
    for j in range(27):
        y=5.61+u(-.43,.97);x=u(2.42,5.63)
        w=u(.16,.6)
        shard('wet',x,y,scree(x,y)-.066,w,w*.72,w*.53,u(.2,2.7),19,11)
def dust():
    """Only sub-boot chips. Excluded from the exported contact model."""
    layer('22 Bed chips')
    rand.seed(4987)
    screen=Cast(exclude=('water',))
    coords=[]
    for i in range(431):
        x=u(-13.37,13.37);y=u(.33,33.47)
        if abs(x-centre(y))<1.38 and y<13.51:continue
        sigma=u(.18,.76)
        for j in range(rand.randint(7,22)):
            xx=rand.gauss(x,sigma);yy=rand.gauss(y,sigma)
            coords.append((xx,yy))
    # Special bands of tiny flakes follow the wheel edges of the buried road.
    for s in [-1,1]:
        for i in range(510):
            y=u(-.15,14.53)
            coords.append((centre(y)+s*rand.gauss(1.71,.31),y))
    for (x,y),z in zip(coords,screen.height(coords)):
        if not -3.1<z<3.39:continue
        if abs(abs(x)-2.64)<.82 and abs(y-8.35)<.76:continue
        w=u(.022,.087)
        a=np.array([[-.62,-.52,0],[.5,-.4,-.14],[.48,.61,0],[-.41,.4,-.09],[u(-.36,.32),u(-.34,.31),u(.17,.48)]])
        a[:,1]*=u(.61,1.16)
        add('grit',(a*w)@rz(u(0,pi))+[x,y,z-.029*w],[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(0,3,2),(0,2,1)],u(.39,1.26))
