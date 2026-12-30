"""Verify the frozen animation channels, body contacts and tip trajectory in the exported GLB."""
from pathlib import Path
import numpy as np,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from strike import A,GLB,read,sha,dump,SOURCE,JOINTS,check_delta
from motioncheck import JOINS
from motion import reflect

def verify(src,out,lib):
    ref=GLB(src/'Trident15.glb')
    file=out/'Trident16.glb'
    g=GLB(file);b=read(out/'model.json')
    assert b['sha']==sha(file) and sha(src/'Trident15.glb')==SOURCE==b['source']
    report=dict(sha=b['sha'],changed=check_delta(ref,g),all=0,poses=0,joins={},selfCheck={})
    assert len(g.names)==130 and b['rawTip']==25091 and b['beat']==6
    xyz,j,w,f=g.geometry()
    assert len(xyz)==199487 and len(f)==332588
    start=first=0
    pieces={}
    for name,(n,l) in b['parts'].items():
        key=name.replace('Inside','')
        pieces.setdefault(key,[]).append((slice(start,start+n),f[first:first+l]))
        first+=l;start+=n
    data={}
    for key,sub in pieces.items():
        a,z=sub[0][0].start,sub[-1][0].stop
        p,ids,inv=np.unique(xyz[a:z]*1000,axis=0,return_index=True,return_inverse=True)
        assert np.array_equal(j[a:z][ids[inv]],j[a:z]) and np.allclose(w[a:z][ids[inv]],w[a:z])
        faces=inv[np.concatenate([faces for sl,faces in sub])-a]
        data[key]=(p.copy(),faces,j[a:z][ids],w[a:z][ids])
        if key=='Body':assert inv[b['rawTip']]==b['point']
    for name,length in b['clips'].items():
        clock=np.arange(length*4+1)/240.
        new=A.frames(g,name,clock);old=A.frames(ref,name,clock)
        report['all']+=len(clock)
        if name!='Dive':
            assert np.array_equal(old,new)
            continue
        fixed=np.array([k not in JOINTS+['Sting'] for k in g.names])
        assert np.array_equal(old[:,fixed],new[:,fixed])
        unchanged=(clock<=32/60.)|(clock>=76/60.)|((clock>=55/60.)&(clock<=56/60.))
        assert np.max(abs(old[unchanged]-new[unchanged]))<.0001
    assert report['all']==1427
    tree=A.Check(lib,data)
    def pose(m):
        return {key:A.locate(val,m) for key,val in data.items()}
    at=224
    target=np.array(b['target'])
    tip=b['point']
    injected=new[at].copy()
    injected[7,1,3]+=75
    bad=tree.contacts(pose(injected))
    assert bad['Body/Body'][0]>0
    report['injected']=bad['Body/Body'][0]
    def tip_at(m):
        return m[:,7,:3,:3]@(xyz[b['rawTip']]*1000)+m[:,7,:3,3]
    path=tip_at(new);base=tip_at(old)
    assert np.linalg.norm(path[at]-target)<.001 and np.argmin(path[:,1])==at
    # Compare in the torso frame, removing the large forward speed and body pitch.
    local=np.einsum('tji,tj->ti',new[:,1,:3,:3],path-new[:,1,:3,3])
    report.update(tipMM=float(np.linalg.norm(path[at]-target)),
                  priorClearanceMM=float(path[at-1,1]-target[1]),afterClearanceMM=float(path[at+1,1]-target[1]),
                  peakDiffMM=float(np.linalg.norm(path-base,axis=1).max()),
                  strikeMM=(local[at]-local[49*4]).tolist(),returnMM=(local[61*4]-local[at]).tolist())
    print('motion',report,flush=True)
    # The static mesh is identical. A fully weighted section of the sting must
    # retain its length through the entire motion, including fractional frames.
    p,tri,jj,ww=data['Body']
    rigid=(jj[:,0]==7)&(ww[:,0]==1.)
    span=np.linalg.norm(p[rigid]-p[tip],axis=1)
    report['rigidPoints']=int(rigid.sum())
    worst=0.;surfaceGap=1.e6
    tests={128,156,176,188,192,196,200,204,208,212,218,224,228,232,240,244,248,260,288,304}
    for k in range(32*4,76*4+1):
        m=new[k]
        pts=pose(m);q=pts['Body']
        worst=max(worst,float(np.max(abs(np.linalg.norm(q[rigid]-q[tip],axis=1)-span))))
        assert np.linalg.norm(q[tip]-path[k])<.0001
        for mesh,vertices in pts.items():
            clearance=vertices[:,1]-target[1]
            assert clearance.min()>-.001,(k,mesh,clearance.min())
            if k!=at:surfaceGap=min(surfaceGap,float(clearance.min()))
        hits=tree.tree.hits(np.vstack([pts[key] for key in tree.keys]))
        assert len(hits)<len(tree.tree.rows)
        pairs=np.sort(tree.ids[hits[:,:2].astype(int)],axis=1)
        for a,z in np.unique(pairs,axis=0):
            key=tree.keys[a]+'/'+tree.keys[z]
            locations=hits[(pairs[:,0]==a)&(pairs[:,1]==z),4:]
            assert key in JOINS,(k/4,key,len(locations),locations[0])
            radius,point,side=JOINS[key]
            centre=m[1,:3,:3]@(reflect(side)@point)+m[1,:3,3]
            assert np.max(np.linalg.norm(locations-centre,axis=1))<=radius,(k,key)
            report['joins'][key]=report['joins'].get(key,0)+1
        if k in tests:
            self_hits=A.case.intersections(q,tri)
            report['selfCheck'][str(k/4)]=len(self_hits)
            assert not len(self_hits),(k,len(self_hits))
        report['poses']+=1
        if k%40==0:print('checked',k/4,flush=True)
    tree.tree.close()
    assert set(report['joins'])==set(JOINS) and all(v==177 for v in report['joins'].values())
    assert worst<.0001 and surfaceGap>.001
    report.update(needleErrorMM=worst,otherGapMM=surfaceGap)
    dump(out/'motion.json',report)
    print('PASS',report['poses'],len(tests),worst,surfaceGap)
if __name__=='__main__':verify(*map(Path,sys.argv[1:]))
