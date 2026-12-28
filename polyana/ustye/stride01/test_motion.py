"""Verify the imported pose, real contact surface, external route, phase drift and named transitions."""
from receive import *
import itertools
from scipy.spatial import cKDTree

def intervals(t,rows):
    return np.logical_or.reduce([(t>=lo-1e-6)&(t<=hi+1e-6) for lo,hi in rows]) if rows else np.zeros(len(t),bool)

def limits(x):
    return [float(x.min()),float(x.max())]

def peak(x):
    i=np.unravel_index(x.argmax(),x.shape)
    return [float(x[i]),*map(int,i)]

def ground(row,mat,local,path,vertices,r):
    n=len(mat)
    pins=list(r.feet)
    planted=np.stack([intervals(np.arange(n)/120.,row['contacts'][k]) for k in pins],axis=1)
    pts=[]
    for name in pins:
        j=r.j(name)
        axis=transform(local[:,j],np.array(r.feet[name]['local']))
        v=vertices[j]
        z=mat[:,j,2,:3]@v.T+mat[:,j,2,3,None]
        on=transform(mat[:,j],v[z.argmin(1)])
        pts.append(np.stack([axis,on],axis=1))
    # vertices of the lowest surface are selected independently of the markers
    pts=transform(path[:,None,None],np.stack(pts,1))*1000
    return planted,pts

def phases(mask,pts):
    rows=[]
    for j in range(8):
        for a,b in np.flatnonzero(np.diff(np.r_[False,mask[:,j],False])).reshape(-1,2):
            q=pts[a:b,j]
            h=abs(q[:,:,2])
            move=norm(q[:,:,:2]-q[:1,:,:2])
            rows.append(dict(leg=j,begin=int(a),end=int(b-1),height=peak(h),slip=peak(move)))
    return rows

def drift(rows):
    return {k:max((dict(v=r[k][0],leg=r['leg'],tick=r['begin']+r[k][1],surface=bool(r[k][2])) for r in rows),key=lambda d:d['v']) for k in ('height','slip')}

def check(key,work,base):
    rig=Rig(work,key)
    root=base/key
    route=read(root/'route.json')
    meta=route['clips']
    files=read(base/'qa/stage/plan.json')['models']
    assert files[key]['sha']==digest(root/(key+'.glb'))
    info,xyz,owner,poses=result(base/'qa',key)
    assert info['triangles']==len(rig.faces)
    assert set(poses)==set(meta)
    vtx={j:np.unique(xyz[owner==j],axis=0) for j in rig.verts}
    ve=max(max(cKDTree(v).query(rig.verts[j])[0].max(),cKDTree(rig.verts[j]).query(v)[0].max()) for j,v in vtx.items())
    assert ve<.000005,ve
    expected=np.load(root/'poses.npz')
    bad=[]
    support={}
    status={}
    history={}
    for name,(m,local,path) in poses.items():
        row=meta[name]
        ref=expected[name]
        spec=info['clips'][name]
        role=row['role']
        tracks=spec['tracks']
        assert len(tracks)==102 and all(len(times)==len(ref) and np.allclose(times,np.arange(len(ref))/30.,atol=.000001) for times in tracks.values())
        assert len(m)==(len(ref)-1)*4+1 and abs(spec['duration']-row['duration'])<1e-5
        a=np.array(row['root'])
        p=m4(turn(Z,np.rad2deg(a[:,3])),np.column_stack([a[:,1],-a[:,2],np.zeros(len(a))]))
        p[:,:3]*=rig.scale
        assert np.max(abs(p-path))<.000005
        err=norm(transform(m[::4],rig.head)-transform(ref,rig.head)).max()*1000.
        assert err<.04 and np.max(abs(m[::4]-ref))<.00002
        if row['source']:assert np.max(abs(ref-rig.old[name]))<1e-8
        mask,pts=ground(row,m,local,path,vtx,rig)
        support[role]=(mask,pts)
        span=phases(mask,pts)
        history[role]=span
        report=drift(span)
        low={}
        for j,v in vtx.items():
            z=m[:,j,2,:3]@v.T+m[:,j,2,3,None]
            ix=int(np.argmin(z)//len(v))
            low[j]=(float(z.min()*rig.scale*1000),ix)
        allowed=key=='K03' and role in ('Bury','Sink','Free','Strain')
        maul=rig.j('palm.R')
        low_id=min([j for j in low if not (allowed and j==maul)],key=low.get)
        report.update(axis_mm=float(err),min_feet=int(mask.sum(1).min()),samples=len(m),
                      floor=[*low[low_id],rig.names[low_id]],phases=len(span),hand_mm=low[maul][0],tracks=len(tracks))
        status[role]=report
        if min(mask.sum(1))<4 or max(report[x]['v'] for x in ('slip','height'))>4. or low[low_id][0]<-4:
            bad.append([role,report['slip'],report['height'],report['floor']])
    transitions=[]
    # Carry the previous end transformation once across every compatible boundary.
    for src,dst in itertools.product(poses,repeat=2):
        a,b=meta[src],meta[dst]
        if a['end']!=b['begin']:continue
        xa,aa,pa=poses[src]
        xb,ab,pb=poses[dst]
        jl=norm(aa[-1,:,:3,3]-ab[0,:,:3,3])*rig.scale*1000
        ang=np.rad2deg(2*np.arcsin(np.clip(np.linalg.norm(aa[-1,:,:3,:3]-ab[0,:,:3,:3],axis=(-1,-2))/np.sqrt(8),0.,1.)))
        vert=0.
        for j,v in vtx.items():
            dist=(xa[-1,j]-xb[0,j])
            vert=max(vert,float(norm(v@dist[:3,:3].T+dist[:3,3]).max())*1000.*rig.scale)
        u,x=support[a['role']]
        v,y=support[b['role']]
        T=pa[-1].copy()
        T[:3,:3]/=rig.scale
        T[:3,3]*=1000
        chain=phases(np.vstack([u,v]),np.vstack([x,transform(T,y)]))
        report=drift(chain)
        z=dict(a=a['role'],b=b['role'],mm=float(jl.max()),deg=float(ang.max()),surface=vert,drift=report['slip']['v'])
        transitions.append(z)
        if z['mm']>1. or z['deg']>.5 or vert>1. or z['drift']>4.:bad.append(z)
    total=sum(x['samples'] for x in status.values())
    stats=dict(source=digest(rig.path),glb=files[key]['sha'],triangles=len(rig.faces),vertices=len(xyz),clips=len(status),
               samples=total,seams=len(transitions),count_phases=sum(x['phases'] for x in status.values()),
               max_floor=max(-x['floor'][0] for x in status.values()),
               max_drift=max(x['drift'] for x in transitions),max_join_mm=max(x['surface'] for x in transitions),
               max_angle_deg=max(x['deg'] for x in transitions),max_key_error_mm=max(x['axis_mm'] for x in status.values()))
    write(root/'proof.json',dict(stats=stats,clips=status,joins=transitions,issues=bad))
    write(root/'phases.json',history)
    print(key,total,'samples',len(transitions),'seams',round(stats['max_drift'],3),'mm drift',len(bad),'issues',bad[:1],flush=True)
    return bad

if __name__=='__main__':
    work,base=map(Path,sys.argv[1:3])
    failures=[check(key,work,base) for key in sys.argv[3:] or KEYS]
    assert not any(failures)
