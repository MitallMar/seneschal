"""Skin on welded positions first. Carry the four weights across UV seams last."""
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import rig
from rig import fade,LEGS,JOINTS,MIRROR
from vanes import Tree,skin,case

def profile(p,f,r):
    x,y,z=p.T;a=abs(x)
    w={}
    # The sheath turns forward below the head. At its free end the two
    # surfaces can be a few mm apart in projection, yet far along the skin.
    edges=np.unique(np.sort(f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),axis=0)
    A,B=edges.T
    distances=np.linalg.norm(p[A]-p[B],axis=1)
    g=sparse.coo_matrix((distances,(A,B)),shape=(len(p),)*2).tocsr()
    g=g+g.T
    from mesh import groups
    ids,faces=np.unique(f[(z[f]>176.).all(1)],return_inverse=True)
    label=groups(p[ids],faces.reshape(-1,3))
    lower=label==label[np.argmin(y[ids])]
    assert y[ids[lower]].max()<-70 and y[ids[~lower]].min()>-90
    dq,dh=[dijkstra(g,indices=seed[z[seed]>193.],min_only=True) for seed in (ids[lower],ids[~lower])]
    ratio=fade(dh/np.maximum(dq+dh,1.e-6),.07,.93)
    abdomen=fade(-y,43,89)*fade(a,94,58)*fade(z,-216,-44)
    blend=fade(z,127,178)
    abdomen=abdomen*(1-blend)+blend*ratio*fade(a,85,51)*fade(-y,33,61)
    b=fade(z,-75,25);c=fade(z,65,154);d=fade(z,189,222)
    w['Abdomen']=abdomen*(1-b)
    w['Belly']=abdomen*(b-c)
    w['Sheath']=abdomen*(c-d)
    w['Sting']=abdomen*d
    head=(1-abdomen)*fade(z,118,180)
    jaw=fade(z,162,225)*fade(y,-8,-38)*fade(a,1,25)*fade(a,91,67)
    jaw*=fade(y,-96,-77)
    w['Neck']=head*(1-fade(z,145,192))
    w['Head']=head*fade(z,145,192)*(1-jaw)
    for side in ['.L','.R']:
        w['Jaw'+side]=head*fade(z,145,192)*jaw*((x>=0)==(side=='.L'))
    w['Thorax']=1-head-abdomen
    # Distance along actual limb triangles. Nearby belly and jaws must not
    # acquire a moving leg's weights, even where an orthographic view overlaps.
    for name in LEGS:
        mask={'Fore':(a>84)&(z>50),'Mid':(a>126)&(z<32)&(z>-128),'Rear':(a>88)&(z<-177)}[name]
        select=np.where(mask&(y<-83))[0]
        u=dijkstra(g,indices=select,min_only=True,limit=82.)
        mix=fade(u,68.,7.)
        # Curl along the last curved section even after the hook turns upwards.
        h=fade(-y,79,105)
        t=fade(-y,117,144)
        tip={'Fore':fade(z,127,144),'Mid':fade(z,-54,-35),'Rear':fade(z,-265,-247)}[name]
        claw=fade(-y,146,164)
        claw=np.maximum(claw,tip*fade(-y,140,151))
        t=np.maximum(t,claw)
        for key in w:w[key]*=1-mix
        for side in ['.L','.R']:
            m=mix*((x>0)==(side=='.L'))
            for part,wt in zip(JOINTS,[1-h,h-t,t-claw,claw]):
                w[name+'.'+part+side]=m*wt
    # A small amount of diffusion removes the hard edge around the shell sockets.
    wi=np.zeros((len(p),len(w)))
    labels=list(w)
    for k,i in enumerate(labels):wi[:,k]=w[i]
    assert np.min(wi)>=-1.e-8 and np.max(np.abs(wi.sum(axis=1)-1))<1.e-6
    g.data=1./np.maximum(g.data,.4)
    H=sparse.diags(1./np.asarray(g.sum(1)).reshape(-1))@g
    for _ in range(5):wi=.55*wi+.45*(H@wi)
    # Symmetrise at matched stations after surface smoothing (triangulations
    # on either side need not have chosen the same diagonals).
    # The original seam includes pairs of vertices within a few hundredths
    # of a mm. One-ring averaging alone can assign them unrelated weights.
    near=sparse.coo_matrix((np.ones(np.sum(distances<.32)),(A[distances<.32],B[distances<.32])),shape=g.shape)
    _,l=sparse.csgraph.connected_components(near,directed=False)
    mean=np.zeros((l.max()+1,wi.shape[1]))
    np.add.at(mean,l,wi)
    wi=mean[l]/np.bincount(l)[l,None]
    names=np.array([r.map[tag] for tag in labels])
    mirror=np.array([labels.index(r.names[r.sides[q]]) for q in names])
    dist,j=cKDTree(p).query(p@MIRROR)
    same=dist<.001
    wi[same]=(wi[same]+wi[j[same]][:,mirror])*.5
    k=np.argsort(-wi,axis=1,kind='stable')[:,:4]
    amount=np.take_along_axis(wi,k,axis=1)
    loss=1-amount.sum(1)
    amount[amount<1.e-5]=0
    amount/=amount.sum(1,keepdims=True)
    idx=names[k];idx[amount==0]=0
    return idx,amount,loss

def make(root,r):
    dd=np.load(root/'source/Case.npz')
    p,i=np.unique(dd['v'][:,:3],axis=0,return_inverse=True)
    f=i[dd['f']]
    j,w,loss=profile(p,f,r)
    print('weights left out peak',loss.max(),'gt1%',(loss>.01).sum())
    for name in ['Head','Neck','Jaw.L','Abdomen','Belly','Sheath','Sting',*[k+'.'+part+'.L' for k in LEGS for part in JOINTS]]:
        sub=p[j[:,0]==r.map[name]]
        print(name,len(sub),sub.min(0).round().astype(int).tolist(),sub.max(0).round().astype(int).tolist())
    with (root/'source/Skin.npz').open('xb') as fp:
        np.savez(fp,p=p,i=i,f=f,j=j,w=w,loss=loss)

def skin_subset(p,j,w,mat):
    out=np.zeros_like(p)
    for col in range(4):
        idx=j[:,col]
        m=w[:,col]>0
        q=mat[idx[m]]
        out[m]+=(np.einsum('ijk,ik->ij',q[:,:3,:3],p[m])+q[:,:3,3])*w[m,col,None]
    return out

def body_test(root,r,step):
    dd=np.load(root/'source/Skin.npz')
    p,j,w,f=[dd[k] for k in ('p','j','w','f')]
    # Skip rigid zones of the case for this preliminary test.
    sub=(p[f][:,:,1].min(1)<10)|(p[f][:,:,2].max(1)>100)
    idx,inv=np.unique(f[sub],return_inverse=True)
    p,j,w,f=p[idx],j[idx],w[idx],inv.reshape(-1,3)
    tree=Tree(root,p,f)
    for action in ['Unfurl','Guard']:
        motion=r.motion(action)
        failures=[]
        for i in range(0,len(motion),step):
            a=skin_subset(p,j,w,motion[i])
            h=tree.hits(a)
            if len(h):
                tags=sorted(set(r.names[u] for u in j[f[h[:,:2].astype(int)],0].flat))
                failures.append([i,len(h),tags,h[0,4:].round(1).tolist()])
        print(action,'hits',len(failures),failures[:1],max(failures,key=lambda v:v[1],default=None),failures[-1:],flush=True)
    tree.close()

if __name__=='__main__':
    root=Path(sys.argv[1])
    r=rig.Rig(root/'source')
    if sys.argv[2]=='make':make(root,r)
    body_test(root,r,int(sys.argv[3]))
