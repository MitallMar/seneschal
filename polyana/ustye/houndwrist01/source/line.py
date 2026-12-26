"""Second wrist study. All inputs are read-only, output consists of numerical proxy poses."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *
from interpolate import bake

jumps=sorted(n for n in protected['added'] if n.startswith('leap'))
levels=(6,12,20)
soft=rings.copy()
soft[10:15,5]=[0,.16,.41,.62,.94]
def normal_to(v,axis):
    return v-axis*dot(v,axis)[:,None]

def straighten(name,s,reference,goal):
    p,r=reference
    # Close two triangles, keeping the elbow side and transporting the existing
    # wrist bend plane. This changes neither shoulder, finger target nor toe pitch.
    u,e,w,f=p[:,0],p[:,1],p[:,2],p[:,3]
    a,b,c=norm(np.diff(p[:,:4],axis=1)).T
    initial=bends(p)[:,1]
    free=np.flatnonzero(~support(name,s))
    first,last=free[0]-1,free[-1]+1
    assert len(free)==last-first-1
    t=(np.arange(len(p))-first)/(last-first)
    gain=smooth((t-.10)/.36)*smooth((.98-t)/.15)
    # Limit large bends smoothly while retaining the small angles.
    k=6
    target=initial/(1+(initial/goal)**k)**(1/k)
    alpha=np.deg2rad(initial+gain*(target-initial))
    length=np.sqrt(b*b+c*c+2*b*c*np.cos(alpha))
    d=norm(f-u)
    axis=unit(f-u)
    lateral=unit(normal_to(e-u,axis))
    x=(a*a+d*d-length*length)/(2*d)
    assert np.min(a*a-x*x)>1e-8
    elbow=u+x[:,None]*axis+np.sqrt(a*a-x*x)[:,None]*lateral
    old=unit(f-e)
    new=unit(f-elbow)
    plane=normal_to(w-e,old)
    assert np.min(norm(plane)[gain>0])>1e-6
    plane=transform(plane/np.maximum(norm(plane)[:,None],1e-12),swing(old,new))
    y=(b*b+length*length-c*c)/(2*length)
    z=b*c*np.sin(alpha)/length
    wrist=elbow+new*y[:,None]+plane*z[:,None]
    q=p.copy()
    q[:,1]=elbow
    q[:,2]=wrist
    q[gain==0]=p[gain==0]
    rr=r.copy()
    for i in range(3):
        rr[:,i]=swing(p[:,i+1]-p[:,i],q[:,i+1]-q[:,i])@r[:,i]
    rr[gain==0]=r[gain==0]
    assert np.array_equal(q[:,[0,3,4]],p[:,[0,3,4]]) and np.array_equal(rr[:,3],r[:,3])
    assert np.max(np.abs(bends(q)[:,1]-np.rad2deg(alpha)))<1e-5
    return q,rr

def versions(name,s):
    p=position(name,s)[0]
    r=rotations(name,s)
    ref=adapt(name,s,p,r)[0]['wrist']
    return dict(raw=(p,r),old=ref,**{str(a):straighten(name,s,ref,a) for a in levels})

def check(name,s,group):
    p,r=group['old']
    on=support(name,s)
    v0,rr0=bake(p,r,s)
    report={}
    for key,(q,rr) in group.items():
        assert np.array_equal(p[on],q[on]) and np.array_equal(r[on],rr[on])
        assert np.array_equal(q[:4],p[:4]) and np.array_equal(q[-4:],p[-4:])
        v,vr=bake(q,rr,s)
        assert np.max(norm(v[on]-v0[on]))<1e-10
        assert np.max(abs(vr[on]-rr0[on]))<1e-10
        toe_inc=norm((v[:,4]-v0[:,4])-(q[:,4]-p[:,4]))
        low=foot_low(v,vr)
        assert low.min()>-.005 and toe_inc.max()<5e-3
        a=impact(name,s,q,rr,p)
        tube_xyz,rest_local=tube(s,q,rr,rings)
        area=areas(tube_xyz)/areas(rest_local)
        lower=area[:,11:14]
        st,sr=tube(s,q,rr,soft)
        softened=areas(st)/areas(sr)
        assert st[...,2].min()>.001
        a['soft_min']=float(softened[:,10:].min())
        a['soft_max']=float(softened[:,10:].max())
        a['soft_bad']=int((softened[:,10:]<.5).sum())
        a['soft_key']=float(softened[89,10:].min()) if name==main else None
        a['lower_key']=float(area[89,10:].min()) if name==main else None

        k,_,_,_=np.unravel_index(lower.argmin(),lower.shape)
        dp=np.diff(q,axis=1)
        rate=angle(dp[:-1],dp[1:])
        a.update(added_bake_tip_mm=toe_inc.max()*1000,worst_bake_key=toe_inc.argmax()/4,
                 bend_rate_deg_tick=rate.max(),lower_min=lower.min(),lower_worst=k/4,
                 floor_after_bake_mm=low.min()*1000,
                 wrist_by_key=serial(bends(q)[::4,1]),max_vs_raw_mm=serial(norm(q-group['raw'][0]).max(0)*1000))
        report[key]=a
    return report

def pack(group):
    # Packed as 15 points/components + four 3x3 transforms.
    def flatten(x):
        return x.reshape(len(x),-1)
    p,r=group['old']
    return {k:np.round(np.column_stack([flatten(x[:,1:3]),flatten(y[:,:3])]),7).tolist()
            for k,(x,y) in group.items()} | {'common':np.round(np.column_stack([p[:,0],flatten(p[:,3:]),flatten(r[:,3])]),7).tolist()}

def build():
    info={'rest':{s:serial(origins(s)) for s in 'LR'},'rings':rings.tolist(),'wide':soft.tolist(),'balls':balls.tolist(),
          'claws':claws.tolist(),'clips':{}}
    stats={}
    for name in jumps:
        _,frames,_,yaw=clip(name)
        c=info['clips'][name]=dict(n=len(frames),yaw=serial(yaw),legs={},
            events={e['name']:round(e['t']*240) for e in book['clips'][name]['events']})
        for s in 'LR':
            group=versions(name,s)
            stats[name+s]=check(name,s,group)
            leg=c['legs'][s]=pack(group)
            leg['on']=support(name,s).astype(int).tolist()
    save('line.json',stats)
    for k in group:
        rows=[m[k] for m in stats.values()]
        worst=min((m[k]['lower_min'],n,m[k]['lower_worst']) for n,m in stats.items())
        print(k,'wrist/toe R',np.round(stats[main+'R'][k]['frame22']['angles'],1),
              'L',np.round(stats[main+'L'][k]['frame22']['angles'],1),
              'delta mm',np.max([a['max_delta_mm'] for a in rows],0).round(2),
              'wr_min',round(min(a['band_min'] for a in rows),3),'lower',worst,
              'slerp',round(max(a['added_bake_tip_mm'] for a in rows),3),
              'step',np.round(np.max([a['max_angle_step'] for a in rows],0),2))
    return info
if __name__=='__main__':build()
