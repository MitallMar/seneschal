"""Shared mechanics. The rig defines the endpoints; no actor inherits its neighbour's arm."""
from rig import *
from math import tau
from itertools import product

def times(n):
    return np.linspace(0.,1.,n+1)

def path(n,x=0.,yaw=0.):
    return np.column_stack((times(4*n)*n/30.,np.broadcast_to(x,4*n+1),np.zeros(4*n+1),np.broadcast_to(yaw,4*n+1)))

def runs(t,v):
    return [[float(t[i]),float(t[j-1])] for i,j in np.flatnonzero(np.diff(np.r_[False,v,False])).reshape(-1,2)]

def mark(ground,dur):
    return {nm:runs(times(len(v)-1)*dur,v) for nm,v in ground.items()}

def worldshape(start,body):
    return body[:,None]@start[None]

def bodypose(r,q,d):
    result=np.tile(r.neutral,(len(q),1,1,1))
    body=rotate(r.head[1],q,d)
    result[:,1:10]=body[:,None]
    return result

def swivel(r,m,j,angles):
    # Apply around the correct local pivot and only to its own children.
    end=6 if j<6 else 10
    m[:,j:end]=m[:,j:end]@rotate(r.head[j],angles)[:,None]

def follow(r,m,b,tweak=.0):
    # Counterweight varies with actual working end. R is always R, irrespective of travel.
    if r.key=='K01':
        swivel(r,m,6,orient(0,0,b*3.1))
        swivel(r,m,7,orient(-4.2*b,0,-b*4.6))
        swivel(r,m,9,orient(-3.2*b))
        swivel(r,m,2,orient(0,0,-b*2.7))
    elif r.key=='K02':
        swivel(r,m,6,orient(0,0,b*2.5))
        swivel(r,m,7,orient(-2.2*b,b*3.6))
        swivel(r,m,8,orient(-2.*b,0,b*5.2))
        swivel(r,m,2,orient(0,0,-2.*b))
    elif r.key=='K03':
        swivel(r,m,6,orient(0,0,1.8*b))
        swivel(r,m,7,orient(1.7*b,-1.7*b))
        swivel(r,m,8,orient(-3*b,2*b))
        swivel(r,m,2,orient(0,0,-1.9*b))
    else:
        for j,s in [(2,1.),(6,-1.)]:
            swivel(r,m,j,orient(0,0,-1.1*b*s))
            swivel(r,m,j+1,orient(-1.7*b*s))
            swivel(r,m,j+2,orient(1.7*b*s,0,1.1*b*s))
    return m

def plant(r,m):
    return r.apply_legs(m,{k:np.broadcast_to(I,(len(m),4,4)) for k in r.legs})

def scale_vec(b,p):
    return b[:,None]*np.asarray(p)

def spin(u,n):
    t=n*u
    v=np.where(t<.5,t**2,np.where(t>n-.5,n-.5-(n-t)**2,t-.25))
    return v*pi/(2*(n-.5))

def turned(r,code,s,n,swing,height):
    t=times(swing*n)
    a=t*n
    roll=np.sin(pi*a)
    shift=np.column_stack([roll*s*.009,np.zeros(len(a)),np.sin(tau*a)*.0035])*r.head[1,2]/.28
    motion=bodypose(r,orient(0,.84*roll,-.6*roll*s),shift)
    follow(r,motion,np.sin(t*pi)*s*.70+.18*roll)
    spread=ramp(t*n,0,1.3)*ramp(t*n,n,n-1.3)
    if r.key=='K04':spread*=0.
    if r.key in ('K01','K02'):
        swivel(r,motion,2,orient(0.,0.,-3.1*spread))
        swivel(r,motion,6,orient(0.,0.,1.4*spread))
    mask={}
    goals={}
    for leg in r.legs:
        tag='tip.'+leg
        d=r.tips[tag]
        offset=int(r.feet[tag]['phase_offset']>.5)
        if s>0:offset=1-offset
        u=times(swing*n*4)
        pair=np.minimum(n//2-1,np.floor((u*n+1.e-10)*.5))
        lift=np.clip(u*n-2*pair-offset,0.,1.)
        angle=s*((pair+ease(lift))*pi/n-spin(u,n))
        dst=mv(turn(Z,np.rad2deg(angle[::4])),d)+scale_vec(np.sin(pi*lift[::4])**2*height,Z)
        # Slight splay over the planted point prevents the first and second shins crossing.
        q=turn(X,spread*([1.5,-4.,-.9,0.][int(leg[1])-1])*(1. if r.key in ('K01','K02') else 0.))
        goals[leg]=m4(q,dst-mv(q,d))
        mask[tag]=(lift<1e-6)|(lift>1.-1.e-6)
    return r.apply_legs(motion,goals,spread),path(len(t)-1,yaw=s*spin(u,n)),mark(mask,(len(t)-1)/30.)

def reference_turn(work):
    donor=Rig(work,'K04')
    cfg=read(source(work,'K04','motion'))['clips']
    worst=0.
    for side in 'RL':
        m,p,c=turned(donor,'Pivot'+side,1 if side=='L' else -1,24,6,.119)
        arm=donor.clip('Turn'+side)
        rec=cfg['K04_Turn'+side]
        assert np.allclose(p,rec['root'],atol=2.e-6)
        for tag,d in donor.tips.items():
            j=donor.j(tag)
            assert np.allclose(c[tag],rec['contacts'][tag],atol=1.e-6)
            worst=max(worst,float(norm(transform(m[:,j],d)-transform(arm[:,j],d)).max()))
    assert worst<.000005,worst
    return worst

def original_foot(r,suffix,n):
    u=times(n*4)
    masks={}
    for name,p in r.feet.items():
        down=np.ones(len(u),bool)
        if suffix=='Sidestep':
            down=((u+p['phase_offset']+1e-6)%1.)<=.600002
        elif suffix=='Brake' and p['brake_air']:
            a,b=p['brake_air']
            down=~((u>a+1.e-7)&(u<b-1.e-7))
        elif suffix=='Ambush':
            a,b=p['ambush_air_seconds']
            down=~((u*1.9>a+1.e-7)&(u*1.9<b-1.e-7))
        masks[name]=down
    return mark(masks,n/30.)

def left_step(r,suffix):
    src=r.clip(suffix+'R')
    m=src.copy()
    mirror=np.diag([-1.,1.,1.,1.])
    for name,ids in r.legs.items():
        other=r.legs[('L' if name[0]=='R' else 'R')+name[1]]
        test=transform(mirror,r.head[other])
        assert norm(test-r.head[ids]).max()<.000002
        m[:,ids]=mirror@src[:,other]@mirror
    n=len(m)-1
    u=times(n)
    # The legs change leading group. Preserve handedness of the tool.
    gain=np.sin(tau*u)*np.sin(pi*u)**2
    if suffix=='Brake':gain=np.sin(pi*u)**2*.42
    follow(r,m,-.42*gain)
    return m

def launch(r,side,target,dist,step):
    sign=1 if side=='L' else -1
    n=int(step*.4)
    t=times(n)
    # Target plants one foursome, the other has just advanced half a stride.
    # Hermite displacement. Its final speed is the first derivative of Step.
    u=times(n*4)
    dx=sign*dist*((7/30.)*ease(u)+(n/step)*(u**3-u**2))
    peak=np.sin(pi*t)**2
    vec=np.column_stack([-sign*peak*.012,peak*.009,-peak*.014])*r.head[1,2]/.28
    m=bodypose(r,orient(.4*peak,-sign*1.25*peak,0),vec)
    for j in range(2,10):
        q=R.from_matrix(target[j,:3,:3]).as_rotvec()
        rot=R.from_rotvec(ease(t)[:,None]*q).as_matrix()
        # Compose along the real hierarchy to keep the pivot in its parent.
        pt=transform(m[:,r.parent[j]],r.head[j])
        m[:,j]=m4(rot,pt-mv(rot,r.head[j]))
    goals={}
    stance={}
    for leg,(thigh,shin,j) in r.legs.items():
        tag='tip.'+leg
        x=transform(target[j],r.tips[tag])-r.tips[tag]
        advance=x[0]+dx[-1]
        assert abs(x[1])+abs(x[2])<2.e-6
        if abs(advance)<.00001:
            v=np.zeros(len(u))
            reach=0.
        else:
            assert abs(advance-sign*dist*.5)<.00001
            v=np.clip(u*1.2,0.,1.)
            reach=advance
        z=np.sin(v*pi)**2*dist*.238
        goals[leg]=m4(np.eye(3),np.column_stack([reach*ease(v)-dx,np.zeros(len(u)),z])[::4])
        stance[tag]=(v<1.e-7)|(v>1.-1.e-7)
    r.apply_legs(m,goals)
    m[0]=r.neutral
    m[-1]=target
    return m,path(n,dx),mark(stance,n/30.)

class Book:
    def __init__(self,r):
        self.r=r
        self.names={}
        self.extra={}
        self.data={}
        self.tracks={}
        if r.key in ('K03','K04'):
            original=read(source(r.work,r.key,'motion'))['clips']
        else:original={}
        flows={'Sidestep':('StepR','right','right'),'Brake':('BrakeR','right','rest'),
               'Ambush':('Ambush','hidden','rest'),'Close':('Close','rest','locked'),
               'Hold':('Hold','locked','locked'),'Open':('Open','locked','rest')}
        for side,st in [('R','right'),('L','left')]:
            for action,enter,leave in [('Step',st,st),('Brake',st,'rest'),('Turn','locked','locked')]:
                code=action+side
                flows[code]=(code,enter,leave)
        for key,m in r.old.items():
            suffix=key.split('_')[-1]
            role,start,end=flows.get(suffix,(suffix,'rest','rest'))
            n=len(m)-1
            if key in original:
                row=original[key]
                root=row['root']
                contacts=row['contacts']
                events=row['events']
            else:
                u=times(n*4)
                root=path(n,{'StepR':-.32*u,'BrakeR':-.32*4/15.*(1.5*u-.5*u**3)}.get(role,0))
                contacts=original_foot(r,suffix,n)
                events={'Ambush':[(9,'reveal'),(21,'ready'),(33,'swing'),(42,'strike')],
                        'Snatch':[(16,'reach'),(21,'grip'),(24,'drag'),(35,'release')],
                        'Sweep':[(18,'ready'),(32,'strike')]}.get(role,[])
            self.record(role,start,end,m,root,contacts,events,original=key)

    def record(self,role,start,end,m,root=None,contacts=None,events=(),original=None):
        n=len(m)-1
        key=original or self.r.key+'_'+role
        assert m.shape==(n+1,34,4,4) and role not in self.names
        if root is None:root=path(n)
        if contacts is None:contacts={s:[[0.,n/30.]] for s in self.r.tips}
        ev=[x if isinstance(x,dict) else dict(t=x[0]/30.,name=x[1]) for x in events]
        assert len(root)==4*n+1 and set(contacts)==set(self.r.tips)
        self.names[role]=key
        self.tracks[role]=m
        self.data[key]=dict(role=role,begin=start,end=end,source=bool(original),duration=n/30.,
                            root=np.asarray(root).tolist(),contacts=contacts,events=ev)
        if not original:self.extra[key]=m

    def common(self):
        r=self.r
        if 'Idle' not in self.names:
            u=times(90)
            s=np.sin(tau*u)
            pulse=s*np.sin(pi*u)
            m=bodypose(r,orient(-.61*s,.43*pulse,.74*s),np.column_stack([.004*pulse,-.007*s,.010*s]))
            follow(r,m,.46*pulse)
            swivel(r,m,5,orient(-4.2*(1.-np.cos(tau*u))))
            self.record('Idle','rest','rest',plant(r,m))
            for role in ['Step','Brake']:
                k=role+'R'
                src=self.data[self.names[k]]
                c={name.replace('.R','.X').replace('.L','.R').replace('.X','.L'):v for name,v in src['contacts'].items()}
                p=np.array(src['root'])
                p[:,1]*=-1
                self.record(role+'L','left','left' if role=='Step' else 'rest',left_step(r,role),p,c)
        dist=abs(self.data[self.names['StepR']]['root'][-1][1])
        for side,st in [('R','right'),('L','left')]:
            src=self.tracks['Step'+side]
            self.record('Start'+side,'rest',st,*launch(r,side,src[0],dist,len(src)-1))
            sign=1 if side=='L' else -1
            swings,height={'K01':(5,.055),'K02':(5,.058),'K03':(6,.097),'K04':(6,.119)}[r.key]
            self.record('Pivot'+side,'rest','rest',*turned(r,'Pivot'+side,sign,24 if r.key=='K04' else 30,swings,height))
        t=times(27)
        q=curve(t,(0,0),(.17,1.),(.42,-.22),(.64,.13),(1.,0.))
        c=curve(t,(0,0),(.24,1.),(.52,-.22),(1.,0.))
        m=bodypose(r,orient(-3.5*q,2.4*q,-2*q),scale_vec(q,[.016,.052,-.014])*r.head[1,2]/.30)
        follow(r,m,c*1.1)
        if r.key in ('K01','K02'):
            swivel(r,m,6,orient(0.,0.,6.*np.maximum(c,0)))
            swivel(r,m,2,orient(0.,0.,-2.*np.maximum(c,0)))
        self.record('Hit','rest','rest',plant(r,m),events=[(5,'recoil')])
        return self

    def route(self):
        return dict(actor=self.r.key,rate=30,root_rate=120,coordinate='Godot local metres, t X Z yaw; parent scale once',
                    parent_scale=self.r.scale,source=ID[self.r.key],roles=self.names,clips=self.data)

    def save(self,dest):
        key=self.r.key
        dst=dest/key
        dst.mkdir(parents=True,exist_ok=False)
        self.r.write(self.extra,dst/(key+'.glb'))
        write(dst/'route.json',self.route())
        np.savez(dst/'poses.npz',**{self.names[k]:q for k,q in self.tracks.items()})
        print(key,len(self.data),'clips',sum(len(q) for q in self.tracks.values()),'samples',flush=True)
