"""Check imported skin against the motion sidecar, including inter-frame samples.

Each vertex's coordinate is a sum of the joint matrices times weighted rest
coordinates. Reduce these dense columns by using skin-local blocks in NumPy.
The input is the Godot runtime data written by QA/poses.gd, not a Blender bake.
"""
from pathlib import Path
import os,json,sys
os.environ["OPENBLAS_NUM_THREADS"]="2"
os.environ["MKL_NUM_THREADS"]="2"
import numpy as np
FEET=["FL","FR","HL","HR"]

def read_skin(run):
    meta=json.loads((run/"binds.json").read_text())
    raw=(run/"binds.bin").read_bytes()
    samples=meta['samples']
    n=sum(meta['skins'])
    matrices=np.frombuffer(raw,'<f4',samples*n*12,meta['first']).reshape(samples,n,4,3)
    pivots=np.frombuffer(raw,'<f4',samples*7*3,meta['anchors']).reshape(samples,7,3)
    if not np.isfinite(matrices).all() or not np.isfinite(pivots).all():
        raise ValueError("Invalid pose")
    pos=[]
    basis=[]
    for part in meta['parts']:
        v,w=part['vertices'],part['weights']
        a=part['offset']
        p=np.frombuffer(raw,'<f4',3*v,a).reshape(v,3)
        b=np.frombuffer(raw,'<i4',v*w,a+12*v).reshape(v,w)
        weights=np.frombuffer(raw,'<f4',v*w,a+12*v+4*v*w).reshape(v,w)
        err=np.abs(weights.sum(1)-1.)
        assert err.max()<.00015 and weights.min()>=0 and b.min()>=0 and b.max()<meta['skins'][part['skin']]
        # Keep imported quantisation, including small errors in sums.
        bind=np.zeros((v,n,4),np.float32)
        h=np.column_stack((p,np.ones(v,np.float32)))
        indices=np.arange(v)
        for k in range(w):
            bind[indices,b[:,k]+sum(meta['skins'][:part["skin"]])]+=weights[:,k,None]*h
        pos.append(p)
        basis.append(bind.reshape(v,-1))
    return meta,matrices.reshape(samples,n*4,3),pivots,np.concatenate(pos),np.concatenate(basis)

def analyze(run,book):
    m,mat,markers,rest,basis=read_skin(run)
    output={"samples":len(mat),"hz":m["hz"],"vertices":len(rest),"joins":m["joins"],"data":{}}
    print(run.name,len(mat),"poses",len(rest),"verts","extents",np.round(np.ptp(rest,axis=0),4))
    # Global low point of every mesh, vertex and tick, including non-paw surfaces.
    low=np.empty(len(mat),np.float32)
    for i in range(0,len(mat),128):
        low[i:i+128]=(mat[i:i+128,:,1]@basis.T).min(1)
    groups=[]
    for leg in FEET:
        c=np.array(book['paw_rest'][leg])
        subset=(np.linalg.norm(rest-c,axis=-1)<.215)&(rest[:,1]<.107*abs(c[2]/.438))
        assert subset.sum()>3,"Empty paw"
        y=mat[:,:,1]@basis[subset].T
        groups.append(y.min(1))
    feet_min=np.column_stack(groups)
    hz=m["hz"]
    step=round(hz/book['fps'])
    valid=True
    for name,(offset,n) in m["clips"].items():
        clip=book["clips"][name]
        section=slice(offset,offset+n)
        got=markers[section]
        intended=np.stack([np.asarray(clip['paws'][x])[:,1:] for x in FEET]+[np.asarray(clip[x])[:,1:] for x in ["fang","fangR"]],1)
        errors=np.linalg.norm(got[::step,:6,:]-intended,axis=-1)
        d={"peak_import_mm":float(errors.max()*1000),"min_y_mm":float(low[section].min()*1000),
           "worst_tick":float(low[section].argmin()/step),"lock_mm":0.,"support_gap_mm":0.,"feet":{}}
        for j,leg in enumerate(FEET):
            lock=gap=0.
            length=0
            for t,u in clip["contacts"][leg]:
                a,b=round(t*hz),round(u*hz)+1
                foot=got[a:b,j]
                length+=len(foot)
                lock=max(lock,float(np.linalg.norm(foot-foot[:1],axis=1).max()*1000))
                gap=max(gap,float(np.abs(feet_min[section][a:b,j]).max()*1000))
            d["feet"][leg]=[length,lock,gap]
            d["lock_mm"]=max(lock,d["lock_mm"])
            d["support_gap_mm"]=max(gap,d["support_gap_mm"])
        output["data"][name]=d
        print("%-10s import %.3f lock %.3f minY %.3f @ %.2f gap %.3f mm"%(name,d["peak_import_mm"],d["lock_mm"],d["min_y_mm"],d["worst_tick"],d["support_gap_mm"]))
        if d["peak_import_mm"]>1 or d["lock_mm"]>5 or d["min_y_mm"]< -5 or d["support_gap_mm"]>5:
            valid=False
    for a,b,gap,angle,bone in m['joins']:
        if gap>1 or angle>.5:
            print("join",a,b,gap,angle,bone)
            valid=False
    output['passed']=valid
    (run/'ground.json').write_text(json.dumps(output,indent=2))
    if not valid:raise SystemExit(1)

if __name__=="__main__":
    analyze(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig")))
