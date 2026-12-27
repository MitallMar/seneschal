"""An elbow frame rides the shoulder. The two belts never follow finger motion.
mm Z up, X anatomical left, -Y towards viewer. U along radius, V towards shield.
"""
import numpy as np
from roots import CARD, require, YUP

X,Y,Z=np.eye(3)
def unit(v):
    return v/np.linalg.norm(v)
def R(axis,degrees):
    x,y,z=unit(axis)
    s=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    a=np.deg2rad(degrees)
    return np.eye(3)+np.sin(a)*s+(1-np.cos(a))*s@s
def mat(origin,basis=np.eye(3)):
    m=np.eye(4)
    m[:3,:3]=basis
    m[:3,3]=origin
    return m
def apply(m,v):
    return v@m[:3,:3].T+m[:3,3]
def axis(a,b):
    u=unit(a)
    w=unit(np.cross(a,b))
    return np.column_stack([u,np.cross(w,u),w])
def ramp(t):
    x=np.clip(t,0.,1.)
    return float(x*x*x*(10+x*(6*x-15)))
def blend(A,B,t):
    u,_,v=np.linalg.svd((1-t)*A+t*B)
    return u@v
def gl(m):
    return np.r_[(YUP.T@m[:3,:3]@YUP).T.flatten(),YUP.T@m[:3,3]/1000].round(8).tolist()
def cues(t,c):
    phase=t/c['duration']
    power=ramp((phase-.205)/.177)-ramp((phase-.603)/.257)
    reach=ramp((phase-.18)/.19)-ramp((phase-.63)/.25)
    lift=ramp((phase-.224)/.185)-ramp((phase-.58)/.24)
    breath=np.sin(phase*2*np.pi)**2
    watch=9*power+3*breath
    return np.array([reach,power,lift,lift,power]),watch,breath

class Arm:
    def __init__(self,a,code,grip=False,card=CARD):
        self.code=code
        self.fit=card['fittings'][code]
        self.cfg=card['animation']
        self.grip=grip
        self.g=g=a.g
        self.n=g.names
        self.p=p=g.pose('Watch',[0])[0]
        self.ix={k:self.desc(k) for k in ('UpperArm.L','Forearm.L','Hand.L','UpperArm.R')}
        self.loc=lambda k:p[self.n[k],:3,3]
        self.S,self.E,self.H=[self.loc(k+'.L') for k in ('UpperArm','Forearm','Hand')]
        self.upper=np.linalg.norm(self.E-self.S)
        self.pauldron=mat(np.zeros(3),R(p[self.n['UpperArm.L'],:3,:3].T@(self.E-self.S),-68))
        self.length=np.linalg.norm(self.H-self.E)
        # Rigid cap, in the bind frame. Lift away from the jacket and tilt the lip
        # while keeping the lower skirt close to the sleeve. The cloth stays unchanged.
        shoulder=np.linalg.inv(a.ibm[self.n['UpperArm.L']])
        elbow=np.linalg.inv(a.ibm[self.n['Forearm.L']])
        pole=unit(shoulder[:3,3]-elbow[:3,3])
        radial=R(pole,68)@unit(np.cross(Y,pole))
        frame=shoulder[:3,:3].T@np.column_stack([radial,np.cross(pole,radial),pole])
        out,lift,tilt=self.fit['shell']
        self.pauldron=mat(frame@np.array([out,0,lift]),frame@R(Y,tilt)@frame.T)@self.pauldron
        self.hinge=axis(self.E-self.S,self.H-self.E)
        u=unit(self.H-self.E)
        v=unit(np.cross(self.loc('Index1.L')-self.loc('Pinky1.L'),u))
        self.start=mat(self.E,np.column_stack([u,v,np.cross(u,v)]))
        self.ref=np.linalg.inv(self.start)@p
        # Return the wrist towards neutral. Carry the grip centre and the fingers together.
        j=self.ref[self.n['Hand.L'],:3,3].copy()
        r=R(Z,self.cfg['wrist'])
        self.ref[self.ix['Hand.L']+[self.n['ShieldHook']]]=mat(j-r@j,r)@self.ref[self.ix['Hand.L']+[self.n['ShieldHook']]]
        self.custom=['UpperArm.R','MaulHook','UpperArm.L','Elbow.L','Forearm.L','Turn.L','Sleeve.L','Hand.L','ShieldHook']
        if not grip:
            for digit,f in zip(('Index','Middle','Ring','Pinky'),(1.2,1,.8,.58)):
                k=digit+'2.L'
                self.custom.append(k)
                j=self.ref[self.n[k],:3,3].copy()
                r=R(Z,f*self.cfg['unclench'])
                self.ref[self.desc(k)]=mat(j-r@j,r)@self.ref[self.desc(k)]
        self.hook=self.ref[self.n['ShieldHook']]
    def desc(self,k):
        ids=[self.n[k]]
        for i in ids:ids.extend(self.g.nodes[i].get('children',[]))
        return ids
    def new(self,p,t):
        cfg=self.cfg
        factor,watch,breath=cues(t,cfg)
        x,y,h,e,roll=np.array(self.fit.get('idle',cfg['idle']))*(1-factor)+np.array(cfg['cover'])*factor
        e+=1.2*breath
        h+=self.fit.get('guard_yaw',0)*factor[2]
        pivot=p[self.n['UpperArm.R'],:3,3].copy()
        right=R(Z,self.fit.get('right',0)*factor[0])
        ids=self.ix['UpperArm.R']+[self.n['MaulHook']]
        p[ids]=mat(pivot-right@pivot,right)@p[ids]
        s=p[self.n['UpperArm.L'],:3,3].copy()
        elbow=s+self.upper*np.array([x,-y,-np.sqrt(1-x*x-y*y)])
        b=R(Z,h)@R(Y,e)@np.diag([-1.,-1.,1.])@R(X,roll)
        arm=mat(elbow,b)
        turn=R(elbow-s,8)@axis(elbow-s,b[:,0])@self.hinge.T
        distal=b@self.start[:3,:3].T
        p[self.n['UpperArm.L']]=mat(s,turn@self.p[self.n['UpperArm.L'],:3,:3])
        p[self.n['Elbow.L']]=mat(elbow,blend(turn,distal,.50)@self.p[self.n['Elbow.L'],:3,:3])
        idx=self.ix['Forearm.L']+[self.n['ShieldHook']]
        p[idx]=arm@self.ref[idx]
        return arm
    def frames(self,times):
        ts=[cues(t,self.cfg)[1] for t in times]
        for t,f,p in zip(times,ts,self.g.pose('Watch',np.array(ts)/60)):
            arm=self.new(p,t)
            yield f,p,arm
    def export(self,board):
        times=np.arange(round(self.cfg['duration']*self.cfg['fps'])+1)/self.cfg['fps']
        moving=self.custom[:5]
        locked=self.custom[5:]
        require(moving[-1]=='Forearm.L','carrier')
        carrier=np.linalg.inv(self.ref[self.n['Forearm.L']])
        return dict(pauldron=gl(self.pauldron),bones=moving,locked=locked,
                    local=[gl(carrier@self.ref[self.n[k]]) for k in locked],
                    board=gl(carrier@board),fps=self.cfg['fps'],duration=self.cfg['duration'],
                    frames=[[float(f)]+[gl(p[self.n[k]]) for k in moving]
                            for f,p,arm in self.frames(times)])
