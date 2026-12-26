"""Only the original Godot frames are used for registration and surface measurements."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from wrist import *

def shot():
    # Film was downsampled to 1920x1080. The match used the right 960 px and y=116..999.
    n,frame,half,A=read(review/'match.json')[0]
    assert (frame,half)==(971,1) and n>100
    A=np.asarray(A)
    f=(frame-860-.31*60)*.24
    ids,_,base,yaw=clip(main)
    k=int(f*4)
    q=f*4-k
    def at(x):
        return x[k]*(1-q)+x[k+1]*q
    a,b=np.deg2rad([220,31])
    view=np.array([np.sin(a)*np.cos(b),np.sin(b),np.cos(a)*np.cos(b)])
    right=np.array([np.cos(a),0,-np.sin(a)])
    up=np.cross(view,right)
    def project(pts):
        cam=(pts-gd(at(base))-[0,.68,0])@np.stack([right,-up,view]).T
        cam[:,:2]=(cam[:,:2]*(888/2.45)+[0,441]-A[:,2])@np.linalg.inv(A[:,:2]).T
        return cam
    pos=weights@at(mat[ids])
    xy=project(pos)
    tri=xy[faces]
    lo,hi=tri[:,:,:2].min(1),tri[:,:,:2].max(1)
    def hit(x,y):
        mask=np.flatnonzero(((lo<=[x,y])&(hi>=[x,y])).all(axis=1))
        hits=[]
        for i in mask:
            z=tri[i]
            mat2=np.vstack([z[:,:2].T,np.ones(3)])
            if abs(np.linalg.det(mat2))<1e-10:continue
            u=np.linalg.solve(mat2,[x,y,1])
            if min(u)<0:continue
            hits.append((u@z[:,2],int(i),u))
        if not hits:return None
        depth,i,u=max(hits,key=lambda entry:entry[0])
        fractions=u@weights[faces[i],3::4]
        pt=u@pos[faces[i]]
        assert norm(project(pt[None])[0,:2]-[x,y])<1e-5
        return dict(xy=[x,y],triangle=i,vertices=faces[i].tolist(),bary=serial(u),
                    weights={names[j]:round(v,4) for j,v in enumerate(fractions) if v>.001},
                    xyz=serial(bl(pt-gd(at(base)))@turns(np.array([-at(yaw)]))[0].T))
    joints={s:serial(project(at(position(main,s)[1]))[:,:2]) for s in 'LR'}
    checks=[hit(x,y) for x,y in [(463,187),(475,207),(475,218),(465,226),(454,225),(473,245),
                                  (558,179),(567,195),(561,204),(557,215),(571,231)]]
    print('camera',round(f,3),joints)
    for r in checks:print(r and (r['xy'],r['weights']))
    assert all(checks)
    for i,r in enumerate(checks):
        assert all(w.endswith('R' if i<6 else 'L') for w in r['weights'])
    return dict(matches=n,frame=frame,phase=f,camera_deg=[round(220-np.rad2deg(at(yaw))-90,3),31],
                projected=joints,hits=checks)
def rule(s):
    # Independent replay of the controller around the selected shot. At these
    # specific keys the soft reach limit, lateral clamp and last reach are idle.
    records={}
    for frame in [0,22,23]:
        u,elbow,w,goal,tip=position(main,s)[0][frame*4]
        rel=goal-origins(s)[3]
        def fade(t):
            t=np.clip(t,0,1)
            return t*t*(3-2*t)
        swing=np.clip(rel[1],-.45,.45)*69
        lift=-np.clip(rel[2]/.24,0,1)*31
        withdraw=-20*fade((.05-rel[1])/.315)*fade(rel[2]/.12)
        pitch=swing+lift+withdraw
        line=goal-u
        assert pitch>-68 and rel[1]<.27 and abs(1.24*line[0])<.39
        y=Rotation.from_euler('y',-1.24*line[0])
        x=Rotation.from_euler('x',pitch,degrees=True)
        vec=np.diff(origins(s),axis=0)
        expected=(y*x).apply(vec[2])
        assert norm(line-expected)<norm(vec[:2]).sum()-.109
        error=norm(expected-(goal-w))*1000
        assert error<.001
        records[frame]=dict(swing=swing,lift=lift,withdraw=withdraw,pitch=pitch,error_mm=error)
    return records

def layers(s):
    # Ring IDs and bands refer to the unmodified imported vertices, before animation.
    idx=[names.index(i+s) for i in bones]
    wt=weights[:,3::4][:,idx]
    ring=np.rint(rest[:,1]*1000).astype(int)
    use=wt[:,2]>.0001
    rings=[]
    for z in np.unique(ring[use]):
        m=use&(ring==z)
        v=bl(rest[m])
        rings.append([int(z),int(m.sum()),serial(v.mean(0)),serial(np.ptp(v,axis=0)*.5),serial(wt[m,1:].mean(0))])
    f=faces[use[faces].any(axis=1)]
    def area(t):
        return norm(np.cross(t[...,1,:]-t[...,0,:],t[...,2,:]-t[...,0,:]))
    ref=area(rest[f])
    assert min(ref)>1e-8
    idx,inv=np.unique(f.reshape(-1),return_inverse=True)
    t=(weights[idx]@mat[clip(main)[0]])[:,inv.reshape(f.shape)]
    ratio=area(t)/ref
    bands={}
    for z in [93,119,145,163,178]:
        m=ring[f].min(1)==z
        b=ratio[:,m]
        k,j=np.unravel_index(b.argmin(),b.shape)
        bands[str(z)]=dict(count=int(m.sum()),neutral=serial(np.percentile(b[0],[0,10,50,90,100])),
            sample=serial(np.percentile(b[89],[0,10,50,90,100])),min_frame=k/4,min_area=float(b[k,j]),
            min_vertices=f[m][j].tolist(),below_half=int((b[89]<.5).sum()))
    return dict(rings=rings,bands=bands)

def scan(name,s):
    p,w,g,e=position(name,s)
    ids,fr,base,yaw=clip(name)
    mask=support(name,s)
    v=np.diff(p,axis=1)
    t=tilt(v)
    q=wrap(np.diff(t))
    score=np.minimum(-q[:,1],q[:,2])
    match=(v[:,2,1]<-.03)&~mask
    def windows(threshold):
        hot=(score>=threshold)&match
        runs=np.flatnonzero(np.diff(np.r_[False,hot,False])).reshape(-1,2)
        return [[a/4,(b-1)/4] for a,b in runs]
    summary={str(t):windows(t) for t in (60,65,70)}
    r,mirror,d=pole_check(p,s)
    length=norm(v)
    assert e.max()<1e-5 and g.max()<1e-5
    assert np.abs(length-norm(np.diff(origins(s),axis=0))).max()<1e-5
    item=dict(samples=len(p),windows=summary,join_mm=g.max()*1e3,marker_mm=e.max()*1e3)
    if match.any():
        i=np.argmax(np.where(match,score,-1000.))
        item.update(peak=score[i],frame=fr[i],inclination=serial(t[i]),distance_mm=serial(v[i,:,1]*1e3))
    if name.startswith('leap'):
        # Opposite pole is a deliberate negative control.
        err=norm(p[:,1]-r)
        opposite=norm(p[:,1]-mirror)
        item.update(pole_key_mm=err[::4].max()*1e3,pole_all_mm=err.max()*1e3,
                    opposite_min_mm=opposite.min()*1e3,pole_projection_min=d.min())
        assert err[::4].max()<1e-5 and err.max()<.002 and opposite.min()>.15
    if name==main:
        item['poses']={str(f):dict(inclination=serial(t[int(f*4)]),bend3d=serial(bends(p[int(f*4)])),
                forward_mm=serial(v[int(f*4),:,1]*1e3),contact=bool(mask[int(f*4)]))
                for f in [0,9,10,13,22.25,23,33,34,45]}
    return item

if __name__=="__main__":
    if (review/'match.json').exists():save('registration.json',shot())
    else:print('Optional private registration skipped')
    save('controller.json',{s:rule(s) for s in 'LR'})
    skin={s:layers(s) for s in 'LR'}
    print('R rings',skin['R']['rings'])
    print('R bands',skin['R']['bands'])
    save('skin.json',skin)
    report={k:{s:scan(k,s) for s in 'LR'} for k in meta['clips']}
    for t in ('60','65','70'):
        print(t,[n for n in protected['unchanged'] if any(report[n][s]['windows'][t] for s in 'LR')])
    for key in ['join_mm','marker_mm','pole_key_mm','pole_all_mm']:
        print(key,max(m.get(key,0) for c in report.values() for m in c.values()))
    save('scan.json',report)
