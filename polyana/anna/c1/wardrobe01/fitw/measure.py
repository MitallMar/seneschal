from sections import sections
from meshio import mesh
import json,numpy as np
bones=np.array(json.load(open('base/data.json'))[0]['loc'][:3])-[0,0,500]
def sleeve(p,t,at,off):
    a,b=bones[at:at+2]
    n=(b-a)/np.linalg.norm(b-a)
    v=np.cross([0,1,0],n)
    v/=np.linalg.norm(v)
    y=np.cross(n,v)
    q=sections((p-(a+(b-a)*off))@np.stack([v,y,n]).T,t,0)
    q=q[np.linalg.norm(q,axis=1)<11.5]
    return np.ptp(q,axis=0)[:2].round(2)
for run in ['body','base','baked']:
    if run=='body':
        _,p,t=mesh('base_Tfront','b')
    else:
        _,p,t=mesh(run+'_Tfront','g')
        tab=np.load('bakedmap.npz' if run=='baked' else 'indices.npz')
        t=t[tab['group'][t[:,0]]==0]
    def width(h):
        q=sections(p,t,h)
        return np.ptp(q[abs(q[:,0])<17,0])
    low=min((width(h),h) for h in np.arange(109,123,.1))
    print(run,'waist',np.round(low,2),'at112.4',round(width(112.4),2),'arm',*[sleeve(p,t,a,v) for a,v in [(0,.6),(1,.02),(1,.48),(1,.86)]])
