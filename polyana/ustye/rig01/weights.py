"""Build reproducible skin weights for the P2 fitting pilot, separately per mesh."""
import numpy as np
from anatomy import SIDES,DIGITS
def ramp(x,a,b):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)
def unit(v):
    return v/np.linalg.norm(v)
def weights(A,p,F,edition=1):
    names=list(A.bones)
    W=np.zeros((len(p),len(names)))
    def put(k,w):W[:,names.index(k)]+=w
    H=A.h
    x,y,z=p.T/H*1000
    side=np.where(x<0,-1,1)
    X=np.abs(x)
    sh,e,w=np.array(A.arm(1))*1000/H
    ny,nz,hz=A.d['neck']
    # The undershirt has a separate collar and sleeves. Keep attachment weights
    # consistent for repeated coordinates on the two sides of each material seam.
    armpit=(sh[0]-.5)+(sh[0]-e[0])/(sh[2]-e[2])*(z-sh[2])-34
    arm=ramp(X,np.minimum(armpit,157)-7,np.minimum(armpit,157)+8)*ramp(z,336,385)*ramp(z,863,820)
    arm*=ramp(X,sh[0]-66,sh[0]-27)
    if edition>=3:
        # Distinguish the inside of the elbow from the side of the chest.
        # The horizontal cut is below the armpit on the six surveyed bodies.
        band=(X>36)&(z<724)
        graph=[[] for i in range(len(p))]
        for i,j,k in F[band[F].all(1)].tolist():
            graph[i].extend((j,k));graph[j].extend((i,k));graph[k].extend((i,j))
        seen=set(); connected=arm.copy()
        for start in np.where(band)[0]:
            if start in seen:continue
            chunk=[start];seen.add(start)
            for i in chunk:
                for j in graph[i]:
                    if j not in seen:chunk.append(j);seen.add(j)
            if len(chunk)<10:continue
            if np.min(z[chunk])<320:connected[chunk]=0
            elif np.max(X[chunk])>185:connected[chunk]=1
        arm+=(connected-arm)*ramp(z,724,699)
    leg=(1-arm)*ramp(z,A.d['hip'][2]+32,A.d['hip'][2]-43)
    trunk=1-arm-leg
    for a,b,k in [(572,643,'Pelvis'),(651,730,'Spine'),(722,791,'Ribs'),(nz-17,nz+18,'Chest'),(hz-52,hz-17,'Neck')]:
        u=ramp(z,a,b)
        put(k,trunk*(1-u));trunk*=u
    put('Head',trunk)
    for s,t in SIDES.items():
        def at(k):return np.array(A.joints[k+t])
        def add(k,v):put(k+t,v)
        hip,knee,ankle,ball=[at(k) for k in ('hip','knee','heel','ball')]
        sh,el,wrist=[np.array(q) for q in A.arm(s)]
        legside=leg*(side==s)
        shin=ramp((p-knee)@unit(ankle-hip),-.043*H,.045*H)
        foot=ramp(p[:,2]-ankle[2],.028*H,-.022*H)
        toes=ramp(p[:,1]-ball[1],.015*H,-.018*H)
        add('Thigh',legside*(1-shin));add('Shin',legside*shin*(1-foot))
        add('Foot',legside*shin*foot*(1-toes));add('Toe',legside*shin*foot*toes)
        sidearm=arm*(side==s)
        upper=unit(el-sh);lower=unit(wrist-el)
        fore=np.linalg.norm(el-wrist)
        shoulder=ramp((p-sh)@upper,-.025*H,.037*H)
        add('Clavicle',sidearm*(1-shoulder))
        a=sidearm*shoulder
        at_el=(p-el)@unit(upper+lower)
        at_wrist=(p-wrist)@unit(lower+np.array((0,0,-1)))
        forearm=ramp(at_el,-.21*fore,.21*fore)
        palm=ramp(at_wrist,-.122*fore,.123*fore)
        twist=ramp(((p-el)@lower)/fore,.06,.93)
        if edition>=2:
            # Wider, nearly linear transfer on the flexor side, a half-angle
            # helper for the olecranon. The armband follows the middle turn.
            ax=unit(upper+lower)
            inside=unit(np.array([0.,-1.,0.])+ax*ax[1])
            r=(p-el)@inside
            width=.155*fore+np.maximum(0,r)*1.48
            v=at_el/width
            soft=np.maximum(0.,np.abs(v)-.82)
            forearm=.5+.5*np.sign(v)*np.where(np.abs(v)<1.18,np.abs(v)-soft**2/.72,1.)
            boost=.91*ramp(r,.018*fore,-.155*fore)*ramp(abs(v),1.02,.16)
            add('Elbow',a*boost)
            a=a*(1-boost)
            t0=((p-el)@lower)/fore
            twist=.61*ramp(t0,.04,.32)+.39*ramp(t0,.81,.993)
        add('UpperArm',a*(1-forearm))
        add('Forearm',a*forearm*(1-palm)*(1-twist))
        add('Turn',a*forearm*(1-palm)*twist)
        # Bind to the individual phalanges. Limit influence by distance along
        # the finger as well as by distance to avoid stealing the thumb web.
        hand=a*forearm*palm
        ix=np.flatnonzero(hand>0)
        q=p[ix]
        dists=[];masks=[];chain=[]
        for digit in DIGITS:
            bones=[A.bones[digit+str(j+1)+t] for j in range(3)]
            joints=np.array([b[0] for b in bones]+[bones[-1][1]])
            starts=joints[:-1];axis=np.diff(joints,axis=0)
            lengths=np.linalg.norm(axis,axis=1)
            raw=((q[:,None]-starts)*axis).sum(2)/(lengths**2)
            dist=np.linalg.norm(q[:,None]-starts-np.clip(raw,0,1)[:,:,None]*axis,axis=2).min(axis=1)
            dists.append(dist)
            ph=ramp(raw[:,0],-.59,.53)
            ip=ramp(raw[:,1],-.55,.56);tip=ramp(raw[:,2],-.58,.52)
            masks.append(ph)
            chain.append(np.stack([1-ip,ip*(1-tip),ip*tip],axis=1))
        dist=np.stack(dists,axis=1)
        winner=dist.argmin(1)
        taken=np.zeros(len(q))
        for i,digit in enumerate(DIGITS):
            win=(winner==i)*masks[i]*ramp(dist[:,i],.023*H,.011*H)
            taken+=win
            for j in range(3):W[ix,names.index(digit+str(j+1)+t)]+=hand[ix]*win*chain[i][:,j]
        W[ix,names.index('Hand'+t)]+=hand[ix]*(1-taken)
    if np.max(abs(W.sum(1)-1))>.00001:raise ValueError('incomplete weights')
    # Smooth within surface adjacency. Preserve disconnected sheets and rigid areas.
    a,b=F.ravel(),np.roll(F,1,1).ravel()
    weight=np.bincount(a,minlength=len(p))
    region=(X<157)&(z>485)&(z<856)|(z<555)&(X<150)&(z>430)
    if edition>=3:region|=(X>160)&(z>371)&(z<556)
    for _ in range(4):
        for j in np.nonzero(W[region].max(0)>0)[0]:
            mean=np.bincount(a,W[b,j],minlength=len(p))/np.maximum(weight,1)
            W[region,j]=.55*W[region,j]+.45*mean[region]
    W[W<.0002]=0
    ids=np.argsort(-W,kind='stable')[:,:4]
    vals=np.take_along_axis(W,ids,axis=1)
    vals/=vals.sum(1)[:,None]
    assert np.isfinite(vals).all()
    return names,ids,vals
