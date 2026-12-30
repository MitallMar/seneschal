"""Light geometry audit independent of the contour projection in the film."""
import sys,json
import numpy as np
from pathlib import Path
from collections import Counter
from section import Section,slice_mesh
src,anim,out=map(Path,sys.argv[-3:])
s=Section(src,anim,out)
a=np.load(anim/'Readback.npz')
rest=json.loads((out/'Faces.json').read_text('utf8'))
chest=a['rat'][:,a['limbs'].tolist().index('Thorax'),0]
for k,xyz in s.coords.items():
    pairs=Counter((i,j)for f in rest[k][0]for i,j in zip(f,f[1:]+f[:1]))
    assert all(n==1 and pairs[(j,i)]==1 for (i,j),n in pairs.items()),k
    assert np.isfinite(xyz).all() and len(xyz)==330
    if len(k)>1:continue
    u=xyz.reshape(330,33,32,3)
    tangent=np.gradient(u.mean(2),axis=1)
    orient=(tangent*np.cross(u[:,:,0]-u[:,:,16],u[:,:,8]-u[:,:,24])).sum(-1)
    assert (orient>0).all(),k
    assert np.linalg.norm(np.diff(u,axis=0),axis=-1).max()<1.1
    if k in 'AE':
        r=np.linalg.norm(xyz-chest[:,None,:],axis=-1).min(axis=1)
        print(k,'nearest vertex cm',r[125:231].min(),r[125:231].max())
        assert np.all((r[125:231]>3.48)&(r[125:231]<3.56))
    print(k,'tested',orient.size,'sections')
def check_cross(i):
    section=[]
    for k in ['A','E','Mouse']:
        paths=slice_mesh(s.coords[k][i],s.x[i]+.00003,s.faces[k])
        section.append(np.vstack([v for v,_ in paths]))
    x,y,torso=section
    return x[:,1].min()-y[:,1].max(),torso[:,2].min()
hold=np.array([check_cross(i) for i in range(125,176)])
print('clear opening below chest cm',hold[:,0].min(),hold[:,0].max())
print('chest underside cm',hold[0,1],hold[-1,1])
assert hold[:,0].min()>2 and hold[:,0].max()<3
assert hold[-1,1]-hold[0,1]>3
print('mesh audit passed')
