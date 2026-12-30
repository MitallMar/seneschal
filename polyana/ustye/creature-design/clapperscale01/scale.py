"""Only read the library GLB. Coordinates below are millimetres, +Z points to the nose."""
from pathlib import Path
import numpy as np,sys,json,struct,hashlib
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
d=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(d).hexdigest()=='2987caff60bdb3942a4a996b988f7e258964b4bb807dd011a780e6f7f778da06'
s=struct.unpack_from('<I',d,12)[0]
g=json.loads(d[20:20+s])
def arr(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
 return np.frombuffer(d,{5126:'<f',5123:'<u2',5121:'u1'}[a['componentType']],offset=28+s+v.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*{'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]).reshape(a['count'],-1)
p=arr(0).astype(float)*1000
t=arr(6).reshape(-1,3)
pts,idx=np.unique(p,axis=0,return_inverse=True)
f=idx.flatten()[t];r=f.ravel();b=np.roll(f,-1,1).ravel()
num,l=connected_components(coo_matrix((np.ones(len(r)),(r,b)),shape=(len(pts),)*2),directed=False)
q=l[f[:,0]]
bones=[g['nodes'][i]['name'] for i in g['skins'][0]['joints']]
labels=np.array(bones)[arr(4)[np.arange(len(p)),arr(5).argmax(axis=1)]]
def group(i):return p[np.unique(t[q==i])]

import cv2 as cv
from scipy.spatial.transform import Rotation
out=Path(sys.argv[2])
def world(i):
    n=g['nodes'][i]
    tr=np.eye(4)
    tr[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]))
    tr[:3,3]=n.get('translation',[0,0,0])
    parent=next((k for k,a in enumerate(g['nodes'])if i in a.get('children',[])),None)
    return world(parent)@tr if parent!=None else tr
def pivot(name):return world(g['skins'][0]['joints'][bones.index(name)])[:3,3]*1000
assert num==67
tail=[i for i in range(num) if group(i)[:,2].min()<-500]
whiskers=[i for i in range(num) if group(i)[:,2].max()>332 and len(group(i))==28]
assert len(whiskers)==6 and len(tail)==1
assert all(x.startswith('tail')or x=='hips' for x in set(labels[t[q==tail[0]].ravel()]))
meat=~np.isin(q,whiskers+tail)
body=p[np.unique(t[meat])]
nose=body[:,2].max()
base=-body[:,2].min()
root=pivot('tail0')
assert abs(root[2]+269)<.01 and abs(p[:,2].max()-353)<.01 and abs(base-301)<.01
# Cross-check against a second boundary: where the caudal surface leaves the coat.
width,height,length=np.ptp(body,axis=0)
circle=cv.minEnclosingCircle(body[:,:2].astype('f'))
joints={k:round(float(nose-pivot(k)[2]),2) for k in ('paw.L1','paw.R1','paw.L2','paw.R2')}
assert max(joints[k] for k in ('paw.L1','paw.R1'))<280<min(joints[k] for k in ('paw.L2','paw.R2'))
info={k:round(float(v),3) for k,v in dict(length=length,width=width,height=height,nose_to_tail_joint=nose-root[2],with_tail=np.ptp(p[:,2]),straight_cylinder=circle[1]*2).items()}
info.update(paw_joints=joints,excluded=dict(tail=tail,whiskers=whiskers))
def reach(n,d,fold=180):
    radius=286
    pos=radius*np.array([np.cos(np.pi/5),np.sin(np.pi/5)])
    to=np.array([n+d,220])
    arm=np.linalg.norm(to-pos)+fold
    return [round(arm,2),round(2*(radius+arm),2)]
info['examples']={str(n):[reach(n,280),reach(n,length+50)]for n in (400,600)}
k=200/length
info['target_mm']={'length':200,'width':round(width*k,1),'height':round(height*k,1),'gape':round(400*k,1),'radius':round(286*k,1),'bend':60}
info['target_spans_mm']={str(n):[round(float(k*reach(n/k,x,60/k)[1]),2)for x in [280,length+50]]for n in [150,200]}
print(info)
(out/'sizes.json').write_text(json.dumps(info,indent=2))
# Orthographic outline of the triangle union, without changing the model.
def outline(mask,what):
    v=np.column_stack([nose-p[:,2],p[:,0] if what=='top' else -p[:,1]])
    grid=np.zeros((808,2120),np.uint8)
    factor=2
    for tri in np.rint(v[t[mask]]*factor+[50,640 if what=='side' else 400]).astype('int32'):
        cv.fillConvexPoly(grid,tri,255)
    paths,_=cv.findContours(grid,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
    data=''
    for contour in paths:
        pts=(cv.approxPolyDP(contour,1.3,True).reshape(-1,2)-[50,640 if what=='side' else 400])/factor
        data+='M'+' '.join('%g,%g'%tuple(a)for a in pts)+'Z'
    return data
html=Path(__file__).with_name('index.html').read_text('utf8')
for key,mask,what in [('TOP',meat,'top'),('SIDE',meat,'side'),('TAIL',np.isin(q,tail),'side'),('WHISK',np.isin(q,whiskers),'side')]:
    html=html.replace('@@'+key+'@@',outline(mask,what))
html=html.replace('@@LENGTH@@',str(length))
(out/'index.html').write_text(html,encoding='utf8')
