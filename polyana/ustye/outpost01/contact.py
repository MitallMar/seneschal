"""Visual contact test on the evaluated geometry. Near and intersecting parts.
Edge rays and six axial test directions. Heuristic, not a structural proof."""
from erosion import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def inspect(data,epsilon=.046):
    verts=[];faces=[];groups=[];ids=[];offset=0
    for i,(g,k) in enumerate(data['keys']):
        if g[:2] in ('93','94','15','14','22') or k=='water':continue
        pos,tri,id0=[data[key+str(i)] for key in 'vfi']
        off=len(groups)
        count=id0.max()+1
        verts.append(pos);faces.append(tri+offset);offset+=len(pos);ids.append(id0+off)
        groups.extend([(g,k,j) for j in range(count)])
    a=np.concatenate(verts);f=np.concatenate(faces);idx=np.concatenate(ids)
    which=idx[f[:,0]]
    s=EmbreeScene();t=TriangleMesh(s,a,f)
    links=[]
    def test(o,d,limit,source):
        out=s.run(o,d,output=1)
        dest=which[out['primID']]
        hit=(dest!=source)&(out['tfar']<limit)&(out['primID']>=0)
        links.append(np.stack([source[hit],dest[hit]],axis=1))
    for j in range(3):
        d=np.zeros_like(a);d[:,j]=1
        for sign in [1,-1]:test(a+d*.00007*sign,d*sign,epsilon,idx)
    # Fetch contacts inside a solid by moving each ray into the shared edge very slightly.
    c=(a[f[:,0]]+a[f[:,1]]+a[f[:,2]])/3.
    for j in range(3):
        p=a[f[:,j]];delta=a[f[:,(j+1)%3]]-p
        dlength=np.linalg.norm(delta,axis=1)
        z=delta/np.maximum(dlength,.000001)[:,None]
        o=p+delta*.0008+(c-p)*.0001
        test(o,z,dlength*1.005,which)
    u,v=np.concatenate(links).T
    mat=coo_matrix((np.ones(len(u)),(u,v)),shape=(len(groups),len(groups)))
    n,label=connected_components(mat,directed=False)
    count=np.bincount(label);main=np.argmax(count)
    floating=[]
    order=np.argsort(idx);cuts=np.split(order,np.cumsum(np.bincount(idx))[:-1])
    for i in np.where(label!=main)[0]:
        g,k,j=groups[i]
        p=a[cuts[i]]
        floating.append(dict(group=g,k=k,index=int(j),component=int(label[i]),size=int(count[label[i]]),at=np.round(p.mean(0),3).tolist(),span=np.round(np.ptp(p,axis=0),3).tolist()))
    return floating,len(groups)
if __name__=='__main__':
    data=np.load(W/'build'/'raw.npz')
    out,n=inspect(data)
    from collections import Counter
    print(n,len(out),Counter(r['group'] for r in out))
    (W/'qa'/'contacts.json').write_text(json.dumps(out))
    for row in sorted(out,key=lambda r:-max(r['span']))[:28]:
        print(row['group'][:2],row['k'],row['index'],row['size'],np.round(row['at'],2),np.round(row['span'],2))
