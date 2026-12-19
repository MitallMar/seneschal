from meshio import mesh
import numpy as np
from pathlib import Path
import sys
def sections(p,t,h):
    a=p[t]
    a=a[(a[:,:,2].min(1)<=h)&(a[:,:,2].max(1)>h)]
    b=np.roll(a,1,1)
    f=(a[:,:,2]>h)!=(b[:,:,2]>h)
    a,b=a[f],b[f]
    return a+(b-a)*((h-a[:,2])/(b[:,2]-a[:,2]))[:,None]
def report(g,t,b,bt):
    for h in range(104,150,2):
        def torso(q):
            q=q[abs(q[:,0])<min(21,16.5+max(0,h-127)*.37)]
            return [np.ptp(q[:,0]), q[:,1].min(),q[:,1].max()]
        c=sections(g,t,h)
        p=sections(b,bt,h)
        print(h,*np.round([*torso(p),*torso(c),*np.subtract(torso(c),torso(p))],2))
if __name__=="__main__":
    d=np.load('indices.npz')
    run=sys.argv[1]
    _,g,t=mesh(run+'_Tfront','g')
    _,b,bt=mesh(run+'_Tfront','b')
    if run=='v10':
        from pathlib import Path
        import os
        os.chdir('../Anna_Ribs01')
        _,b,bt=mesh('active_Wfront','b')
    report(g,t[d['group'][t[:,0]]==0],b,bt)
