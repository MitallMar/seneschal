"""Evaluate skinned glTF frames, including quarter frames, on the exported topology."""
from pathlib import Path
import numpy as np
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as A
from audit import frames,locate,rig,case,dump

# Permitted construction joins only. No wing vs cover/body contact is allowed.
JOINS={}
for side in ['.L','.R']:
    def pair(a,b,radius,point):
        JOINS[(a if a=='Body' else a+side)+'/'+b+side]=(radius,point,side)
    pair('Body','Shoulder',29.,[47.,39.,80.])
    pair('Body','Hinge',38.,[20.,104.,116.])
    pair('Cover','Hinge',37.,[20.,118.,111.])
    pair('Shoulder','Cuff',35.,rig.ROOT)
    pair('Shoulder','Membrane',36.,rig.ROOT)
    pair('Cuff','Membrane',36.,rig.ROOT)

def inspect(root,folder,name,sub,out):
    start=time.monotonic()
    g,b,data=A.parts(folder)
    n=b['clips'][name]
    mats=frames(g,name,np.arange(n*sub+1)/(sub*60.))
    tree=A.Check(root,data)
    def pose(m):
        return {key:locate(val,m) for key,val in data.items()}
    # A deliberate fault in the same rig: force the left cover shut on an open wing.
    test=frames(g,'Unfurl',[0.,1.4])
    bad=test[1].copy()
    bad[g.names.index('Cover.L')]=test[0,g.names.index('Cover.L')]
    inj=tree.contacts(pose(bad))
    assert 'Cover.L/Membrane.L' in inj
    faults={};joins={k:[0,0.,0] for k in JOINS};cgal={};p0=pose(mats[0])
    low={'L':1.e9,'R':1.e9}
    for i,m in enumerate(mats):
        pp=pose(m)
        h=tree.tree.hits(np.vstack([pp[key] for key in tree.keys]))
        assert len(h)<len(tree.tree.rows)
        pairs=np.sort(tree.ids[h[:,:2].astype(int)],axis=1)
        body=m[g.names.index('Thorax')]
        for a,bp in np.unique(pairs,axis=0):
            key=tree.keys[a]+'/'+tree.keys[bp]
            q=h[(pairs[:,0]==a)&(pairs[:,1]==bp),4:]
            if key in JOINS:
                rad,pt,side=JOINS[key]
                centre=body[:3,:3]@(rig.reflect(side)@pt)+body[:3,3]
                err=np.linalg.norm(q-centre,axis=1)
                joins[key][0]+=1
                if err.max()>joins[key][1]:joins[key][1:]=[float(err.max()),i]
                q=q[err>rad]
            if len(q):faults.setdefault(key,[]).append([i,len(q),q.mean(0).round(3).tolist()])
        for side,sign in [('L',1),('R',-1)]:
            p=(pp['Membrane.'+side]-body[:3,3])@body[:3,:3]
            low[side]=min(low[side],float((p[:,0]*sign).min()))
        if i in {round(n*sub*j/8) for j in range(8)}:
            for tag in ['Body','Membrane.L','Membrane.R','Hinge.L','Hinge.R','Shoulder.L','Shoulder.R']:
                hits=case.intersections(pp[tag],data[tag][1])
                cgal.setdefault(tag,[]).append([i,len(hits)])
        if i%120==0:print(name,i,'/',len(mats),'faults',list(faults),'s',round(time.monotonic()-start,1),flush=True)
    tree.tree.close()
    loop=max(np.linalg.norm(pp[k]-p0[k],axis=1).max() for k in data)
    report=dict(sha=b['sha'],name=name,hz=sub*60,count=len(mats),joins=joins,faults=faults,axis=low,cgal=cgal,
        loop=float(loop),faultTest=inj['Cover.L/Membrane.L'],seconds=time.monotonic()-start)
    dump(out,report)
    print(name,'loop',loop,'faults',[(k,len(a),a[0],max(a,key=lambda z:z[1])) for k,a in faults.items()],
        'self',[(tag,max(s[1] for s in rows)) for tag,rows in cgal.items() if any(s[1] for s in rows)],flush=True)
    assert loop<.001 and min(low.values())>0 and not faults
    assert all(v[0]==len(mats) for v in joins.values()) and not any(s[1] for r in cgal.values() for s in r)

if __name__=='__main__':
    folder=Path(sys.argv[2])
    for name in sys.argv[4:]:
        inspect(Path(sys.argv[1]),folder,name,int(sys.argv[3]),folder/(name+sys.argv[3]+'.json'))
