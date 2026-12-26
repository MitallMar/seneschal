"""Forward and inverse kinematics on a proxy only. No asset writer."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from wrist import *

# Horizontal elliptical sections in rest coordinates. z, y, x radius, y radius
# in mm, then Radius and PawF shares. Carpus takes the remainder.
rings=np.array([
    [450,248,14,18,1,0],[440,252,46,54,1,0],[396,275,55,67,1,0],
    [355,298,52,61,1,0],[317,322,47,51,1,0],[274,347,39,43,1,0],
    [233,373,35,36,1,0],[198,392,35,35,.941,0],
    [178,404,39,39,.588,0],[163,407,41,46,.266,0],
    [145,407,39,42,.015,0],[119,411,38,39,0,.113],
    [93,420,42,48,0,.909],[77,429,49,55,0,1],[56,438,53,56,0,1],
    [39,439,36,45,0,1],[30,444,8,9,0,1]],float)
# A single independent profile experiment at the original angles.
wide=rings.copy()
wide[6:14,4:]=[[1,0],[.88,0],[.64,0],[.45,0],[.22,.03],[.04,.22],[0,.66],[0,.93]]
# Simple ball, pad and four lobes. Each definition = offset from fball + radii (mm).
balls=np.array([[0,1,-11,62,66,50],[0,30,-21,63,59,39]]+
               [[x,65 if abs(x)<25 else 55,-33 if abs(x)<25 else -32,18,36,27] for x in (-48,-16,16,48)],float)
claws=np.array([[x,90 if abs(x)<25 else 80,-31,x*1.04,126 if abs(x)<25 else 115,-50] for x in (-48,-16,16,48)])
def smooth(a):
    x=np.clip(a,0,1)
    return x*x*(3-2*x)
def rotx(degrees):
    return Rotation.from_euler('x',degrees[:,None],degrees=True).as_matrix()
def swing(u,v):
    a=unit(u);b=unit(v)
    c=np.cross(a,b)
    return Rotation.from_quat(np.column_stack([c,1+dot(a,b)])).as_matrix()
def rotations(name,s):
    ids,_,_,yaw=clip(name)
    ii=[names.index(i+s) for i in bones]
    m=mat[ids].reshape(-1,32,4,3)[:,ii,:3].transpose(0,1,3,2)
    B=np.array([[1,0,0],[0,0,-1],[0,1,0]])
    return (turns(-yaw)@B)[:,None]@m@B.T
def adapt(name,s,p,rot,strength=.83,guard=True):
    # The control signal is continuous, gated by lift and contact. Zero at rest.
    v=np.diff(p,axis=1)
    a=tilt(v[:,2])
    gain=smooth((p[:,3,2]-.095)/.130)*(~support(name,s))
    if guard and not name.startswith('leap'):
        # The old actions can meet unrelated neighbours in mid-swing.
        # One untouched frame at either boundary, then a five-frame ramp.
        j=np.arange(len(p))/4
        gain*=smooth((np.minimum(j,j[::-1])-1)/5)
    # Smooth negative part of the inclination. Avoid a sudden stop at vertical.
    delta=strength*6*np.logaddexp(0,-a/6)*gain
    toe=-.53*delta
    roll=rotx(delta)
    target=p.copy()
    target[:,2]=p[:,3]-transform(v[:,2],roll)
    e,_,_=pole_check(target,s)
    # Use the original pole and keep the small interpolation residual.
    before=unit(p[:,2]-p[:,0])
    after=unit(target[:,2]-p[:,0])
    def offset(u,d):
        return u-dot(u,d)[:,None]*d
    u0=p[:,1]-p[:,0]
    a0,b0=norm(v[:,0]),norm(v[:,1])
    d=norm(target[:,2]-p[:,0])
    reach=np.minimum(a0+b0-d,d-np.abs(a0-b0))
    assert reach.min()>.001, (name,s,reach.min())
    x=(a0*a0-b0*b0+d*d)/(2*d)
    # Preserve the pole itself, including the sampled sub-frame residual.
    actual=pole_check(p,s)[0]
    residual=unit(offset(u0,before))-unit(offset(actual-p[:,0],before))
    perp=unit(offset(unit(offset(e-p[:,0],after))+residual,after))
    target[:,1]=p[:,0]+after*x[:,None]+perp*np.sqrt(a0*a0-x*x)[:,None]
    target[gain==0]=p[gain==0]
    newrot=rot.copy()
    for i in [0,1,2]:
        A=roll if i==2 else swing(v[:,i],target[:,i+1]-target[:,i])
        newrot[:,i]=A@rot[:,i]
    newrot[gain==0]=rot[gain==0]
    foot=rotx(toe)
    alt=rot.copy()
    alt[:,3]=foot@rot[:,3]
    alt[gain==0]=rot[gain==0]
    tip=p[:,3]+transform(v[:,3],foot)
    tip[gain==0]=p[gain==0,4]
    both=target.copy()
    both[:,4]=tip
    only=p.copy()
    only[:,4]=tip
    bothrot=newrot.copy()
    bothrot[:,3]=alt[:,3]
    return dict(control=(p,rot),wrist=(target,newrot),toe=(only,alt),
                both=(both,bothrot),weights=(p,rot),finish=(target,newrot)),delta,toe

def tube(s,p,rot,profile):
    theta=np.arange(32)*2*np.pi/32
    z,y,rx,ry,r,f=profile.T
    pivot=origins(s)
    t=np.zeros((len(z),len(theta),3))
    t[:,:,0]=pivot[2,0]+rx[:,None]*np.cos(theta)/1000
    t[:,:,1]=(y[:,None]+ry[:,None]*np.sin(theta))/1000
    t[:,:,2]=z[:,None]/1000
    result=0
    for i,w in enumerate((r,1-r-f,f),1):
        v=np.einsum('tij,mnj->tmni',rot[:,i],t-pivot[i])
        result=result+(v+p[:,None,None,i])*w[None,:,None,None]
    return result,t
def areas(t):
    x=t[...,:-1,:,:];y=t[...,1:,:,:]
    xx=np.roll(x,-1,axis=-2);yy=np.roll(y,-1,axis=-2)
    return np.stack([norm(np.cross(y-x,xx-x)),norm(np.cross(yy-y,xx-y))],-1)
def foot_low(p,rot):
    z=rot[:,3,2,:]
    lo=z@balls[:,:3].T-norm(z[:,None,:]*balls[None,:,3:])
    claw=np.minimum(z@claws[:,:3].T-9,z@claws[:,3:].T)
    return p[:,3,2]+np.minimum(lo.min(1),claw.min(1))/1000
def world(name,pts):
    _,_,base,yaw=clip(name)
    return gd(transform(pts,turns(yaw))+base.reshape((len(base),)+(1,)*(pts.ndim-2)+(3,)))
def impact(name,s,p,rot,control,wide_test=False):
    lock=support(name,s)
    t,ref=tube(s,p,rot,wide if wide_test else rings)
    ratio=areas(t)/areas(ref)
    bending=ratio[:,7:11]
    # The center below PawF is the same independently captured point as in QA/poses.gd.
    sole=world(name,p[:,3]-.061*rot[:,3,:,2])
    ids=clip(name)[0]
    actual=marker[ids,'LR'.index(s)]
    gap=norm(sole-actual)
    lows=np.minimum(foot_low(p,rot),t[:,:,:,2].min((1,2)))
    drift=[]
    for a,b in book['clips'][name]['contacts']['F'+s]:
        m=sole[round(a*240):round(b*240)+1]
        drift.append(norm(m-m[0]).max())
    delta=norm(control-p)
    v=np.diff(p,axis=1)
    q=bends(p)
    angles=wrap(np.diff(tilt(v)))
    hot=(angles[:,1]<=-65)&(angles[:,2]>=65)&(v[:,2,1]<-.03)&~lock
    lengths=norm(np.diff(origins(s),axis=0))
    err=np.abs(norm(v)-lengths)
    mapped=p[:,:4]+np.einsum('tmij,mj->tmi',rot,np.diff(origins(s),axis=0))
    assert norm(mapped-p[:,1:]).max()<2e-6
    assert delta[:,[0,3]].max()==0 and delta[lock].max()==0 and gap[lock].max()<1e-5
    assert err.max()<1e-5 and max(drift)<.005
    changed=delta.max(1)>1.e-7
    a=np.degrees(np.arccos(np.clip(dot(unit(v[1:]),unit(v[:-1])),-1.,1.)))
    item=dict(samples=len(p),support=int(lock.sum()),drift_mm=max(drift)*1000,
        marker_check_mm=gap[lock].max()*1000,sole_y_mm=np.abs(lows[lock]).max()*1000,
        worst_y_mm=lows.min()*1000,changed_min_y_mm=lows[changed].min()*1000 if changed.any() else None,
        max_delta_mm=serial(delta.max(0)*1000),length_error_mm=err.max()*1000,
        max_angle_step=serial(a.max(0)),max_joint=serial(q.max(0)),double_samples=int(hot.sum()),
        band_min=bending.min(),band_max=bending.max(),band_bad=int((bending<.5).sum()),
        worst_frame=np.unravel_index(bending.argmin(),bending.shape)[0]/4)
    if name==main:
        k=89
        item['frame22']={'angles':serial(q[k]),'inclination':serial(tilt(v[k])),
            'forward_mm':serial(v[k,:,1]*1e3),'band_min':bending[k].min(),
            'band_bad':int((bending[k]<.5).sum()),'band_total':int(bending[k].size),
            'elbow_mm':delta[k,1]*1e3,'wrist_mm':delta[k,2]*1e3,'tip_mm':delta[k,4]*1e3}
    return item

def series():
    res={}
    for name in protected['added']:
        if not name.startswith('leap'):continue
        res[name]={}
        for s in 'LR':
            p=position(name,s)[0]
            r=rotations(name,s)
            variants,dc,dt=adapt(name,s,p,r)
            out={k:impact(name,s,x,y,p,k in ('weights','finish')) for k,(x,y) in variants.items()}
            res[name][s]=out
            if name==main:
                for k,v in out.items():
                    a=v['frame22']
                    print(s,k,'bends',np.round(a['angles'],1),'travel',np.round(a['forward_mm'][1:]),
                          'area',round(a['band_min'],2),a['band_bad'],'worst',round(v['band_min'],2),v['worst_frame'])
    save('trial.json',res)
    for k in out:
        rows=[s[k] for j in res.values() for s in j.values()]
        print(k,'ticks',sum(r['samples'] for r in rows),'contacts',sum(r['support'] for r in rows),
            'bad',sum(r['double_samples'] for r in rows),'floor',round(min(r['worst_y_mm'] for r in rows),3),
            'drift',round(max(r['drift_mm'] for r in rows),3),'gap',round(max(r['sole_y_mm'] for r in rows),3),
            'change',np.max([r['max_delta_mm'] for r in rows],0).round(1),
            'step',np.max([r['max_angle_step'] for r in rows],0).round(2),
            'area',round(min(r['band_min'] for r in rows),3))
if __name__=='__main__':series()
