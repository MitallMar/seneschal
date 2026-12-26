"""Compare both freshly imported skins and scan all 33 actions, both front paws."""
import sys,json,hashlib,math
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
home=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(home.parents[1]/'qa/HoundWrist01/source'),str(home/'source')]
from wrist import *
from line import versions,jumps
from build import clearance
from trial import world
trials=home/'50-trials'
out=home/'review'
def dump(n,obj):
    (out/n).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
A=read_skin(trials/'Original')
initial='--initial' in sys.argv
trial='Hound' if initial else 'Hound02'
track='trackcheck' if initial else 'tracks02'
B=read_skin(trials/trial)
for tag,row in zip(('Original','Hound'),(A,B)):
    assert np.array_equal(np.fromfile(trials/track/(tag+'.bin'),'<i4').reshape(-1,3),faces)
    assert np.array_equal(rest,row[3]) and np.array_equal(weights,row[4])
    assert row[0]['clips']==meta['clips'] and row[0]['samples']==6725
    assert len(row[0]['joins'])==457 and read(trials/(tag if tag=='Original' else trial)/'ground.json')['passed']
assert np.array_equal(mat,A[1]) and np.array_equal(marker,A[2])
assert np.array_equal(A[2][:,2:],B[2][:,2:])
assert len(read(trials/track/'audit.json')['differences'])==48
for j,n in enumerate(names):
    if n[:-1] in bones and n[-1] in 'LR':continue
    assert np.array_equal(A[1][:,4*j:4*j+4],B[1][:,4*j:4*j+4]),n
w=weights[:,3::4]
graph=coo_matrix((np.ones(faces.size),(faces.ravel(),np.roll(faces,1,1).ravel())),shape=(len(rest),)*2)
_,label=connected_components(graph,directed=False)
body=np.flatnonzero(np.bincount(label)==1053)
assert len(body)==1 and (w[label==body[0],names.index('Chest')]>.8).any()
group={'body':faces[label[faces[:,0]]==body[0]].tolist()}
def area(x):
    return norm(np.cross(x[...,1,:]-x[...,0,:],x[...,2,:]-x[...,0,:]))
def durations(mask):
    spans=np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)
    return [[a/4.,(b-1)/4.] for a,b in spans]
def arm(s):
    ids=[names.index(i+s) for i in bones]
    group_w=w[:,ids].sum(1)
    local=rest[:,1]
    elbow=(group_w>.8)&(local>=.395)&(local<=.51)
    arm=(group_w>.8)&(local<=.3961)
    group['elbow'+s]=faces[elbow[faces].all(1)].tolist()
    group['fore'+s]=faces[arm[faces].all(1)].tolist()
    origin=gd(origins(s))
    f=faces[(w[faces,ids[2]]>.0001).any(1)]
    rings=np.rint(rest[f,1].min(1)*1000)
    idx,inv=np.unique(f.reshape(-1),return_inverse=True)
    def path(row):
        m=row[1].reshape(-1,32,4,3)
        return np.stack([np.r_[v0,1.]@m[:,ids[min(i,3)]] for i,v0 in enumerate(origin)],1)
    def ratios(row):
        return np.concatenate([area((weights[idx]@ms)[:,inv.reshape(f.shape)])/area(rest[f])
            for ms in np.array_split(row[1],32)])
    return ids,path(A),path(B),rings,ratios(A),ratios(B)
def scan(name,s,p,ratio,rings):
    time,fr,base,yaw=clip(name)
    local=transform(bl(p)-base[:,None],turns(-yaw))
    v=np.diff(local,axis=1)
    changes=wrap(np.diff(tilt(v)))
    three=bends(p)
    free=~support(name,s)
    sign=np.minimum(-changes[:,1],changes[:,2])
    score=np.minimum.reduce([sign,three[:,1],three[:,2]])
    mask=(v[:,2,1]<-.03)&free
    stat={}
    for z in [93,119,145,163,178]:
        a=ratio[:,rings==z]
        assert a.shape==(len(p),52)
        k,j=np.unravel_index(a.argmin(),a.shape)
        stat[z]={'min':float(a.min()),'max':float(a.max()),'frame':k/4,'under_half':int((a[k]<.5).sum()),
            'worst_count':int((a<.5).sum(1).max()),'p10_min':float(np.percentile(a,10,axis=1).min())}
    bands=ratio[:,np.isin(rings,[145,163,178])]
    folds=(bands<.5).sum(1)
    lower=ratio[:,rings==93]
    select=np.argmax(np.where(mask,score,-1.)) if mask.any() else bands.min(1).argmin()
    events={str(t):durations(mask&(score>=t)) for t in (55,60,65,70)}
    k=int(select)
    return dict(score=round(float(score[k]),3) if mask.any() else None,frame=k/4,
        angle=serial(three[k,1:]),back_mm=round(1000*float(-v[k,2,1]),2),contact=bool(not free[k]),
        double=events,bands=stat,compressed=int(folds[k]),double_count=int((mask&(score>=60)).sum()),
        pinch=durations(folds>=6),base_pinch=durations((lower<.5).sum(1)>=6),
        deepest=int(bands.min(1).argmin())/4,max_bend=serial(three.max(0)))
def main_scan():
    report={k:{} for k in meta['clips']}
    for s in 'LR':
        ids,x,y,rings,aa,bb=arm(s)
        sole=(np.abs(rest[:,1])<.00008)&(w[:,ids[3]]>.9999)
        assert sole.sum()==104
        for name in meta['clips']:
            t,fr,base,yaw=clip(name)
            p=x[t];q=y[t]
            info=report[name][s]={'before':scan(name,s,p,aa[t],rings),'after':scan(name,s,q,bb[t],rings)}
            if name not in jumps:
                assert np.array_equal(A[1][t],B[1][t]) and info['before']==info['after']
                continue
            assert np.array_equal(A[1][t][[0,-1]],B[1][t][[0,-1]])
            delta=norm(q-p)*1000
            assert delta[support(name,s)].max()<.001 and delta[::4,3:].max()<.01
            model=versions(name,s)['12']
            target=clearance(*model,s,name)[0]
            key_error=(norm(q-world(name,target))*1000)[::4].max()
            assert key_error<.01
            power=weights[sole]@B[1][t]
            slip=0.
            for a,b in book['clips'][name]['contacts']['F'+s]:
                seg=power[round(a*240):round(b*240)+1]
                slip=max(slip,float(norm(seg-seg[0]).max()*1e3))
            apex=round(240*next(e['t'] for e in book['clips'][name]['events'] if e['name']=='apex'))
            assert slip<5 and abs(bends(q[apex])[1]-12)<.2 and delta[:,4].max()<5
            info['transfer']=dict(apex=apex/4,original=serial(bends(p[apex])),current=serial(bends(q[apex])),
                slip_mm=slip,delta_mm=serial(delta.max(0)),key_error_mm=key_error,tip_key_mm=delta[::4,4].max())
    dump('survey.json' if initial else 'survey02.json',report)
    dump('regions.json',group)
    for name in report:
        def line(s):
            m=report[name][s]['after']
            f=m['bands']
            score=m['score']
            return '%3s@%5.2f %2d %2d %2d %2d'%('-' if score is None else round(score),m['frame'],m['double_count'],
                round(f[163]['min']*100),f[163]['worst_count'],round(f[93]['min']*100))
        print('%-14s'%name,line('L'),line('R'))
    for tag in ('before','after'):
        print(tag,{t:[n for n,sides in report.items() if any(d[tag]['double'][str(t)] for d in sides.values())] for t in [60,65,70]})
if __name__=='__main__':main_scan()
