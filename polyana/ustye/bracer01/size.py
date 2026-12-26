"""Make a single left/right envelope from both P2 arms and sampled motion.
Bake once per body and layer. No game-time meshing or model calls.
"""
from pathlib import Path
import numpy as np
import sys,json,time
from scipy.ndimage import gaussian_filter,maximum_filter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'rig01'))
from glb import Glb
def sample(g,d,both):
    v,f,ids,w,ibm=g.skin()
    arm=float(np.linalg.norm(np.array(d['joints']['elbow.R'])-d['joints']['wrist.R']))
    correction=np.zeros_like(both)
    counts={}
    log={}
    for s,tag in enumerate(('.R','.L')):
        k=g.names['Sleeve'+tag]
        mount=np.array(d['mounts_m'][tag]);mount[:3,3]*=1000
        # Co-moving axes at the socket. Restrict the measured patch to the owner's forearm.
        local=(v-mount[:3,3])@mount[:3,:3]
        valid=(local[:,2]>.015*arm)&(local[:,2]<.85*arm)&(np.linalg.norm(local[:,:2],axis=1)<.47*arm)
        valid&=np.isin(ids,[g.names[a+tag] for a in ('UpperArm','Elbow','Forearm','Turn','Hand')]).any(1)
        p=np.c_[v[valid],np.ones(valid.sum())]
        u=ids[valid];h=w[valid]
        counts[tag]=int(len(p))
        for key in g.clips:
            tmax=g.duration(key)
            n=round(tmax*60)+1
            world=g.pose(key,np.arange(n)/60)
            T=world@ibm
            inv=np.linalg.inv(T[:,k]@mount)
            mat=inv[:,None]@T
            surface=np.zeros((n,len(p),3))
            for j in range(4):
                ix=h[:,j]>0
                surface[:,ix]+=np.einsum('npij,pj->npi',mat[:,u[ix,j],:3],p[ix]*h[ix,j,None])
            points=surface.reshape(-1,3)
            z=(points[:,2]/arm-.035)/.015
            a=(np.arctan2(points[:,0],-points[:,1])/np.pi*72)%144
            z0=np.rint(z).astype(int);a0=np.rint(a).astype(int)%144
            ok=(z0>=0)&(z0<55)
            r=np.linalg.norm(points[:,:2],axis=1)
            change=r[ok]-both[s,z0[ok],a0[ok]]
            np.maximum.at(correction[s],(z0[ok],a0[ok]),change)
            log[key+tag]=np.percentile(change,[50,99,100]).round(2).tolist()
    return correction,log,counts
def measure(w,folder,dest,key):
    t0=time.perf_counter()
    d=json.loads((folder/key/'bind.json').read_text('utf8'))
    g=Glb(folder/key/'body.glb')
    both=np.load(w/'tape'/(key+'.npy'))
    p=json.loads((w/'tape'/(key+'.json')).read_text('utf8'))
    corr,log,counts=sample(g,d,both)
    smooth=lambda a,z,t:gaussian_filter(a,(z,t),mode=('nearest','wrap'))
    hard=both.max(0)
    # Include deformation in a limited, human-inspectable allowance. Crossing
    # limbs, stray geometry and protrusions are separate tests.
    moving=maximum_filter(corr.max(0),size=(3,5),mode=('nearest','wrap'))
    bump=smooth(np.clip(moving,0.,10.),1.8,2.4)
    contour=smooth(hard,1.35,2.5)
    contour+=smooth(np.maximum(0,hard-contour),.85,1.4)+bump
    sel=np.arange(3,50,3)
    p.update(radii=contour[sel,::3].round(2).tolist(),stations=((.035+sel*.015)*p['arm']).round(3).tolist(),
        incoming=g.sha,measurements=counts,layer=0,protrusions=[],unit='mm')
    # An irregular local ridge can land between the sampled rays of the oversized arm.
    if p['name']=='orc_m':p['protrusions']=[[100,.54*p['arm'],4.5,26,34],[0,.154*p['arm'],6.,38,25]]
    (dest/(key+'.json')).write_text(json.dumps(p,separators=(',',':'))+'\n',encoding='utf8')
    log['timing_s']=round(time.perf_counter()-t0,4)
    (dest/(key+'_motion.json')).write_text(json.dumps(log,indent=2),encoding='utf8')
    print('BR_SIZE',key,counts,np.percentile(bump[7:42],[10,50,95,100]).round(1),'raw',max((v[-1],k) for k,v in log.items() if isinstance(v,list)),log['timing_s'],flush=True)
if __name__=='__main__':
    w,folder,dest=map(Path,sys.argv[1:4]);dest.mkdir(exist_ok=True,parents=True)
    for k in sys.argv[4:]:measure(w,folder,dest,k)
