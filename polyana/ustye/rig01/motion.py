"""FK studies in rest space. Same anatomical angles for each fitted skeleton."""
import math
import numpy as np
from mathutils import Vector as V,Matrix as M,Quaternion as Q
from anatomy import SIDES,DIGITS
FPS=60
def q(axis,degrees):return Q(V(axis),math.radians(degrees))
I=Q((1,0,0,0))
X,Y,Z=[V(v) for v in [(1,0,0),(0,1,0),(0,0,1)]]
# adduction, shoulder lift, elbow flex, turn, wrist extension, deviation, fingers
rest=(0,0,0,0,0,0,0)
def pair(a,b=None,lean=0,yaw=0):
    return [*a,*(a if b is None else b),lean,yaw]
CLIPS={
    'Bend':{0:pair(rest),30:pair((10,5,50,0,0,0,0),rest),60:pair((10,5,102,0,0,0,0),rest),
            90:pair((10,5,50,0,0,0,0),rest),120:pair(rest)},
    'Turn':{0:pair((12,8,66,0,0,0,.1)),36:pair((12,8,66,33,26,10,.45),(12,8,66,-28,-23,-10,.2)),
            72:pair((12,8,66,0,0,0,.1)),108:pair((12,8,66,-28,-23,-10,.2),(12,8,66,33,26,10,.45)),
            144:pair((12,8,66,0,0,0,.1))},
    'Watch':{0:pair((12,2,47,5,0,0,1),(13,6,70,6,0,0,1)),
             44:pair((7,21,80,-13,6,4,1),(16,24,63,11,0,6,1),3,12),
             80:pair((15,42,38,5,0,0,1),(8,12,95,-4,-7,0,1),6,-10),
             118:pair((11,23,72,8,-5,0,1),(9,10,87,-6,5,-4,1),1,-7),
             160:pair((12,2,47,5,0,0,1),(13,6,70,6,0,0,1))}}
def controls(clip,f):
    lib=CLIPS[clip]
    if f in lib:return lib[f]
    l=max(k for k in lib if k<f);r=min(k for k in lib if k>f)
    a=.5-.5*math.cos(math.pi*(f-l)/(r-l))
    return [(1-a)*v+a*w for v,w in zip(lib[l],lib[r])]
def pose(A,clip,f):
    ctl=controls(clip,f)
    out={}
    lean,yaw=ctl[-2:]
    out['Spine']=q(Z,yaw*.37)@q(X,lean*.61)
    out['Chest']=q(Z,yaw*.63)@q(X,lean*.39)
    out['Neck']=q(Z,-yaw*.54)@q(X,-lean*.7)
    for i,(s,t) in enumerate(SIDES.items()):
        ad,up,bend,turn,wrist,dev,curl=ctl[7*i:7*i+7]
        sh,e,w=A.arm(s);L=(w-e).normalized()
        axis=L.cross(-Y).normalized()
        horizontal=L.cross(axis).normalized()
        out['Clavicle'+t]=q(Z,-s*up*.16)@q(Y,-s*up*.08)
        out['UpperArm'+t]=q(X,-up)@q(Y,s*ad)
        out['Forearm'+t]=q(axis,bend)
        if A.edition>=2:out['Elbow'+t]=q(axis,bend*.5)
        out['Turn'+t]=q(L,s*turn)
        out['Sleeve'+t]=q(L,-s*turn*.39)
        out['Hand'+t]=q(horizontal,s*wrist)@q(axis,dev)
        for j,digit in enumerate(DIGITS):
            for seg in (1,2,3):
                if j==0:
                    u=(q(Z,-s*4*curl)@q(X,-9*curl)@q(Y,-s*30*curl)) if seg==1 else q(Y,-s*18*curl)
                else:
                    angle=[41,56,29][seg-1]*curl
                    u=q(V((s*.16,1,0)),s*angle)
                out[digit+str(seg)+t]=u
    return out
def local(A,rig,clip,f):
    result={}
    for k,delta in pose(A,clip,f).items():
        r=rig.data.bones[k].matrix_local.to_quaternion()
        result[k]=r.inverted()@delta@r
    return result
def animate(A,rig,clips=CLIPS):
    import bpy
    anim=rig.animation_data_create()
    actions=[]
    for clip in clips:
        action=bpy.data.actions.new(clip);action.use_fake_user=True
        slot=action.slots.new('OBJECT',rig.name)
        strip=action.layers.new('Motion').strips.new(type='KEYFRAME')
        bag=strip.channelbag(slot,ensure=True)
        ts=np.array(sorted(CLIPS[clip]),dtype='f')
        # A regular table of 5-frame keys stays hand editable in Blender.
        ts=np.union1d(ts,np.arange(0,int(ts[-1])+1,5,dtype='f'))
        keys=[local(A,rig,clip,int(i)) for i in ts]
        for k in keys[0]:
            data=np.array([list(r[k]) for r in keys],dtype='f')
            for n in range(1,len(data)):
                if data[n-1]@data[n]<0:data[n]*=-1
            if np.allclose(data,[1,0,0,0],atol=2e-6):continue
            for j in range(data.shape[1]):
                fc=bag.fcurves.new(data_path=rig.pose.bones[k].path_from_id('rotation_quaternion'),index=j)
                fc.keyframe_points.add(len(ts))
                fc.keyframe_points.foreach_set('co',np.stack([ts,data[:,j]],axis=1).ravel())
                for kp in fc.keyframe_points:kp.interpolation='LINEAR'
                fc.update()
        actions.append((action,slot))
    anim.action,anim.action_slot=actions[0]
    return actions
