"""Worn shield and the recess for the jaw. Sculpt in a material-space grid."""
from body import *
import trimesh
from scipy.interpolate import CubicSpline


def box_surface(fn,width,height,depth):
    """Tessellate a six-sided curved solid and share all edge vertices."""
    dims=[width,height,depth]
    indices={}
    faces=[]
    def index(co):
        key=tuple(co)
        if key not in indices:
            indices[key]=len(indices)
        return indices[key]
    for k in range(3):
        a,b=(k+1)%3,(k+2)%3
        for sign in (0,1):
            for i in range(dims[a]):
                for j in range(dims[b]):
                    corners=[]
                    for x,y in ((0,0),(1,0),(1,1),(0,1)):
                        coord=[0,0,0]
                        coord[k]=dims[k]*sign
                        coord[a],coord[b]=i+x,j+y
                        corners.append(index(coord))
                    if sign:corners.reverse()
                    if (i+j)%2==1:corners=corners[1:]+corners[:1]
                    faces.extend((corners[:3],[corners[2],corners[3],corners[0]]))
    attr=np.array(list(indices))/dims
    p=fn(*attr.T)
    obj=trimesh.Trimesh(p,faces,process=False)
    require(obj.is_watertight and obj.is_winding_consistent and obj.euler_number==2,"shield shell")
    if obj.volume<0:obj.invert()
    return np.array(obj.vertices),np.array(obj.faces),attr


def shield(U,v,s):
    u=2*U-1
    # Round off the corners of the armour before shaping the growth lines.
    a,b,c=u.copy(),2*v-1,2*s-1
    ru,rv,rs=.104,.148,.258
    h=np.stack([a,b,c],1)
    w=np.array([ru,rv,rs])
    inner=np.clip(h,-1+w,1-w)
    h=inner+(h-inner)/np.maximum(1,np.linalg.norm((h-inner)/w,axis=1,keepdims=True))
    u,v,s=h[:,0],h[:,1]*.5+.5,h[:,2]*.5+.5
    mag=abs(u)
    # Flared tip, slight hollow midway up, buttressed corners, groove at the root.
    lit=np.exp(-((mag-.705)/.127)**2)
    width=1.024+.077*(v-.5)**2*4+.039*v-.070*s
    x=u*width
    z0=.128+.018*mag**2.5+.005*np.sin(8*u+.3)+.003*np.sin(17*u)
    z1=1.153+.223*mag**1.5+.055*lit+.016*np.sin(6*u+.07)*mag
    z=z0+(z1-z0)*v+s*(.164-.25*v)
    z+=.018*s*np.sin(11*u+v*2)+.005*np.sin(17*u-3*v)*np.sin(2*v+1)
    y=-2.459+.539*v+.014*np.sin(2*np.pi*v)+.164*mag**2+.038*lit*v
    y+=s*(.67+.103*v-.113*mag**3)
    # Broad planes split into unequal, slanting plates, visible in grazing light.
    seam=u+.049*np.sin(v*3.1+3*u)+.033*v*np.cos(8*u)
    groove=np.zeros_like(u)
    for i,sp in enumerate([-.935,-.73,-.37,-.087,.213,.51,.789,.95]):
        line=seam-sp+.012*np.sin(7*v+i*2.7)
        groove+=(.020+.014*np.cos(i*4.3))*np.exp(-(line/.026)**2)*(.73+.27*np.sin(6*v+2*i))
        groove-=.026*np.exp(-((line-.065)/.077)**2)
    y+=(1-s)*(.007*np.sin(9*seam+3*v)+.32*groove)
    y+=(1-s)*.019*np.cos(3.2*u+1)*np.sin(1.7*v)
    # Notches make the worn edge imperfect without speckling the contour.
    for u0,dist,q in ((-.81,.057,.032),(-.425,.036,.027),(.173,.061,.041),(.657,.035,.038)):
        cut=np.exp(-((u-u0)/dist)**2-(v/.105)**2)
        z+=q*cut
        y+=.024*cut
    z+=.004*np.sin(42*u+v*10)+.002*np.cos(28*v-75*u)
    return np.stack((x,y,z),1)


def jaw(U,v,s):
    # Horizontal mouth line, almost tucked under the leading lip.
    x=2*U-1
    h=np.stack([x,2*v-1,2*s-1],1)
    w=np.array([.22,.91,.375])
    inner=np.clip(h,-1+w,1-w)
    h=inner+(h-inner)/np.maximum(1,np.linalg.norm((h-inner)/w,axis=1,keepdims=True))
    u,v,s=h[:,0],h[:,1]*.5+.5,h[:,2]*.5+.5
    z0=.034+.329*s**1.5+.012*u*u
    z1=.116+.358*s**.88+.019*u*u
    z=z0+(z1-z0)*v
    y=-2.36+1.215*s+.187*u**2+.012*np.cos(5*u+.46)
    x=u*(1.018-.236*s)
    return np.stack((x,y,z),1)


def fissure(U,v,s):
    u=2*U-1
    x=u*(.952-.225*s)*(.98+.02*np.sin(np.pi*v))
    y=-2.30+.82*s+.174*u*u+.035*(v-.5)**2
    z=.091+.077*v+.334*s+.019*u*u
    return np.stack((x,y,z),1)


def shells():
    return [("plate","wedge",*box_surface(shield,79,33,7)),
            ("jaw","jaw",*box_surface(jaw,46,5,12)),
            ("mouth","jaw",*box_surface(fissure,35,3,6))]
