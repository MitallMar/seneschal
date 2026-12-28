"""Remove isolated incidentals after the contact test. Bake occlusion and illumination separately."""
from traverse import *
from contact import inspect
from finish import normalize
from look import party,tip
import hashlib
def clean(data,report):
    answers,n=inspect(data)
    removed=[]
    for i,(g,k) in enumerate(data['keys']):
        bad=[r for r in answers if r['group']==g and r['k']==k]
        if not bad:continue
        if g[:2] not in ('11','16','17','18','13','21','25','23','24') or (g[:2] not in ("23","24") and max(max(r['span']) for r in bad)>2.25):
            raise RuntimeError(('Unsupported element. Inspect.',bad[:3]))
        removed.extend(bad)
        j=str(i)
        ok=~np.isin(data['i'+j],[r['index'] for r in bad])
        f=data['f'+j]
        sel=ok[f[:,0]]
        data['f'+j]=(np.cumsum(ok)[f[sel]]-1).astype('i')
        for q in 'vci':data[q+j]=data[q+j][ok]
        data['i'+j]=np.unique(data['i'+j],return_inverse=True)[1].ravel().astype('i')
    print(n,'checked, omitted',len(removed),flush=True)
    report.update(screened=n,removed=removed)
    return data
def gather(data):
    coords=[];faces=[];off=0;counts=[]
    for i,(g,k) in enumerate(data['keys']):
        v,f=[data[key+str(i)] for key in 'vf']
        coords.append(v)
        if g[:2] not in ('93','94') and k!='water':faces.append(f+off)
        counts.append(len(v));off+=len(v)
    return np.concatenate(coords),np.concatenate(faces),np.cumsum(counts)
def render_bake(data,ns=18):
    a,f,ends=gather(data)
    s=EmbreeScene();t=TriangleMesh(s,a,f)
    normal=normalize(np.cross(a[f[:,1]]-a[f[:,0]],a[f[:,2]]-a[f[:,0]]))
    n=np.zeros_like(a)
    for j in range(3):np.add.at(n,f[:,j],normal)
    n=normalize(n)
    # Spherical Fibonacci directions, weighted by projected cosine at each vertex.
    o=a+n*.012
    occlusion=np.zeros(len(a),'f');ws=np.zeros_like(occlusion)
    for j in range(ns):
        z=2*(j+.5)/ns-1;y=(1-z*z)**.5
        u=np.array([np.cos(j*2.39996)*y,np.sin(j*2.39996)*y,z],'f')
        weight=(u*n).sum(1)
        mask=weight>0
        d=np.empty((int(mask.sum()),3),'f');d[:]=u
        hit=s.run(o[mask],d,query='DISTANCE')
        dist=np.clip(hit,0,9)
        occlusion[mask]+=weight[mask]*(.62*np.exp(-dist/.42)+.38*np.exp(-dist/3.15))
        ws[mask]+=weight[mask]
    ambient=np.clip(1.-occlusion/np.maximum(ws,.01),0.,1.)
    # Soft visibility to two cold skylights. Keep unsaturated for relighting.
    visibility=np.zeros(len(a),'f')
    for x,y,z,p in [(-6,13,16,.21),(-5,21,17,.24),(-9,17,13,.22),(8,27,15,.19),(5,5,11,.14)]:
        delta=np.array([x,y,z],'f')-o
        d=normalize(delta)
        mask=np.sum(d*n,axis=1)>.05
        hit=s.run(o[mask],d[mask],query='DISTANCE')
        visibility[mask]+=p*(hit>=np.linalg.norm(delta[mask],axis=1)-.05)
    for i,(g,k) in enumerate(data['keys']):
        lo=ends[i-1] if i>0 else 0
        hi=ends[i]
        aa=ambient[lo:hi].copy();vv=visibility[lo:hi].copy()
        ids=data['i'+str(i)]
        if g[:2] in ('93','94') or k=='water':
            aa[:]=1;vv[:]=.61
        elif k in ('ash','band','pave','step','voussoir','trim','grit','bronze','seal','dark','metal'):
            # Remove grainy directional bands on broad unmapped faces.
            aa=.72*aa+.28*(np.bincount(ids,weights=aa)/np.maximum(1,np.bincount(ids)))[ids]
            vv=.38*vv+.62*(np.bincount(ids,weights=vv)/np.maximum(1,np.bincount(ids)))[ids]
        data['a'+str(i)]=aa.astype('f')
        data['s'+str(i)]=vv.astype('f')
    print(len(a),'vertices AO',np.quantile(ambient,[.1,.5,.9]),flush=True)
if __name__=='__main__':
    report={}
    raw=W/'build'/('low.npz' if '--low' in sys.argv else 'refined.npz')
    data=clean(dict(np.load(raw)),report)
    report['raw']=hashlib.sha256(raw.read_bytes()).hexdigest()
    render_bake(data,12 if '--low' in sys.argv else 21)
    np.savez(W/'build'/('lite.npz' if '--low' in sys.argv else 'ready.npz'),**data)
    (W/'qa'/('lite-screen.json' if '--low' in sys.argv else 'screen.json')).write_text(json.dumps(report,indent=2))
