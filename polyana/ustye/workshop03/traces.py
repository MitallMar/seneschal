"""Convert actual Godot transforms and skin bindings to the author's Z-up millimetres."""
import numpy as np
from roots import *
from carry import Arm,apply

def native(d):
    q=np.array(d,dtype=float).reshape(-1,4,3)
    m=np.tile(np.eye(4),(len(q),1,1))
    m[:,:3,3]=q[:,3]@YUP.T*1000
    m[:,:3,:3]=YUP@q[:,:3,:].transpose(0,2,1)@YUP.T
    return m

class Motion:
    def __init__(self,src,trace,c,mount,tag):
        key='_'.join((c,mount,tag))
        a=self.a=Actor(src/'actor.glb')
        g=a.g
        self.arm=arm=Arm(a,c,mount=='grip')
        meta=read(trace/'motion.json')[key]
        names=meta['bones']
        ids=[g.names[n] for n in names]
        poses=native(np.fromfile(trace/(key+'.f32'),'<f4')).reshape(meta['count'],-1,4,4)
        require(len(poses)==577 and meta['hz']==120 and poses.shape[1]==len(ids)+1,'sample count')
        require(np.isfinite(poses).all() and np.abs(poses[0]-poses[-1]).max()<.003,'loop drift')
        self.p=p=np.tile(np.eye(4),(len(poses),len(g.nodes),1,1))
        p[:,ids]=poses[:,1:]
        self.board=poses[:,0]
        self.local=local=np.linalg.inv(self.board)[:,None]@p
        self.layers=meta['layers']
        expected={k for k in a.items if not k.startswith('EQ18') and k!='E11'}
        require(set(self.layers)==expected and 'E21' in expected and 'E31' in expected,'outfit mismatch')
        first=next(arm.frames([0]))[1]
        require(np.abs(p[0,ids]-first[ids]).max()<.01,'first pose mismatch')
        self.skin=local@a.ibm
        self.bindings={}
        for role,part in [('glove','EQ13.L'),('shell','E39.L')]:
            joints={}
            for original,(bone,t) in meta[role].items():
                i=g.names[original];j=g.names[bone]
                m=native(t)[0]
                should=(arm.pauldron if role=='shell' else np.linalg.inv(first[arm.n['Forearm.L']])@first[i])@a.ibm[i]
                require(bone==('UpperArm.L' if role=='shell' else 'Forearm.L') and np.max(np.abs(m-should))<.01,'skin swap')
                joints[i]=local[:,j]@m
            self.bindings[part]=joints
        self.diff={}
        for key in ['EQ13.L','E18.L']:
            # Frobenius bound per influence holds for convex combinations, including the cuff.
            error=0.
            for i,ix,w in a.items[key].groups:
                transforms=self.bindings[key].get(i,self.skin[:,i]) if key in self.bindings else self.skin[:,i]
                delta=transforms-transforms[0]
                radius=np.linalg.norm(a.items[key].v[ix],axis=1).max()
                bound=np.linalg.norm(delta[:,:3,:3],axis=(1,2))*radius+np.linalg.norm(delta[:,:3,3],axis=1)
                error=max(error,float(bound.max()))
            self.diff[key]=round(error,6)
            require(error<.05,'piece moves within the carrier '+key+' '+str(error))
    def skin_for(self,k,f):
        if k not in self.bindings:return self.skin[f]
        skin=self.skin[f].copy()
        for i,v in self.bindings[k].items():skin[i]=v[f]
        return skin
    def xyz(self,k,f):
        return self.a.items[k].pose(self.skin_for(k,f))
    def direction(self,j):
        n=self.arm.n
        mat=self.p[j]
        loc=lambda k:mat[n[k],:3,3]
        u=loc('Hand.L')-loc('Forearm.L')
        v=loc('UpperArm.L')-loc('Forearm.L')
        angle=np.rad2deg(np.arccos(np.clip(u@v/(np.linalg.norm(u)*np.linalg.norm(v)),-1.,1.)))
        tilt=np.rad2deg(np.arcsin(abs(self.board[j,:3,1]@u)/np.linalg.norm(u)))
        return dict(elbow=round(float(angle),2),tilt=round(float(tilt),2))
    def landmarks(self,j):
        p=self.p[j];n=self.arm.n
        return [p[n['Neck'],:3,3],(p[n['Shin.L'],:3,3]+p[n['Thigh.L'],:3,3])*.5]
