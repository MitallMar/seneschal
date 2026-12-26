"""Offline contact pass. Fixed ledge, no runtime solver. All quantities in mm."""
import math
import numpy as np
from mathutils import Vector as V, Quaternion as Q
from anatomy import SIDES,DIGITS
from motion import X,Y,Z,I,q
from transfer import basis,palm,ramp,limited,delta
TOP=1000.
EDGE=-760.
def chain(A,G,hip,k):
    a,b,p=A.bones[k]
    if k=='Pelvis':return hip
    return chain(A,G,hip,p)+G[p]@(a-A.bones[p][0])
def ik(A,G,hip,key1,key2,goal,pole=None):
    a=chain(A,G,hip,key1)
    b=chain(A,G,hip,key2)
    end=b+G[key2]@(A.bones[key2][1]-A.bones[key2][0])
    l=(b-a).length;m=(end-b).length
    axis=(goal-a).normalized()
    dist=max(abs(l-m)+.5,min((goal-a).length,l+m-1.0))
    u=(dist*dist+l*l-m*m)/(2*dist)
    ref=(b-a) if pole is None else pole
    side=(ref-axis*ref.dot(axis)).normalized()
    if side.length<.8:side=axis.cross(X).normalized()
    middle=a+u*axis+side*math.sqrt(max(0,l*l-u*u))
    # Preserve the pole-plane and the donor roll.
    G[key1]=(b-a).rotation_difference(middle-a)@G[key1]
    G[key2]=(end-b).rotation_difference(a+axis*dist-middle)@G[key2]
    return (goal-a).length-dist
def tuck(A,G,t):
    up=G['UpperArm'+t];front=G['Forearm'+t]
    G['Elbow'+t]=up.slerp(front,.5)
    G['Sleeve'+t]=front.slerp(G['Turn'+t],.61)
def sampler(A,mesh,p,mask):
    # Sparse linear skinning for a small contact region.
    table={}
    names=[g.name for g in mesh.vertex_groups]
    for i in np.flatnonzero(mask):
        for g in mesh.data.vertices[int(i)].groups:
            if g.weight:table.setdefault(names[g.group],[]).append((i,g.weight))
    groups=[]
    for k,data in table.items():
        ids,w=np.asarray(data).T
        ids=ids.astype(int);groups.append((ids,k,w,p[ids]-np.array(A.bones[k][0])))
    def zmin(G,hip):
        z=np.zeros(len(p))
        for ids,k,w,v in groups:
            loc=chain(A,G,hip,k)
            z[ids]+=(loc.z+v@np.asarray(G[k].to_matrix()[2]))*w
        return float(z[mask].min())
    return zmin
def fit(A,mesh,frames,key):
    p=np.asarray([v.co[:] for v in mesh.data.vertices])*1000
    soles={t:p[(p[:,0]*s>0)&(p[:,2]<.055*A.h)]-np.array(A.joints['heel'+t]) for s,t in SIDES.items()}
    wrist=A.joints['wrist.L']
    hand=(p[:,0]>.174*A.h)&(p[:,2]<wrist.z-.011*A.h)&(p[:,2]>.35*A.h)
    left=sampler(A,mesh,p,hand)
    step=sampler(A,mesh,p,p[:,2]<.085*A.h)
    for n,(G,root,hip) in enumerate(frames):
        def low(t):
            r=G['Foot'+t]
            return chain(A,G,hip,'Foot'+t).z+(soles[t]@np.array(r.to_matrix())[2]).min()
        if key=='Walk':
            hip.z+=.6-step(G,hip)
            if A.name.startswith('orc'):
                for s,t in SIDES.items():
                    outward=q(Y,-s*3)
                    for k in G:
                        if k.endswith(t) and k.split('.')[0] not in ('Clavicle','Thigh','Shin','Foot','Toe'):
                            G[k]=outward@G[k]
        if key=='Block':
            if n==0:
                pins={t:chain(A,G,hip,'Foot'+t) for t in SIDES.values()}
                for t,pin in pins.items():pin.z=A.joints['heel'+t].z+.5
            hip.z-=18
            for t,pin in pins.items():
                ik(A,G,hip,'Thigh'+t,'Shin'+t,pin)
                G['Foot'+t]=G['Toe'+t]=I
        if key!='Climb':continue
        # The source trajectory moves 937 mm vertically. Its ankle, hip
        # and root curves have different lifts. Fit the sole to a real step.
        t=n
        foot='Foot.R'
        pin=V((-.094*A.h,-866.,TOP+A.joints['heel.R'].z+.7))
        contact=ramp(t,5,15)*ramp(t,36,29)
        # Keep a continuous take-off, landing, and centre of gravity.
        hip.z+=(.6-low('.L'))*ramp(t,6,0)
        hip.z+=(TOP+.6-low('.L'))*ramp(t,32,38)
        hip.y-=68*ramp(t,2,9)*ramp(t,38,31)
        before=chain(A,G,hip,foot)
        hip+=contact*(pin-before)
        # Clear the rear knee. Keep height without moving the planted boot.
        soar=ramp(t,4,10)*ramp(t,19,12)
        hip.z+=156*soar
        hip.y+=42*soar
        if t>=6 and t<=35:
            ik(A,G,hip,'Thigh.R','Shin.R',before.lerp(pin,contact))
        tilt=q(X,(17.5+max(0,A.h-1810)*.021)*ramp(t,4,11)*ramp(t,22,14))
        for k in G:
            if k.split('.')[0] in ('Spine','Ribs','Chest','Neck','Head','Clavicle'):
                G[k]=tilt@G[k]
        G['Foot.R']=G['Foot.R'].slerp(I,contact)
        G['Toe.R']=G['Toe.R'].slerp(I,contact)
        if 5<=t<15:
            weight=ramp(t,4,8)*ramp(t,15,12)
            goal=chain(A,G,hip,foot)
            goal.z+=max(0.,TOP+80-low('.R'))*weight
            ik(A,G,hip,'Thigh.R','Shin.R',goal)
        # Reposition the left palm only for the push. Derive the clearance
        # from this mesh in the target orientation, not a scalar height ratio.
        plant=ramp(t,4,12)*ramp(t,25,16)
        if plant>0:
            flat=q(X,-3)@basis(-Y,X)@palm(A,'.L').inverted()
            inset=A.h*.032
            hold=V((.177*A.h,-813.,TOP+inset+1))
            old=chain(A,G,hip,'Hand.L')
            target=old.lerp(hold,plant)
            target.z+=92*ramp(t,3,8)*ramp(t,12,8)+114*ramp(t,16,20)*ramp(t,26,21)
            lowarm=G['Forearm.L'].copy()
            ik(A,G,hip,'UpperArm.L','Forearm.L',target)
            G['Turn.L']=G['Forearm.L']@lowarm.inverted()@G['Turn.L']
            tuck(A,G,'.L')
            for k in ['Hand','Grip']+[d+i for d in DIGITS for i in '123']:
                off=q(Y,42) if k.startswith('Thumb') else q(X,-23) if k[-1].isdigit() else I
                G[k+'.L']=G[k+'.L'].slerp(off@flat,plant)
            if 9<=t<=20:
                for _ in range(2):
                    err=TOP+.8-left(G,hip)
                    if plant<1 and err<0:break
                    loc=chain(A,G,hip,'Hand.L')
                    lowarm=G['Forearm.L'].copy()
                    ik(A,G,hip,'UpperArm.L','Forearm.L',loc+Z*err)
                    G['Turn.L']=G['Forearm.L']@lowarm.inverted()@G['Turn.L']
                    tuck(A,G,'.L')
    return frames
