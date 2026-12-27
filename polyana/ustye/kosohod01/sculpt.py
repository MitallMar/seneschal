"""Nested triangular subdivision in parameter space. Common vertices across all UV seams."""
import sys
from mineral import *
from scipy.spatial import cKDTree

def divide(v,f,n,uv,direction):
    links=np.stack([f,np.roll(f,-1,axis=1)],axis=-1)
    ids=np.sort(links.reshape(-1,2))
    link,idx=np.unique(ids[:,0]*len(v)+ids[:,1],return_inverse=True)
    mid=(v[link//len(v)]+v[link%len(v)])*.5
    i,j,k=f.T
    a,b,c=idx.reshape(-1,3).T+len(v)
    faces=np.vstack([np.column_stack(q) for q in [(i,a,c),(a,j,b),(b,k,c),(a,b,c)]])
    def split(t):
        ab=(t+np.roll(t,-1,axis=1))*.5
        i,j,k=t.transpose(1,0,2)
        a,b,c=ab.transpose(1,0,2)
        return np.vstack([np.stack(q,axis=1) for q in [(i,a,c),(a,j,b),(b,k,c),(a,b,c)]])
    field=(direction[link//len(v)]+direction[link%len(v)])*.5
    return np.vstack([v,mid]),faces,split(n),split(uv),np.vstack([direction,field])

def unit_faces(v,f):
    return unit(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]))

def mean_normal(v,f):
    p=v[f]
    n=unit_faces(v,f)
    grads=np.zeros_like(v)
    altitude=np.full(len(v),np.inf)
    for i in range(3):
        a,b=p[:,(i+1)%3]-p[:,i],p[:,(i+2)%3]-p[:,i]
        angle=np.arccos(np.clip((unit(a)*unit(b)).sum(-1),-1,1))
        np.add.at(grads,f[:,i],n*angle[:,None])
        np.minimum.at(altitude,f[:,i],np.minimum(norm(a),norm(b)))
    return unit(grads),altitude

def sculpt(base):
    key=base.name
    with np.load(base/'cage.npz') as data:m=dict(data)
    meta=read(base/'parts.json')
    axes,orig=local_fields(meta['parts'],m['v'])
    info=[]
    idx=off=0
    fields={}
    max_delta=0.
    for j,p in enumerate(meta['parts']):
        begin=p['point']
        sel=slice(p['start'],p['start']+p['faces'])
        v=m['v'][begin:begin+p['count']]
        f=m['f'][sel]-begin
        n=m['n'][sel]
        uv=m['uv'][sel]
        mat=p['mat']
        level=5 if mat=='slate' else 4 if mat in ('stem','hook','ivory','spade','finger','plate','stone','scute','calcite') else 3
        if mat in ('hide','eye','glint','iris','pupil','lip','lid','dark','smallTooth','bite','bite2'):level=2
        direction=m['avg'][begin:begin+p['count']]
        for _ in range(level):v,f,n,uv,direction=divide(v,f,n,uv,direction)
        normal,edges=mean_normal(v,f)
        # Interpolate the cage direction through each rock face. A discontinuous
        # direction field would fold the first fine row beside a sharp edge.
        direction=unit(direction)
        layers=np.column_stack(relief(key,p,v,axes[j],orig[j]))
        h=layers.sum(-1)
        if p['name'].startswith('Pick.'):
            layers*=ramp(12,68,v[:,2])[:,None]
        # Keep the protected outline and the seating land at each jaw.
        if mat in ('hook','ivory','spade','finger','claw'):
            layers[:p['count']]*=.0
        def displace():
            return v+direction*layers.sum(-1)[:,None]
        delta=displace()
        before=unit_faces(v,f)
        # A local safety falloff must reach beyond a single row. Shrinking just
        # the offending triangle moves the fold to its next neighbour.
        for iteration in range(16):
            dot=(before*unit_faces(delta,f)).sum(-1)
            bad=dot<.51
            if not bad.any():break
            radius=44. if mat=='slate' else 17. if mat not in ('bite','bite2','claw','smallTooth') else 5.
            select=np.unique(f[bad])
            distance=cKDTree(v[select]).query(v,distance_upper_bound=radius)[0]
            layers*=(.55+.45*ramp(.0,radius,distance))[:,None]
            delta=displace()
        assert dot.min()>=.5,(p['name'],dot.min())
        # Preserve authored splits. Transfer just the change in surface direction.
        new,_=mean_normal(delta,f)
        n=unit(n)
        nd=unit(n+(new-normal)[f])
        max_delta=max(max_delta,float(abs(layers.sum(-1)).max()))
        for label,value in dict(v=delta.astype('f'),f=(f+off).astype('i'),uv=uv,n=nd.astype('f'),
                                base=v.astype('f'),axis=direction.astype('f'),offset=layers.astype('f'),
                                owner=np.full(len(v),m['owner'][begin],'i'),part=np.full(len(f),j,'i')).items():
            fields.setdefault(label,[]).append(value)
        info.append(dict(p,point=off,start=idx,count=len(v),faces=len(f),level=level,min_dot=float(dot.min())))
        off+=len(v)
        idx+=len(f)
    np.savez(base/'master.npz',**{k:np.concatenate(q) for k,q in fields.items()})
    write(base/'master.json',dict(meta,parts=info))
    print(key,'dense',off,idx,'max relief',round(max_delta,2),'mm',flush=True)

if __name__=='__main__':
    for folder in sys.argv[1:]:sculpt(Path(folder))
