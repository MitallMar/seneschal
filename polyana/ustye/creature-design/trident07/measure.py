"""Independent distance and deformation measurements on the exported skin."""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import sys,time,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as A
from audit import frames,locate,rig,case,dump
from vanes import MIRROR

def solid(x,f):
    return case.check(case.mf.Manifold(case.mf.Mesh64(np.ascontiguousarray(x,dtype=float),np.ascontiguousarray(f,dtype=np.uint64))))

def gaps(folder,nstep):
    start=time.monotonic()
    g,b,data=A.parts(folder)
    out={}
    tags=['Cover.L','Cover.R','Membrane.L','Membrane.R']
    fixed={name:solid(data[name][0],data[name][1]) for name in tags[:2]}
    pairs=[('Cover.L','Cover.R')]+[('Body',key) for key in tags]+[('Cover'+side,'Membrane'+side) for side in ['.L','.R']]
    for name in ['Unfurl','Guard']:
        # In Guard the covers and both wings are closed. Repeat on the moving body.
        timeids=np.arange(0,b['clips'][name]+1,nstep)
        for i,m in zip(timeids,frames(g,name,timeids/60.)):
            solids={}
            for key in ['Body',*tags]:
                x,f,j,w=data[key]
                if key in fixed:
                    assert j[:,0].min()==j[:,0].max() and np.min(w[:,0])==1
                    solids[key]=fixed[key].transform(m[j[0,0],:3])
                else:
                    solids[key]=solid(locate(data[key],m),f)
            for x,y in pairs:
                d=solids[x].min_gap(solids[y],24.)
                key=x+'/'+y
                if d<out.get(key,[25])[0]:out[key]=[float(d),name,int(i)]
                assert d>.05,(d,name,i,key)
            if i%30==0:print(name,i,'seconds',round(time.monotonic()-start,1),flush=True)
    print(out,flush=True)
    dump(folder/('gaps'+str(nstep)+'.json'),dict(sha=b['sha'],step=nstep,pairs=out))

def metrics(root,folder):
    g,b,data=A.parts(folder)
    f=rig.v.Fan(root/'source')
    un=frames(g,'Unfurl',np.arange(217)/60.)
    report={'sha':b['sha'],'wing':{},'symmetry':{}}
    # Check the matching attributes on both sides, including orientation.
    def attrs(tag):
        node=next(q for q in g.nodes if 'mesh' in q and q['name']==tag)
        a=g.doc['meshes'][node['mesh']]['primitives'][0]
        return {key:g.array(i) for key,i in a['attributes'].items()},g.array(a['indices']).reshape(-1,3)
    r=rig.Rig(root/'source')
    for tag in ['Cover','CoverInside','Shoulder','Cuff','Hinge','Membrane']:
        a,ia=attrs(tag+'.L');d,id=attrs(tag+'.R')
        assert np.array_equal(ia[:,::-1],id)
        for key in a:
            y=a[key]
            if key in ('POSITION','NORMAL'):y=y@MIRROR
            if key=='TANGENT':y=y*[-1.,1.,1.,-1.]
            if key=='JOINTS_0':y=r.sides[y]
            assert np.array_equal(y,d[key]),(tag,key)
        report['symmetry'][tag]=len(ia)
    body=data['Body']
    p,tri,j,w=body
    dist,idx=cKDTree(p).query(p@MIRROR)
    same=dist<.0001
    wt=np.zeros((len(p),len(g.names)),dtype=np.float32)
    for k in range(4):wt[np.arange(len(p)),j[:,k]]+=w[:,k]
    report['seam']=dict(matched=int(same.sum()),total=len(p),peakWeight=float(np.max(abs(wt[same]-wt[idx[same]][:,r.sides]))),
       maxNearestMM=float(dist.max()))
    report['transitions']={}
    for name,n in b['clips'].items():
        m=frames(g,name,[0,n/60.])
        report['transitions'][name]=float(np.max(abs(m-un[0])))
    # At every key compare geometry in the thorax frame to separate voluntary
    # whole-body motion and real movement of a wing.
    for side in ['.L','.R']:
        key='Membrane'+side
        a,tri=attrs(key)
        j=a['JOINTS_0'].astype(int);w=a['WEIGHTS_0'].astype(float);x=a['POSITION'].astype(float)*1000
        n=f.n
        assert np.max(abs(a['TEXCOORD_0']-f.uv))<1.e-6
        upper=tri[(tri<n).all(1)]
        edges=np.unique(np.sort(upper[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),axis=0)
        def edge(p):return np.linalg.norm(p[edges[:,1]]-p[edges[:,0]],axis=1)
        def local(m):
            base=m[g.names.index('Thorax')]
            return (A.skin_subset(x,j,w,m)-base[:3,3])@base[:3,:3]
        bind=edge((x[:n]+x[n:])*.5)
        lengths=[];strains=[];thick=[];err=[];anatomy=[]
        for i,m in enumerate(un):
            u=local(m)
            mid=(u[:n]+u[n:])*.5
            lengths.append([np.linalg.norm(np.diff(np.vstack([r.p[r.map['Wing'+side]],mid[f.keep//65==row]]),axis=0),axis=1).sum() for row in [16,48,80]])
            strains.append(np.percentile(edge(mid)/bind,[0,1,50,99,100]))
            thick.append(np.min(np.linalg.norm(u[:n]-u[n:],axis=1)))
            if i%3==0 and side=='.L':
                delta=np.linalg.norm(mid-f.reference[i//3],axis=1)
                err.append([delta.mean(),np.percentile(delta,95),delta.max()])
        q=dict(minLength=np.min(lengths,axis=0).tolist(),maxLength=np.max(lengths,axis=0).tolist(),
            strainMin=np.min(strains,axis=0).tolist(),strainMax=np.max(strains,axis=0).tolist(),
            minLayerDistance=float(min(thick)),strokeMM=float(np.max(np.linalg.norm(local(un[82])-local(un[0]),axis=1))))
        if err:q['referenceMM']=np.max(err,axis=0).tolist()
        inactive=frames(g,'Left' if side=='.R' else 'Right',np.arange(217)/60.)
        hold=local(inactive[0])
        q['oppositeDrift']=max(float(np.max(np.linalg.norm(local(m)-hold,axis=1))) for m in inactive)
        report['wing'][key]=q
    print(json.dumps(report,indent=2))
    dump(folder/'measures.json',report)

if __name__=='__main__':
    if sys.argv[1]=='gaps':gaps(Path(sys.argv[2]),int(sys.argv[3]))
    else:metrics(Path(sys.argv[2]),Path(sys.argv[3]))
