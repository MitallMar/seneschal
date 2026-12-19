"""Fit over the v10 rest garment. Work in cm, X lateral, Y anterior, Z up."""
import json,sys
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from meshio import mesh

def smooth(x):
    a=x.clip(0,1)
    return a*a*(3-2*a)
def curve(z,h,v):
    return PchipInterpolator(h,v)(z.clip(h[0],h[-1]))
def sleeve(p):
    x,y,z=p.T
    r=abs(x)
    u=p.copy()
    u[:,0]=r
    joint=np.array([[17.54,-2.1,144.06],[34.02,-1.37,122.47],[47.10,14.64,106.8]])
    def radial(a,b):
        axis=b-a
        t=((u-a)@axis)/(axis@axis)
        return u-a-t[:,None]*axis,t
    a,upper=radial(*joint[:2])
    b,lower=radial(*joint[1:])
    mix=smooth((upper-.76)*2.1)
    offset=a*(1-mix[:,None])+b*mix[:,None]
    offset[:,0]*=np.sign(x)
    weight=smooth((r-16.5)/7)*smooth((149-z)/13)
    amt=(.056+.039*smooth((lower-.04)/.4))*(1-.86*smooth((lower-.61)/.29))
    return -offset*(weight*amt)[:,None]

def cut(k,p):
    x,y,z=p.T
    r=abs(x)
    q=np.zeros_like(p)
    if k in ('Tunic','Clasp','Belt & vials','Pouches'):
        # Use the same field on adjoining trims. Preserve the opening and leg clearances.
        front=smooth((y-1)/11)
        back=smooth((1-y)/8)
        center=smooth((21-r)/5)
        h=[102,106,109,112,114,116,119,122,126,129,133,138,143,148]
        cinch=curve(z,h,[0,-.038,-.079,-.078,-.055,-.008,.035,.03,-.011,-.005,0,0,0,0])
        q[:,0]=x*cinch*center
        q[:,1]=center*(front*curve(z,h,[0,-.05,-.38,-1.16,-1.56,-1.40,-.74,-.70,-.61,.06,-.55,-.84,-.36,0])
            +back*curve(z,h,[0,.09,.16,.08,-.12,-.17,-.55,-.49,-.25,-.25,-.25,.25,.58,0]))
        # Lower the chest seam, keep volume over both sides of the chest.
        q[:,2]=-1.18*front*center*smooth((z-122)/7)*smooth((145-z)/11)
        q[:,1]+=front*center*np.exp(-((r-7.5)/5.7)**2)*curve(z,[119,125,129,132,136,141],[0,.16,.66,.54,0,0])
        # Keep the collar and its lining in place. Reserve space for the belt loops.
        q*= (1-smooth((z-133)/5)*smooth((14-r)/4))[:,None]
        if k=='Belt & vials':
            q[:,1]+=.44*front*smooth((115-z)/5)
        if k=='Pouches':
            q[:,0]-=.44*smooth((z-105)/5)
            q[:,1]+=.40*front*smooth((z-105)/5)
        if k=='Tunic':
            q+=sleeve(p)
    if k=='Spectacles':
        q[:,2]=-1.12
        q[:,1]=.52
    return q

def build(name):
    a=np.load('neutral.npz')
    tab=np.load('indices.npz')
    keys=tab['keys']
    ref,g,t=mesh('base_Tfront','g')
    assert np.array_equal(ref,tab['ref']) and np.array_equal(t,tab['tri'])
    rev=np.zeros(tab['slices'][-1],int)
    rev[tab['ix']]=np.arange(len(ref))
    assert np.array_equal(tab['ix'][rev],np.arange(len(rev)))
    delta=np.vstack([cut(k,g[rev[i:j]].astype(float)) for k,i,j in zip(keys,tab['slices'],tab['slices'][1:])])
    src=np.vstack([a[n] for n in keys])*[1,-1,1]
    incoming=json.loads(Path('v10.json').read_text())
    dist,ix=cKDTree(src).query([x[0] for x in incoming.values()])
    assert dist.max()<.001 and len(np.unique(ix))==len(src)
    delta[np.linalg.norm(delta,axis=1)<=.001]=0
    with open(name+'.json','x') as out:
        json.dump({k:[v[0],delta[i].tolist()] for (k,v),i in zip(incoming.items(),ix)},out)
    print(name,len(ix),np.sum(np.linalg.norm(delta,axis=1)>0),np.max(np.linalg.norm(delta,axis=1)))
    start=Path('applyv10.py').read_text().split('for suffix in')[0].replace('1.1)','0.45)')
    Path(name+'.py').write_text(start+f"""
lookup=json.loads((w/'{name}.json').read_text())
morph(u.load_asset('/Game/Wardrobe/OutfitC'),'{name}')
run,cut,pilot='{name}','{name}',False
exec((w/'take.py').read_text())
""")
if __name__=='__main__':build(sys.argv[1])
