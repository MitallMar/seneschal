"""Reduce collar motion to eight external controls. No mesh commands at runtime."""
from pathlib import Path
import numpy as np,sys,json
from scipy.ndimage import gaussian_filter1d
from straps import pieces,modes,ORDER,COUNT
from arm import save,read
def solve(d,seat,limit,guidance=.6):
    x=np.load(d/'support.npz')
    labels=read(d/'times.json')
    C=x['controls'];n=C.shape[1];r=x['gaps']
    direction=C.sum(1)
    direction/=np.maximum(1e-12,np.linalg.norm(direction,axis=1,keepdims=True))
    fields=np.linalg.norm(C,axis=2)
    guide=np.einsum('tvi,vi->tv',x['lattice'],direction) if guidance else 0.
    neutral=np.zeros_like(r)
    for it in range(2):neutral[it::2]=r[it]
    # Fit the knot pressures to the motion of the bound corners and to
    # free space. A strap needs a small stand-off even on a rest mesh.
    reference=np.clip(neutral-1.6,0.,4.)
    assert 0.<=guidance<=1.
    goal=guidance*(reference+guide)+(1.-guidance)*(r-1.6)
    goal=np.maximum(0,np.minimum(goal,r-1.0))
    coeff=goal@np.linalg.pinv(fields).T
    # Avoid snags at the wrist and eliminate temporal spikes.
    for side in ['.L','.R']:
        for clip in sorted(set(rec[0] for rec in labels)):
            ids=[i for i,(k,t,s) in enumerate(labels) if k==clip and s==side]
            coeff[ids]=gaussian_filter1d(coeff[ids],.72,axis=0,mode='nearest')
    coeff=np.clip(coeff,0.,24.)
    # An upper bound on the displacement of each control point enforces
    # clearance, independently of the sign of a folded hand.
    cap=np.maximum(.0,r-.66)
    for _ in range(5):
        proposed=coeff@fields.T
        ratios=np.minimum(1.,cap/np.maximum(.0001,proposed))
        for i in range(n):
            col=fields[:,i]
            coeff[:,i]*=np.min(1.-col*(1.-ratios),axis=1)
    for b in range(2):
        j=slice(b*COUNT,b*COUNT+COUNT)
        used=fields[:,j].max(1)>0
        ratio=np.minimum(1.,cap[:,used]/np.maximum(.0001,(coeff@fields[used].T)))
        coeff[:,j]*=ratio.min(1)[:,None]
    # Blend in time without crossing the measured upper bound. One step
    # corresponds to one 60 Hz frame. Use both directions around impacts.
    coeff=strain_bound(coeff,seat,limit)
    for side in ['.L','.R']:
        for clip in sorted(set(rec[0] for rec in labels)):
            ids=[i for i,(k,t,s) in enumerate(labels) if k==clip and s==side]
            curve=coeff[ids].copy()
            for sequence in [curve,curve[::-1]]:
                for j in range(1,len(sequence)):
                    sequence[j]=np.minimum(sequence[j],sequence[j-1]+1.25)
            coeff[ids]=curve
    return strain_bound(coeff,seat,limit)
def strain_bound(coef,seat,limit):
    # Eight controls are shared across LOD. Respect the stricter of the two.
    x=coef.copy()
    for lod in ('','_lod'):
        p,f,l,t=pieces(seat/('raw'+lod+'.glb'))
        c=modes(p,l)
        edges=np.unique(np.sort(np.stack([f,np.roll(f,1,1)],2).reshape(-1,2),1),axis=0)
        E=p[edges[:,1]]-p[edges[:,0]];D=c[edges[:,1]]-c[edges[:,0]]
        for k in range(2):
            s=slice(4*k,4*k+4)
            pick=(np.abs(D[:,s]).max((1,2))>.00001)
            de=D[pick,s]
            ev=E[pick]
            length=np.linalg.norm(ev,axis=1)
            assert length.min()>.01
            # Maximum scalar along the proposed solution respecting *length*
            # on all triangulation edges, not a component-wise displacement.
            delta=(x[:,s]@de.transpose(1,0,2).reshape(4,-1)).reshape(len(x),-1,3)
            a=(delta**2).sum(2)/(length**2)
            b=2*np.einsum('tvi,vi->tv',delta,ev)/(length**2)
            def root(c):
                discriminant=b*b-4*a*c
                sign=-1. if c>0 else 1.
                roots=(-b+sign*np.sqrt(np.maximum(0,discriminant)))/(2*np.maximum(a,1e-15))
                return np.where((discriminant>=0)&(roots>0)&(a>1.e-12),roots,1.)
            maximum=np.minimum(root(1-(1+limit)**2),root(1-(1-limit)**2)).min(axis=1)
            x[:,s]*=np.minimum(maximum,1.)[:,None]
    return np.round(x,5)
def main(w,tag,limit,guidance=.6):
    d=w/('belts/plain' if not guidance else 'belts/dual')
    c=solve(d,w/'seat',limit,guidance)
    labels=read(d/'times.json')
    table={}
    for i,(k,t,s) in enumerate(labels):
        table.setdefault(k,{'.L':[],'.R':[]})[s].append(c[i].tolist())
    print('BR_TRAVEL',np.percentile(c,[50,95,100],axis=0).round(2).tolist())
    for i in [0,1,2]:
        print(labels[i],c[i].round(2))
    print('peak frame jump',max(np.abs(np.diff(t,axis=0)).max() for q in table.values() for t in q.values()).round(2))
    (d/(tag+'.json')).write_text(json.dumps(dict(hz=60,names=ORDER,max_edge_change=limit,clips=table),separators=(',',':'))+'\n',encoding='utf8')
if __name__=='__main__':main(Path(sys.argv[1]),sys.argv[2],float(sys.argv[3]),float(sys.argv[4]) if len(sys.argv)>4 else .6)
