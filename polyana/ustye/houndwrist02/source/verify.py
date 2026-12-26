"""Only the targeted clip is sampled. Read the actual imported Godot data."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
home=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(home.parent/'HoundWrist01/source'))
sys.path.insert(0,str(home/'source'))
from wrist import *
from ground import analyze
from line import versions
extra='--clear' in sys.argv
folder='clear' if extra else 'pair'
name='Clear' if extra else 'Hound'
prefix='clear_' if extra else ''
pair=home/'50-trials'/folder
A=read_skin(pair/'Original')
B=read_skin(pair/name)
for tag,row in zip(('Original',name),(A,B)):
    assert np.array_equal(np.fromfile(pair/tag/'indices.bin','<i4').reshape(-1,3),faces)
    assert np.array_equal(rest,row[3]) and np.array_equal(weights,row[4])
    assert row[0]['clips']=={main:[0,181]}
    analyze(pair/tag,book)
assert np.array_equal(A[1],mat[clip(main)[0]]) and np.array_equal(A[2],marker[clip(main)[0]])
for tag,key in [('Original','control'),(name,'sha256')]:
    raw=(home/'40-stage/Stand/Hound'/(tag+'.glb')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==read(home/'review'/(prefix+'protection.json'))[key]
assert np.array_equal(A[1][[0,-1]],B[1][[0,-1]])
w=weights[:,3::4]
graph=coo_matrix((np.ones(faces.size),(faces.ravel(),np.roll(faces,1,1).ravel())),shape=(len(rest),)*2)
_,label=connected_components(graph,directed=False)
body=np.flatnonzero(np.bincount(label)==1053)
assert len(body)==1 and (w[label==body[0],names.index('Chest')]>.8).any()
group={'body':faces[label[faces[:,0]]==body[0]].tolist()}
def area(x):
    return norm(np.cross(x[...,1,:]-x[...,0,:],x[...,2,:]-x[...,0,:]))
metrics={}
for s in 'LR':
    ids=[names.index(i+s) for i in bones]
    group_w=w[:,ids].sum(1)
    local=rest[:,1]
    elbow=(group_w>.8)&(local>=.395)&(local<=.51)
    arm=(group_w>.8)&(local<=.3961)
    group['elbow'+s]=faces[elbow[faces].all(1)].tolist()
    group['fore'+s]=faces[arm[faces].all(1)].tolist()
    assert len(group['elbow'+s])>150 and len(group['fore'+s])>300
    origin=gd(origins(s))
    def path(row):
        m=row[1].reshape(-1,32,4,3)
        return np.stack([np.r_[v0,1.]@m[:,ids[min(i,3)]] for i,v0 in enumerate(origin)],1)
    p,q=path(A),path(B)
    delta=norm(q-p)*1000
    on=support(main,s)
    assert np.max(delta[on])<.001 and np.max(delta[::4,3:])<.01 and np.max(delta[:,3:])<1.0
    _,_,base,yaw=clip(main)
    target,r=versions(main,s)['12']
    if extra:
        from build import clearance
        target,r=clearance(target,r,s)
    local=transform(bl(q)-base[:,None],turns(-yaw))
    offset=norm(local-target)*1000
    assert offset[::4].max()<.01 and abs(bends(q[89])[1]-12.)<.1
    sole=(np.abs(rest[:,1])<.00008)&(w[:,ids[3]]>.9999)
    assert sole.sum()>50
    v=weights[sole]@B[1]
    slip=0.
    for a,b in book['clips'][main]['contacts']['F'+s]:
        run=v[round(a*240):round(b*240)+1]
        slip=max(slip,float(norm(run-run[0]).max()*1e3))
    assert slip<5
    info=dict(angle_a=serial(bends(p[89])),angle_b=serial(bends(q[89])),sole_vertices=int(sole.sum()),slip_mm=slip,
        top_tip_mm=delta[:,4].max(),key_tip_mm=delta[::4,4].max(),max_delta_mm=serial(delta.max(0)),
        max_goal_error_key_mm=offset[::4].max(),max_goal_error_mm=offset.max())
    f=faces[(w[faces,ids[2]]>.0001).any(1)]
    rings=np.rint(rest[f,1].min(1)*1000)
    idx,inv=np.unique(f.reshape(-1),return_inverse=True)
    for model,row in zip(('Original',name),(A,B)):
        tri=(weights[idx]@row[1])[:,inv.reshape(f.shape)]
        ratio=area(tri)/area(rest[f])
        info[model]={}
        for z in [93,119,145,163,178]:
            part=ratio[:,rings==z]
            assert part.shape==(181,52)
            k,j=np.unravel_index(part.argmin(),part.shape)
            info[model][z]=[float(part[89].min()),float(part.min()),k/4,float(part.max())]
    metrics[s]=info
    print(s,info['angle_b'],'Δ key / subframe mm',info['key_tip_mm'],info['top_tip_mm'],'slip',slip)
for j,n in enumerate(names):
    if n[:-1] in bones and n[-1] in 'LR':continue
    assert np.array_equal(A[1][:,4*j:4*j+4],B[1][:,4*j:4*j+4]),n
assert np.array_equal(A[2][:,2:],B[2][:,2:])
info={'joints':metrics,'anchors_mm':serial(norm(A[2]-B[2]).max(0)*1000)}
(home/'review'/(prefix+'skin.json')).write_text(json.dumps(info,indent=2))
(home/'review'/(prefix+'regions.json')).write_text(json.dumps(group,separators=(',',':')))
print('PASS', {k:len(v) for k,v in group.items()})
