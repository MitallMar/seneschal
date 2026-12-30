"""Sample the actual three exported clips with subframes. Keep constructive joins local."""
import sys,time,json
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import motion as M
from motion import A
from motioncheck import JOINS

def inspect(root,folder,name):
    start=time.monotonic()
    g,b,data=A.parts(folder)
    n=b['clips'][name]
    mats=A.frames(g,name,np.arange(n*4+1)/240.)
    tree=A.Check(root,data)
    def pose(m):
        return {key:A.locate(val,m) for key,val in data.items()}
    a,z=A.frames(g,'Takeoff',[0,M.LIFT/60])
    bad=z.copy();j=g.names.index('Cover.L')
    bad[j]=z[1]@M.inverse(a[1])@a[j]
    inj=tree.contacts(pose(bad))
    assert 'Cover.L/Membrane.L' in inj
    faults={};joins={k:[0,0.,0] for k in JOINS};cgal={}
    pp0=pose(mats[0]);target=np.array(b['target'])
    p,f,j,w=data['Body']
    support=[np.where((p[:,0]*s>80)&(p[:,1]<-148)&zone)[0] for s in [1,-1] for zone in
              [p[:,2]>35,(p[:,2]<35)&(p[:,2]>-154),p[:,2]<-154]]
    feet=np.array([ids[p[ids,1].argmin()] for ids in support])
    tracks=[];ground=[];targetMin=[];chord=[]
    for i,m in enumerate(mats):
        pp=pose(m);body=m[1]
        z=pp['Body']
        low=min(float(q[:,1].min()) for q in pp.values())
        ground.append(low)
        tracks.append(z[feet])
        h=tree.tree.hits(np.vstack([pp[key] for key in tree.keys]))
        assert len(h)<len(tree.tree.rows)
        pairs=np.sort(tree.ids[h[:,:2].astype(int)],axis=1)
        for a,bp in np.unique(pairs,axis=0):
            key=tree.keys[a]+'/'+tree.keys[bp]
            q=h[(pairs[:,0]==a)&(pairs[:,1]==bp),4:]
            if key in JOINS:
                rad,pt,side=JOINS[key]
                centre=body[:3,:3]@(M.reflect(side)@pt)+body[:3,3]
                err=np.linalg.norm(q-centre,axis=1)
                joins[key][0]+=1
                if err.max()>joins[key][1]:joins[key][1:]=[float(err.max()),i/4]
                q=q[err>rad]
            if len(q):faults.setdefault(key,[]).append([i/4,len(q),q.mean(0).round(3).tolist()])
        if i in {round(n*4*j/9) for j in range(9)}|({M.HIT*4,4*39,4*46} if name=='Dive' else {4*20,4*24,4*28}):
            for tag in ['Body','Membrane.L','Membrane.R','Hinge.L','Hinge.R','Shoulder.L','Shoulder.R']:
                hits=A.case.intersections(pp[tag],data[tag][1])
                cgal.setdefault(tag,[]).append([i/4,len(hits)])
        # A horizontal cap of radius 165 mm. Compare with the plane only when the
        # centre is near, plus a separate precise measurement at the strike.
        if name=='Dive':
            tip=z[b['point']]
            if abs(m[0,2,3]-target[2])<720:
                targetMin.append([i/4,low-target[1],float(np.linalg.norm(tip-target))])
        chord.append(float(np.max(pp['Membrane.L'][:,0])-np.min(pp['Membrane.R'][:,0])))
        if i%120==0:print(name,i,'/',len(mats),'faults',list(faults),'s',round(time.monotonic()-start,1),flush=True)
    tree.tree.close()
    loop=max(np.linalg.norm(pp[k]-pp0[k],axis=1).max() for k in data)
    tr=np.stack(tracks);foot=None
    if name=='Takeoff':
        d=tr[:M.LIFT*4+1]-tr[0]
        foot=dict(heights=tr[0,:,1].round(5).tolist(),drift=float(np.max(np.linalg.norm(d,axis=2))),
                  liftFrame=float(np.where(np.asarray(ground)>1.)[0][0]/4))
    report=dict(sha=b['sha'],name=name,hz=240,count=len(mats),joins=joins,faults=faults,cgal=cgal,
        loop=float(loop),faultTest=inj['Cover.L/Membrane.L'],seconds=time.monotonic()-start,
        low=float(min(ground)),near=min(targetMin,key=lambda x:x[1]) if targetMin else None,
        span=[min(chord),max(chord)],foot=foot)
    M.dump(folder/(name+'4.json'),report)
    print(name,'loop',loop,'faults',[(k,len(a),a[0],max(a,key=lambda z:z[1])) for k,a in faults.items()],
        'self',[(tag,max(s[1] for s in rows)) for tag,rows in cgal.items() if any(s[1] for s in rows)],
        'ground',report['low'],report['near'],foot,flush=True)
    assert not faults and report['low']>=-.01
    if name!='Takeoff':assert loop<.001
    if targetMin:assert abs(report['near'][1])<.001 and report['near'][2]<.001
    if foot:assert foot['drift']<.01 and max(foot['heights'])<1.
    assert all(v[0]==len(mats) for v in joins.values()) and not any(s[1] for r in cgal.values() for s in r)

if __name__=='__main__':
    for name in sys.argv[3:]:inspect(Path(sys.argv[1]),Path(sys.argv[2]),name)
