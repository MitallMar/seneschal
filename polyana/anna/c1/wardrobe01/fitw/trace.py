import sys,json,numpy as np
from meshio import mesh
run=sys.argv[1]
_,p,t=mesh('base_Tfront','g')
d=np.load('indices.npz')
for k,i in [('coat_spec',0),('coat_belt',0),('hem_bags',0),('neck_coat',0),('coat_belt',5),('hem_bags',6)]:
    tri=t[d['group'][t[:,0]]==i]
    if k.startswith('hem') and i==0:
        _,g,_=mesh(run+'_Tfront','g')
        tri=tri[(g[tri,2].min(1)<112)&(abs(g[tri,0]).max(1)<30)]
    ids=[r[k][1+int(i>0 or k.startswith('neck'))] for r in json.load(open(run+'/contacts.json')).values() if k in r]
    if ids:
        q=p[tri[np.unique(np.concatenate(ids))]].mean(1)
        print(k,i,len(q),q.min(0).round(2),q.max(0).round(2))
