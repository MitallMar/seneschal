"""M5/01 Ringworm. Pinned tapered tail, fixed-length axial links, flexible horned head."""
from surface import *
from crab import wave,around,xf,smooth,M
from math import radians,acos,atan2
N=44
STEP=.097
R0=.796
START=radians(-142)
T=V((R0*cos(START),R0*sin(START),0))
def mat(x,y,z,c):
    return M.Translation(c)@M((x,y,z)).transposed().to_4x4()
def unit(t):return V((cos(t),sin(t),0))
def radius(u):
    return .046+.198*smooth(u/.15)+.018*smooth((u-.8)/.16)
def height(u,wide,k,head):
    return radius(u)+.00155+(.50+.063*k)*smooth((u-(.70-.26*k))/(.284+.032*k))+head*smooth((u-.64)/.36)
def path(wide,k,head):
    pts=[];angles=[];frames=[]
    a=START;R=R0
    for i in range(N+1):
        u=i/N
        z=height(u,wide,k,head)
        r=R0+(.195*wide-.303*k)*smooth((u-.045)/.24)
        if i:
            dz=z-pts[-1].z
            c=(r*r+R*R+dz*dz-STEP*STEP)/(2*r*R)
            assert abs(c)<1,(c,i)
            a-=acos(c)
        pts.append(unit(a)*r+Z*z)
        angles.append(a)
        R=r
    for i,p in enumerate(pts):
        tangent=(pts[min(N,i+1)]-pts[max(i-1,0)]).normalized()
        side=Z.cross(tangent).normalized()
        frames.append(mat(side,tangent.cross(side),tangent,p))
    return pts,angles,frames
def state(clip,t):
    if clip.endswith('Wait'):
        return 0,0,.013*sin(t*tau),.043*(1-cos(t*tau))
    # Timeline in hundredths of the loop, converted to seconds by the caller.
    span=3.2*t
    wide=wave(span,[(0,0),(.62,1),(.98,1),(1.72,0),(3.2,0)])
    k=wave(span,[(0,0),(.98,0),(1.82,1),(2.28,1),(3.17,0),(3.2,0)])
    nod=wave(span,[(0,0),(.6,.039),(1,.039),(1.73,.021),(2.04,-.015),(2.29,-.015),(3.16,0),(3.2,0)])
    gape=wave(span,[(0,0),(.55,.41),(.97,.41),(1.64,.52),(1.76,.52),(1.97,-.035),(2.25,-.035),(2.53,.32),(3.18,0),(3.2,0)])
    return wide,k,nod,gape
def headframe(p,theta,wide,k):
    forward=unit(theta-radians(55+60*k+20*wide))
    x=Z.cross(forward).normalized()
    pitch=.45+.10*wide-.485*k
    z=forward*cos(pitch)-Z*sin(pitch)
    return mat(x,z.cross(x),z,p)
class Coil:
    def __init__(self,id):
        self.id=id
        self.clips={id+'_Wait':96,id+'_Loop':192}
        self.base,self.angles,self.rest=path(0,0,0)
        self.bones={'root':(V((0,0,0)),V((0,.17,0)),None),'anchor':(T,T+Z*.09,'root')}
        for i,p in enumerate(self.base):
            parent='anchor' if i==0 else 'ring%02d'%(i-1)
            end=self.base[i+1] if i<N else p+(p-self.base[i-1])
            self.bones['ring%02d'%i]=(p,end,parent)
        self.neck=headframe(self.base[-1],self.angles[-1],0,0)
        self.bones['head']=(self.base[-1],self.neck@V((0,0,.28)),'ring44')
        for s,side in [(-1,'R'),(1,'L')]:
            self.bones['jaw.'+side]=(self.neck@V((s*.115,0,.114)),self.neck@V((s*.029,0,.764)),'head')
    def markers(self,local):
        return {'anchor':dict(local=local('anchor',T),bind_blender=list(T))}
    def translation(self,clip,t):return V((0,0,0))
    def pose(self,clip,t):
        wide,k,nod,gape=state(clip,t)
        pts,angles,frames=path(wide,k,nod)
        poses={'root':M.Identity(4),'anchor':M.Identity(4)}
        for i,p in enumerate(pts):poses['ring%02d'%i]=frames[i]@self.rest[i].inverted()
        m=headframe(pts[-1],angles[-1],wide,k)
        poses['head']=m@self.neck.inverted()
        for s,side in [(-1,'R'),(1,'L')]:
            v=V((s*.115,0,.114))
            poses['jaw.'+side]=m@around(v,Q(Y,s*gape))@self.neck.inverted()
        return poses,['anchor']


def sculpt(mesh,animal):
    oval,tube=mesh.oval,mesh.tube
    def pigment(c,amount=.17):
        def sample(p,j,i):
            s=.47*sin(49*p.x-22*p.y+103*p.z)+.68*sin(32*p.x+67*p.y-22*p.z)+.32*cos(137*p.x+218*p.y+77*p.z)
            return tint(c,1+amount*s)
        return sample
    # A single manifold tube. Cream mineral bands protrude along the flanks, away from the floor.
    n=26
    rings=[]
    weights=[]
    sections=4*N
    for j in range(sections+1):
        f=j/4;u=f/N
        i=min(N-1,int(f));k=f-i
        a,b=animal.rest[i],animal.rest[i+1]
        q=a.to_quaternion().slerp(b.to_quaternion(),k)
        center=a.translation.lerp(b.translation,k)
        w={'ring%02d'%i:1-k,'ring%02d'%(i+1):k}
        if j==0:w={'anchor':1}
        if j==sections:w={'ring44':1}
        weights.extend([w]*n)
        r=radius(u)
        row=[]
        h=j%16
        crest=(0,.004,.014,.017,.017,.014,.004,0)[h] if h<8 and j>=16 else 0
        for z in range(n):
            angle=tau*(z+.5)/n
            vertical=sin(angle);lateral=cos(angle)
            off=.003*sin(4*angle+2*j)+.003*cos(9*angle+j*.51)
            ridge=crest*min(1,r/.16)+.0035*sin(j*.91+1.5*angle)
            extra=(off+ridge)*smooth((vertical+1)/.33)
            flat=1
            row.append(center+q@V(((r+extra)*lateral,(r+extra)*vertical*flat,0)))
        rings.append(row)
    def color(p,j,i):
        h=j%16
        bottom=sin(tau*(i+1)/n)
        if bottom<-.53:base='dac4a0' if bottom>-.9 else 'a68c68'
        elif j>=16 and h in (2,3,4,5):base=['ab8051','ebcd95','d4ab70','bf9658'][h-2]
        elif j>=16 and h in (1,6):base='554530'
        elif j>=16 and h==7:base='102827'
        else:
            base=blend('132f30','275050',.60+.14*sin(j*.92)+.14*cos(i*.54+.73*j))
        return pigment(base,.29)(p,j,i)
    start=animal.rest[0]@V((0,0,-.061))
    end=animal.rest[-1]@V((0,0,.066))
    order=iter([{'anchor':1}]+weights+[{'ring44':1}])
    mesh.loft('body',lambda p:next(order),color,start,rings,end,True)
    # This point is the fixed tip of the tail, a small ventral holdfast.
    oval('holdfast','anchor',pigment('8c7049'),T+Z*.046,(.076,.071,.046),12,7,p=.77)
    def pos(x,y,z):return animal.neck@V((x,y,z))
    rotation=animal.neck.to_quaternion()
    oval('hood','head',pigment('28504b',.26),pos(0,0,.019),(.273,.23,.198),16,11,rotation,p=.84)
    for s,side in [(-1,'R'),(1,'L')]:
        pivot='jaw.'+side
        oval('socket.'+side,'head',pigment('60372e'),pos(s*.131,.002,.112),(.139,.141,.129),12,7,rotation,p=.86)
        oval('fold.'+side,pivot,pigment('784739'),pos(s*.137,0,.171),(.126,.128,.088),12,7,rotation,p=.84)
        # Each jaw is an independent hook sweeping around a large empty aperture.
        controls=[(.09,.112,0,0),(.125,.16,.09,.078),(.171,.20,.108,.096),
                  (.223,.25,.106,.093),(.282,.329,.095,.086),(.302,.411,.084,.082),
                  (.299,.496,.076,.073),(.268,.58,.066,.059),(.221,.646,.052,.048),
                  (.168,.696,.04,.035),(.105,.736,.028,.024),(.061,.756,.014,.013),(.029,.764,0,0)]
        p=[pos(s*x,0,z) for x,z,w,h in controls]
        rows=[]
        for i,(_,_,w,h) in enumerate(controls[1:-1],1):
            t=(p[i+1]-p[i-1]).normalized()
            v=animal.neck.to_3x3()@Y
            u=v.cross(t).normalized()
            row=[]
            for j in range(13):
                angle=tau*j/13
                m=1+.026*sin(3*angle+1.4*i)+.013*sin(9*angle-.4*i)
                row.append(p[i]+m*(w*expo(cos(angle),.87)*u+h*expo(sin(angle),.82)*v))
            rows.append(row)
        def horn(p,j,i):
            c='d0a063' if j<9 else 'e2c788'
            if j<2:c='886344'
            if i in (0,1,7,8):c=tint(c,.73)
            return pigment(c,.21)(p,j,i)
        mesh.loft('horn.'+side,pivot,horn,p[0],rows,p[-1],False)
