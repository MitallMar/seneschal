from pathlib import Path
import numpy as np,json
from scipy.spatial import cKDTree
from meshio import mesh
from PIL import Image
d=np.load('indices.npz')
r,p,t=mesh('CutW2_Tfront','g')
br,bp,bt=mesh('baked_Tfront','g')
dist,i=cKDTree(p).query(bp)
j=d['ix'][i]
def order(t):
    u=t[np.arange(len(t))[:,None],(np.argmin(t,axis=1)[:,None]+np.arange(3))%3]
    return u[np.lexsort(u.T)]
assert np.array_equal(order(d['ix'][t]),order(j[bt])) and len(set(j))==17255
np.savez('bakedmap.npz',ix=j,group=d['group'][i],ref=br,tri=bt,original=r[i])
for run in ['base','CutW2']:
    _,g,f=mesh(run+'_Tfront','g')
    np.savez(run+'.npz',p=g.astype(float)*10,f=f.astype(int),protected=np.isin(d['group'],[1,2,3,4]))
runs=['base','CutW2','baked']
rows=[json.load(open(run+'/data.json')) for run in runs]
assert all(len(x)==301 for x in rows)
for pack in zip(*rows):
    for run,row in zip(runs,pack):
        assert row['form']==[1,0] and row['active']==[0,0,10000,10000] and row['hair']==5
        assert row['actual']==[[0,0,-1,-1]]*2 and np.allclose(row['loc'],row['follow'],rtol=0,atol=.0001)
        assert all(row[k]==pack[0][k] for k in row if k not in ('tailor','curves','bust'))
        with Image.open(Path(run,row['name']+'.png')) as im:
            assert im.size==(1014,550)
            im.load()
frames=['Tfront']+[f'{k}{n:03d}' for k,N in [('walk',45),('run',53)] for n in range(N)]
errors=[]
for name in frames:
    for suffix in 'bf':
        files=[Path('Copy/Saved/ChinQA',run+'_'+name+suffix+'.bin') for run in runs]
        assert files[0].read_bytes()==files[1].read_bytes()==files[2].read_bytes()
    _,g,_=mesh('CutW2_'+name,'g')
    _,h,_=mesh('baked_'+name,'g')
    errors.append(np.linalg.norm(g[i]-h,axis=1)*10)
print('BAKED vs CutW2 mm',np.percentile(errors,[50,95,100]))
assert np.max(errors)<.25
a=np.load('neutral.npz')
def compact(v,ids,N):
    ix=np.zeros(N,int)
    ix[ids]=np.arange(len(ids))
    assert np.array_equal(ids[ix],np.arange(N))
    assert np.max(np.linalg.norm(v[ix][ids]-v,axis=1))<.001
    return v[ix]
points=compact(bp,j,17255)
scene={k:points[s:e]*[1,-1,1] for k,s,e in zip(d['keys'],d['slices'],d['slices'][1:])}
b,B,tf=mesh('baked_Tfront','b')
dist,v=cKDTree(b).query(a['Body']*[1,-1,1])
assert dist.max()<.001 and len(set(v))==30455
scene['Body']=B[v]*[1,-1,1]
np.savez('scene.npz',**scene)
np.save('posed.npy',points)

# Record tiny triangles separately. The angle calculation requires positive area.
for run in ['base','CutW2','baked']:
    _,g,f=mesh(run+'_Tfront','g')
    v=g[f].astype(float)*10
    area=np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)*.5
    print(run,'small triangles',np.where(area<.01)[0],area[area<.01])
    if run=='base':keep=area>=.01
    if run=='CutW2':keep &= area>=.01
for run in ['base','CutW2']:
    a=np.load(run+'.npz')
    np.savez(run+'q.npz',p=a['p'],f=a['f'][keep],protected=a['protected'])
