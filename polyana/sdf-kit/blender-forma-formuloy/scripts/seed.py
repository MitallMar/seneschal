"""Minimal second example. Run outside Blender in an empty working directory."""
from pathlib import Path
import numpy as np
from skimage.measure import marching_cubes

def join(a, b, k):
    return np.minimum(a,b) - np.maximum(k-np.abs(a-b),0)**2/(4*k)

def model(x,y,z):
    # Curved tapered stalk and slightly tilted cap, all dimensions in mm.
    radius = 6 - 1.8*np.clip(z/37,0,1)
    stalk = np.maximum(np.hypot(x-2*np.sin(z/12),y)-radius, np.maximum(-z,z-38))
    cap = (np.sqrt((x/21)**2+(y/18)**2+((z-37-.09*x)/10)**2)-1)*10
    return join(stalk, np.maximum(cap,31-z), 3)

h = .5
origin = np.array([-25,-25,-4])
axes = [np.arange(a,b,h,dtype='f') for a,b in zip(origin,(25,25,53))]
d = model(*np.ix_(*axes))
for axis in range(3):
    if d.take([0,-1],axis=axis).min() <= 0:
        raise ValueError("Enlarge the grid")
v,f,_,_ = marching_cubes(d,0,spacing=(h,)*3,allow_degenerate=False,gradient_direction='ascent')
v = v + origin
t = v[f]
if (np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])*t[:,0]).sum() < 0:
    f = f[:,::-1]
with Path('mushroom.npz').open('xb') as dst:
    np.savez(dst,V=v,F=f)
with Path('mushroom.obj').open('x',encoding='ascii') as dst:
    np.savetxt(dst,v*.001,fmt='v %.9f %.9f %.9f')
    np.savetxt(dst,f+1,fmt='f %d %d %d')
print(len(v),len(f),np.ptp(v,axis=0))
