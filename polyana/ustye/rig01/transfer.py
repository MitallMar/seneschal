"""Mesh2Motion T-pose to P2 A-poses. Map anatomical directions rather than copying local axes."""
import json,math
from pathlib import Path
import numpy as np
from mathutils import Vector as V, Quaternion as Q,Matrix as M
from anatomy import SIDES,DIGITS
from motion import X,Y,Z,I,q,FPS
SOURCES={'Block':'sword-block','Climb':'climbup-1m-rm','Walk':'walk-relaxed'}
TRUNK=dict(Root='root',Pelvis='pelvis',Spine='spine_01',Ribs='spine_02',Chest='spine_03',Neck='neck_01',Head='head')
LIMB=dict(Thigh='thigh',Shin='calf',Foot='foot',Toe='ball',Clavicle='clavicle',UpperArm='upperarm',Forearm='lowerarm',Hand='hand')
def map_bones():
    result=TRUNK.copy()
    for s,t in SIDES.items():
        side='_'+t[-1].lower()
        result.update({k+t:v+side for k,v in LIMB.items()})
        for d in DIGITS:
            for j in (1,2,3):result[d+str(j)+t]=d.lower()+'_0'+str(j)+side
    assert len(set(result.values()))==53
    return result
def ramp(x,a,b):
    v=max(0,min(1,(x-a)/(b-a)))
    return v*v*(3-2*v)
def basis(u,v):
    y=u.normalized()
    z=y.cross(v).normalized()
    x=y.cross(z).normalized()
    return M((x,y,z)).transposed().to_quaternion()
def palm(A,t):
    return basis(A.bones['Hand'+t][1]-A.bones['Hand'+t][0],
        A.bones['Pinky1'+t][0]-A.bones['Index1'+t][0])
def delta(q):
    r=q.normalized()
    if r.w<0:r.negate()
    return r
def limited(u,maximal):
    u=delta(u)
    return I.slerp(u,min(1,math.radians(maximal)/max(u.angle,1e-5)))
class Retarget:
    def __init__(self,A,directory):
        self.A=A;self.dir=directory
        self.map=map_bones()
        ref=np.load(directory/'skeleton.npz')
        self.names=names=ref['names'].tolist()
        bind=ref['bind']
        self.bind=bind
        pos={k:V(bind[i,:3,3])*1000 for i,k in enumerate(names)}
        self.scale=A.joints['hips'].z/pos['pelvis'].z
        self.align=align={}
        self.extras=set(names)-set(self.map.values())
        assert len(self.extras)==13 and all('leaf' in k for k in self.extras)
        for t in SIDES.values():
            for kind,other in [('Thigh','Shin'),('Shin','Foot'),('UpperArm','Forearm'),('Forearm','Hand')]:
                a,b,_=A.bones[kind+t]
                direct=pos[self.map[other+t]]-pos[self.map[kind+t]]
                align[kind+t]=(b-a).rotation_difference(direct)
            dp=lambda k:pos[self.map[k+t]]
            align['Hand'+t]=basis(dp('Middle1')-dp('Hand'),dp('Pinky1')-dp('Index1'))@palm(A,t).inverted()
    def clip(self,key):
        A=self.A
        d=np.load(self.dir/(SOURCES[key]+'.npz'))
        assert self.names==d['names'].tolist() and np.max(np.abs(d['bind']-self.bind))<1e-5
        W=d['world']
        rot=W[:,:,:3,:3]@np.linalg.inv(self.bind[:,:3,:3])
        frames=[]
        for i in range(len(W)):
            raw={k:M(rot[i,self.names.index(d)]).to_quaternion() for k,d in self.map.items()}
            goal={k:v@self.align.get(k,I) for k,v in raw.items()}
            src={k:V(W[i,self.names.index(d),:3,3])*1000 for k,d in self.map.items()}
            hips=src['Pelvis']*self.scale
            root=src['Root']*self.scale
            # Keep source proportions in world positions only for the path.
            if key=='Climb':
                u=i/(len(W)-1)
                root=src['Root'].copy()
                hips=root+(src['Pelvis']-src['Root'])*self.scale
                extra=(1000-937)*ramp(u,.08,.38)
                root.z+=extra;hips.z+=extra
            for s,t in SIDES.items():
                sh,e,w=A.arm(s)
                upper=goal['UpperArm'+t];fore=goal['Forearm'+t]
                axis=(w-e).normalized()
                swing=(upper@axis).rotation_difference(fore@axis)
                plain=swing@upper
                roll=limited(fore@plain.inverted(),55)
                goal['Forearm'+t]=plain
                goal['Elbow'+t]=I.slerp(swing,.5)@upper
                goal['Turn'+t]=roll@plain
                goal['Sleeve'+t]=I.slerp(roll,.61)@plain
                palmrot=goal['Hand'+t]
                # Finger chains keep their bind offsets. Convert donor curls
                # via the palm basis; leaf markers do not deform our mesh.
                for digit in DIGITS:
                    for m in '123':
                        k=digit+m+t
                        goal[k]=raw[k]@self.align['Hand'+t]
                goal['Grip'+t]=palmrot
            frames.append((goal,root,hips))
        return frames
def bind_local(A,rig,pose):
    G,root,hips=pose
    q={}
    for k,(a,b,parent) in A.bones.items():
        r=rig.data.bones[k].matrix_local.to_quaternion()
        u=G[parent] if parent else I
        q[k]=delta(r.inverted()@u.inverted()@G[k]@r)
    pl=G['Root'].inverted()@(hips-root)-A.joints['hips']
    loc={k:rig.data.bones[k].matrix_local.to_quaternion().inverted()@v*.001 for k,v in [('Root',root),('Pelvis',pl)]}
    return q,loc
def write_track(bag,path,values,rot):
    data=np.array([list(r) for r in values],dtype='f')
    if rot:
        for i in range(1,len(data)):
            if data[i-1]@data[i]<0:data[i]*=-1
    for j in range(data.shape[1]):
        fc=bag.fcurves.new(data_path=path,index=j)
        fc.keyframe_points.add(len(data))
        fc.keyframe_points.foreach_set('co',np.stack([np.arange(len(data),dtype='f'),data[:,j]],axis=1).ravel())
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
        fc.update()
def transfer(A,rig,directory,mesh):
    import bpy
    retarget=Retarget(A,directory)
    result={'map':retarget.map,'skip':sorted(retarget.extras),'clips':{}}
    for key,source in SOURCES.items():
        frames=retarget.clip(key)
        if A.edition>=5:
            from contact import fit
            frames=fit(A,mesh,frames,key)
        result['clips'][key]=dict(donor=source,last=len(frames)-1)
        keys=[bind_local(A,rig,x) for x in frames]
        action=bpy.data.actions.new(key);action.use_fake_user=True
        slot=action.slots.new('OBJECT',rig.name)
        strip=action.layers.new('Motion').strips.new(type='KEYFRAME')
        bag=strip.channelbag(slot,ensure=True)
        for j,property_name in enumerate(('rotation_quaternion','location')):
            for k in keys[0][j]:
                write_track(bag,rig.pose.bones[k].path_from_id(property_name),[v[j][k] for v in keys],j==0)
    return result
