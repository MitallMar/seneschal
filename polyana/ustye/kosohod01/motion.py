"""Game-surface acceptance at 120 Hz. All distances in mm unless labelled."""
from core import *
import sys
from scipy.spatial import cKDTree,ConvexHull
from check_grip import measure

def flags(cfg,clip,t):
    g=np.ones(len(t),bool)
    if clip.endswith('Sidestep'):
        g=((t+cfg['phase_offset']+.000001)%1)<=.600002
    elif clip.endswith('Brake') and cfg['brake_air']:
        lo,hi=cfg['brake_air']
        g=~((t>lo+1.e-6)&(t<hi-1.e-6))
    elif clip.endswith('Ambush'):
        lo,hi=cfg['ambush_air_seconds']
        g=~((t*1.9>lo+1.e-6)&(t*1.9<hi-1.e-6))
    return g

def test_support(names,vs,owner,cl,label,feet,scale):
    n=len(cl['path'])
    sample=np.arange(n)
    minimum=np.full(n,np.inf)
    phases=[]
    on=np.zeros(n,int)
    for j in np.unique(owner):
        tag=names[j]
        local=np.unique(vs[owner==j],axis=0)
        rot,off=cl['D'][:,j],cl['P'][:,j]
        z=rot[:,2]@local.T+off[:,2,None]
        minimum=np.minimum(minimum,z.min(1))
        if tag not in feet:continue
        pin=feet[tag]
        mask=flags(pin,label,sample/(n-1))
        on+=mask
        axis=cl['B'][:,j]+mv(cl['R'][:,j],np.array(pin['local'])*1000)
        contact=mv(rot,local[z.argmin(1)])+off
        world=np.stack([axis,contact],axis=1)+cl['path'][:,None,:]
        count=3 if label.endswith('Sidestep') else 1
        series=np.concatenate([world+i*cl['path'][-1] for i in range(count)])*scale
        planted=np.tile(mask,count)
        changes=np.flatnonzero(np.diff(np.r_[False,planted,False]))
        for start,end in changes.reshape(-1,2):
            row=series[start:end]
            entry=dict(bone=tag,start=int(start),end=int(end-1))
            for k,what in enumerate(['axis','surface']):
                delta=norm(row[:,k,:2]-row[0,k,:2])
                height=np.abs(row[:,k,2])
                entry[what]=dict(drift=float(delta.max()),height=float(height.max()),
                         worst_drift=int((start+delta.argmax())%n),worst_height=int((start+height.argmax())%n))
            phases.append(entry)
    assert on.min()>=4 and len(feet)==8
    results=dict(min_feet=int(on.min()),samples=n,min_z=float(minimum.min()*scale),min_tick=int(minimum.argmin()))
    for key in ['axis','surface']:
        for metric in ['height','drift']:
            worst=max(phases,key=lambda p:p[key][metric])
            results[key+'_'+metric]=worst[key][metric]
            results[key+'_'+metric+'_at']=[worst['bone'],worst[key]['worst_'+metric]]
            assert worst[key][metric]<4
    assert results['min_z']>=-4
    return results,phases

def points(cl,i,v,f):
    return mv(cl['D'][i,f],v)+cl['P'][i,f]

def seams(clips,scale,v,f):
    step,stop,act=[next(a for a in clips if a.endswith(k)) for k in ('Sidestep','Brake',('Sweep','Snatch'))]
    rows=[]
    for src,dst in [(step,step),(step,stop),(stop,act)]:
        a,b=clips[src],clips[dst]
        pos=norm(a['B'][-1]-b['B'][0]).max()*scale
        rot=np.rad2deg(2*np.arcsin(np.clip(np.linalg.norm(a['R'][-1]-b['R'][0],axis=(1,2))/np.sqrt(8),0.,1.))).max()
        skin=norm(points(a,-1,v,f)-points(b,0,v,f)).max()*scale
        rows.append(dict(src=src,dst=dst,pos=float(pos),deg=float(rot),surf=float(skin)))
        assert pos<=1. and rot<=.5 and skin<=1.,rows[-1]
    return rows

def compare_glb(gold,new):
    a,x=decode(gold)
    b,y=decode(new)
    assert a['nodes']==b['nodes'] and a['scenes']==b['scenes']
    skin=a['skins'][0]
    assert skin['joints']==b['skins'][0]['joints']
    def equal(i,j):
        assert buf(a,x,i).tobytes()==buf(b,y,j).tobytes()
    equal(skin['inverseBindMatrices'],b['skins'][0]['inverseBindMatrices'])
    assert len(a['animations'])==len(b['animations'])
    n=0
    for p,q in zip(a['animations'],b['animations']):
        assert p['name']==q['name'] and p['channels']==q['channels'] and len(p['channels'])==102
        for old,test in zip(p['samplers'],q['samplers']):
            assert old.get('interpolation','LINEAR')==test.get('interpolation','LINEAR')
            equal(old['input'],test['input'])
            equal(old['output'],test['output'])
            n+=a['accessors'][old['input']]['count']
    return n

def footprint(clip,nameidx,key,scale,pts,owner,out):
    palm=pts[owner==nameidx]
    assert key=='K01' and len(clip['P'])==229
    # Match the vignette: lower palm and teeth, 20 cm high, then a 23 cm radius around the projected hull.
    origin=np.array([-265,-677,115])
    local=np.unique(palm,axis=0)
    assert norm(local-origin).min()<.001
    low=[]
    cloud=[]
    for k in range(229):
        v=pose(clip,k,local,nameidx)@ROT.T*(scale*.001)
        tip=pose(clip,k,origin,nameidx)@ROT.T*(scale*.001)
        below=v[v[:,1]<=.20][:,[0,2]]
        hull=[]
        if len(below)>=3:
            hull=below[ConvexHull(below).vertices].tolist()
            if 132<=k<=180:cloud.extend(dict(t=k/120,x=x,z=z) for x,z in hull)
        low.append(dict(sec=k/120,tip=tip.tolist(),bottom=float(v[:,1].min()),hull=hull))
    q=np.array([[p['x'],p['z']] for p in cloud])
    shape=ConvexHull(q)
    hand=q[shape.vertices]
    def distance(xz):
        th=np.radians(-17.)
        p=xz@np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]])
        e=np.roll(hand,-1,axis=0)-hand
        link=np.clip(((p-hand)*e).sum(1)/(e*e).sum(1),0.,1.)
        seg=norm(p-hand-link[:,None]*e).min()
        within=(shape.equations[:,:2]@p+shape.equations[:,2]<=0).all()
        return float((-seg if within else seg)-.23)
    margins=[distance(np.array(xz)) for xz in [(.05,1.25),(-.61,2.52),(1.62,.92)]]
    assert margins[0]<0 and min(margins[1:])>0
    a=np.linspace(0,np.pi*2,192,endpoint=False)
    ring=(hand[:,None,:]+.23*np.column_stack((np.cos(a),np.sin(a)))).reshape(-1,2)
    boundary=ring[ConvexHull(ring).vertices]
    write(out/'outline.json',boundary.tolist())
    write(out/'sweep.json',cloud)
    write(out/'arc.json',low)
    return dict(n=len(cloud),min_y_m=min(t['bottom'] for t in low),margins_m=margins,area_m2=float(ConvexHull(boundary).volume),
                times=[dict(t=low[i]['sec'],tip=low[i]['tip']) for i in [0,108,168,228]])

def test(work,folder,tag,base):
    out=folder/tag
    out.mkdir(exist_ok=True)
    key=tag[:3]
    scale=SCALE[key]
    donor=source(work,key)
    new=folder/'stage'/(tag+'.glb')
    n=compare_glb(donor,new)
    parents,orig,idx,ref=arrays(work/'reference',key)
    names,vs,owner,clips=arrays(folder,tag)
    assert names==parents
    raw=read(folder/'measured.json')[tag]
    before=read(work/'reference/measured.json')[key]
    assert before['clips']==raw['clips']
    m=np.load(base/'cage.npz')
    meta=read(base/'parts.json')
    assert raw['triangles']==len(m['f']) and names==meta['names']
    dev=[]
    for j in np.unique(owner):
        a,b=m['v'][m['owner']==j],vs[owner==j]
        dev.append(max(cKDTree(a).query(b)[0].max(),cKDTree(b).query(a)[0].max()))
    err=max(dev)
    assert err<.001,err
    result=dict(key=key,digest=digest(new),source=digest(donor),triangles=len(m['f']),vertices=len(vs),skin_error_mm=float(err),
                channels=len(clips)*102,source_keys=n,imported_keys=sum(sum(len(x) for x in d['tracks'].values()) for d in raw['clips'].values()),
                parent_scale=scale,seams=seams(clips,scale,vs,owner),clips={})
    phases={}
    feet=read(source(work,key,'feet'))
    for label,cl in clips.items():
        assert all(np.array_equal(cl[f],ref[label][f]) for f in cl),label
        assert len(raw['clips'][label]['tracks'])==102
        stats,history=test_support(names,vs,owner,cl,label,feet,scale)
        if label.endswith('Ambush'):
            stats['arc']=footprint(cl,names.index('palm.R'),key,scale,vs,owner,out)
            for k,when in [(0,36),(84,132)]:
                q=points(cl,k,vs,owner)
                assert max(norm(points(cl,i,vs,owner)-q).max()*scale for i in range(k+1,when+1))<.001
        phases[label]=history
        result['clips'][label]=stats
    if key=='F03':
        result['grip']=measure(work,folder,tag,base,out)
        assert not result['grip']['hits'] and max(abs(x-8) for x in result['grip']['gap_mm'])<.001
    result['phases']=sum(map(len,phases.values()))
    write(out/'history.json',phases)
    write(out/'report.json',result)
    print(tag,result['skin_error_mm'],result['phases'],max(row['surf'] for row in result['seams']),
        [(k,round(v['min_z'],4),round(v['surface_drift'],4)) for k,v in result['clips'].items()])

if __name__=='__main__':
    work,folder,base=map(Path,sys.argv[1:4])
    for tag in sys.argv[4:]:test(work,folder,tag,base/tag[:3])
