"""Dry run of a 60 Hz bake on the four-link proxy, with local spherical interpolation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *
from scipy.spatial.transform import Slerp
from boundaries import jumps, legacy

def bake(p,r,s):
    # Shoulder translation and arm orientation are relative to the body frame.
    # Other joints are relative to their parent. No evaluation of an asset rig.
    steps=np.arange(len(p))
    keys=steps[::4]
    assert keys[-1]==steps[-1]
    result=np.empty_like(p)
    result[:,0]=np.array([np.interp(steps,keys,a) for a in p[keys,0].T]).T
    rotation=np.empty_like(r)
    for i in range(4):
        local=r[keys,i]
        if i:local=r[keys,i-1].transpose(0,2,1)@local
        track=Slerp(keys,Rotation.from_matrix(local))(steps).as_matrix()
        rotation[:,i]=rotation[:,i-1]@track if i else track
        result[:,i+1]=result[:,i]+rotation[:,i]@np.diff(origins(s),axis=0)[i]
    assert norm(result[keys]-p[keys]).max()<3e-6
    return result,rotation
def run(name,s):
    p=position(name,s)[0]
    r=rotations(name,s)
    ctrl,cr=bake(p,r,s)
    on=support(name,s)
    summary={}
    for strength in [.55,.83,1.0]:
        (q,qr)=adapt(name,s,p,r,strength)[0]['wrist']
        v,vr=bake(q,qr,s)
        assert norm(v[on]-ctrl[on]).max()<1e-12 and np.abs(vr[on]-cr[on]).max()<1e-12
        foot=world(name,v[:,3]-.061*vr[:,3,:,2])
        low=foot_low(v,vr)
        locks=[]
        for a,b in book['clips'][name]['contacts']['F'+s]:
            section=foot[round(a*240):round(b*240)+1]
            locks.append(norm(section-section[0]).max()*1e3)
        delta=norm((v-ctrl)-(q-p))*1000
        err=norm(v-q)*1000
        mask=norm(v-ctrl).max(1)>.000001
        k=np.argmax(delta[:,4])
        assert max(locks)<5 and np.abs(low[on]).max()<.005 and low.min()>-.005
        assert delta[:,4].max()<5 and mask.any()
        summary[str(strength)]=dict(max_increment_mm=serial(delta.max(0)),worst_frame=k/4,
            max_absolute_mm=serial(err.max(0)),base_mm=serial((norm(ctrl-p)*1e3).max(0)),
            support_drift_mm=max(locks),floor_mm=low.min()*1e3,air_min_mm=low[mask].min()*1e3,
            max_elbow_mm=norm(v[:,1]-ctrl[:,1]).max()*1000,
            residual_wrist_deg=bends(v)[:,1].max(),sample=serial(bends(v[89])) if name==main else None)
    return summary
if __name__=='__main__':
    details={}
    for group,names in [('jump',jumps),('legacy',legacy)]:
        check={}
        for name in sorted(names):
            for s in 'LR':check[name+s]=run(name,s)
        details[group]=check
        for strength in ['0.55','0.83','1.0']:
            rows=[(k,d[strength]) for k,d in check.items()]
            worst=max(rows,key=lambda a:a[1]['max_increment_mm'][4])
            def extreme(key,f=max):
                return round(f(d[key] for k,d in rows),3)
            print(group,strength,'drift',extreme('support_drift_mm'),'floor',extreme('floor_mm',min),
                  'inc mm',np.max([d['max_increment_mm'] for k,d in rows],0).round(3),worst[0],worst[1]['worst_frame'],
                  'tip abs',max(d['max_absolute_mm'][4] for k,d in rows),'elbow',extreme('max_elbow_mm'),
                  'wrist',extreme('residual_wrist_deg'))
    save('interpolation.json',details)
