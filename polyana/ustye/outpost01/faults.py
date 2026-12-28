"""Two joint systems govern both the parent stone and the talus.
Keep the detailed Rootcause surface relief but break its rounded envelope."""
from stone import *
def chisel(a,i):
    g=np.random.default_rng(i*537+3197)
    v=a-a.mean(0)
    # Radial support of the irregular natural mass.
    r=np.linalg.norm(v,axis=1,keepdims=True)
    dr=v/np.maximum(.0001,r)
    base=np.array([(1,0,.04),(-1,0,-.08),(0,1,.05),(0,-1,-.04),(.09,.06,1),(-.035,-.086,-1),
                   (.81,-.71,-.25),(-.74,-.45,.52),(.36,.25,.6),(-.68,.083,-.59),(.69,.78,-.32)])
    planes=base+g.normal(0,.098,base.shape)
    planes=planes/np.linalg.norm(planes,axis=1)[:,None]
    # The inclined planes break corners, rather than producing a six-sided box.
    scale=g.uniform(.425,.51,len(planes));scale[6:]+=g.uniform(.024,.20,len(planes)-6)
    length=1/np.maximum(.05,(dr@(planes/scale[:,None]).T).max(1,keepdims=True))
    out=dr*(length*.87+r*.13)
    x,y,z=out.T
    z=z+.157*x+.064*y
    kinks=np.sin(47*z+2.35*x+np.sin(5.3*y))*.007+np.sin(17*z+1.6*y)*.012
    out=out+dr*kinks[:,None]+.014*np.sin(34*v[:,[2,0,1]]+14*v)
    return (out-out.min(0))/np.ptp(out,axis=0)-.5
def dress(bank):
    """Tilt the eroded cliff tops and add joints instead of a continuous round skin."""
    rng=np.random.default_rng(4806)
    for (group,k),parts in list(bank.items()):
        if group[:2] not in ('10','11','12') or k not in ('stone','cliff','wet'):continue
        for i,(p,f,t) in enumerate(parts):
            x,y,z=p.T.copy()
            q=x*.297+y*.183+z
            scale=min(1,np.ptp(p,axis=0).max()/4.4)
            # Uneven offsets across discontinuities in the bedrock.
            e=.09*np.tanh(13*np.sin(2.15*q+.3*np.sin(x)))+.042*np.tanh(6*np.sin(5.41*q))
            p[:,0]+=scale*(e+.062*np.sin(3.1*y+z*.41))
            p[:,1]-=scale*(e*.63+.039*np.sin(2.9*x-y))
            p[:,2]+=.047*scale*np.sin(2.67*x+.67*y)
            if group.startswith('11'):
                # Fallen stone is angular, with fewer recognisable radial masses.
                dz=np.ptp(p[:,2]);cx=p[:,0].mean();cy=p[:,1].mean()
                z=p[:,2].mean()
                p[:,2]=z+(p[:,2]-z)*.74-.21*(p[:,0]-cx)-.04*dz
                p[:,0]=cx+(p[:,0]-cx)*1.12
                if 8<cx<10 and cy<20:p[:,0]+=.68
                if cy>33 and abs(cx)<4:p[:,2]-=.33
def landings():
    for (g,k),items in site.by.items():
        if g[:2] not in ('11','16','10'):continue
        for p,f,t in items:
            if len(p)>1700:continue
            sel=(p[:,1]>17.63)&(p[:,1]<25.68)&(p[:,2]>.99)&(p[:,2]<8.26)
            if sel.any() and p[:,0].mean()>8.29 and p[sel,0].min()<11.47:
                p[:,0]+=11.47-p[sel,0].min()
def plates(shard,level):
    layer('16 Lamination')
    g=random.Random(6632)
    for side in (-1,1):
        for i in range(39):
            y=g.uniform(1,35)
            x=side*g.uniform(14.98,16.87)
            z=g.uniform(1.37,10.62)
            if side<0 and y<27:x-=1.08
            width=g.uniform(1.35,3.54);th=g.uniform(.34,.79)
            roll=g.uniform(-13,-6);pitch=g.uniform(16,26)
            for j in range(g.randrange(3,8)):
                shard('cliff',x+j*th*.26,y,z+j*th*.77,width*g.uniform(1.15,1.66),width*g.uniform(.92,1.57),th*1.35,
                      g.uniform(.05,.4),roll,pitch,g.uniform(.51,.91))
    for j in range(24):
        x=g.uniform(-15,15);y=g.uniform(38.1,40.7)
        z=g.uniform(3.55,9.33)
        w=g.uniform(2.32,6.83)
        for i in range(g.randrange(3,7)):
            shard('cliff',x+.19*i,y,z+i*.78,w,g.uniform(2.93,4.48),g.uniform(.94,1.91),.22,-12,21,g.uniform(.5,.82))
    for j in range(53):
        y=g.uniform(10.43,27.87);x=g.uniform(12.37,14.33)
        if y<19.56:x-=g.uniform(0,1.61)
        w=g.uniform(.72,2.41);z=level(x,y)-.31*w
        for i in range(g.randrange(2,5)):
            shard('stone',x+.11*i,y,z+i*w*.14,w,w*g.uniform(.56,1.19),w*g.uniform(.19,.42),g.uniform(-.45,.05),-20,-28,g.uniform(.55,.98))
    # A jumble of displaced pieces at the back gate.
    for j in range(68):
        x=g.uniform(-1.3,3.8);y=g.uniform(32.4,36)
        z=level(x,y)+.33*max(0,y-32.5)
        w=g.uniform(.33,1.52)
        shard(pick(['stone','grit','ash']),x,y,z,w,.73*w,w*g.uniform(.32,.68),g.uniform(-.61,.78),-17,12)
