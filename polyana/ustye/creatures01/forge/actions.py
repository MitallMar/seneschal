"""Reusable trajectory blocks. All distances in metres, Blender axes, angles in radians.
A trajectory uses ordered samples, with explicit world ownership of the route.
"""
import numpy as np
from scipy.spatial.transform import Rotation
from .io_core import require
from .gltf import homogeneous

B2G = np.array([[1.,0,0],[0,0,1.],[0,-1.,0]])
UP = np.array([0.,0.,1.])
EYE = np.eye(3)


def unit(x):
    norm = np.linalg.norm(x, axis=-1, keepdims=True)
    require(np.all(norm>1e-8), "degenerate axis")
    return x/norm


def rotate(axis, radians):
    v = np.asarray(radians)[...,None]*np.asarray(axis, float)
    return Rotation.from_rotvec(v.reshape(-1,3)).as_matrix().reshape(v.shape[:-1]+(3,3))


def act(r, p):
    return np.einsum("...ij,...j->...i", r, p)


def apply(m, p):
    return act(m[..., :3,:3],p)+m[..., :3,3]


def pose(r, rest, target):
    return homogeneous(r, target-act(r,rest))


def hinge(a, b, l, m, pole, limits=(1.,179.)):
    """Two rigid segments. Fail instead of stretching or silently changing the pole."""
    d = np.linalg.norm(b-a, axis=-1)
    require(np.all((d > abs(l-m)+1e-6)&(d < l+m-1e-6)),
            f"reach {d.min():.4f}..{d.max():.4f} outside {abs(l-m):.4f}..{l+m:.4f}")
    alpha = np.rad2deg(np.arccos(np.clip((l*l+m*m-d*d)/(2*l*m),-1,1)))
    require(np.all((alpha>=limits[0])&(alpha<=limits[1])),
            f"joint angle {alpha.min():.1f}..{alpha.max():.1f} beyond {limits}")
    line = unit(b-a)
    lateral = unit(pole-np.sum(pole*line,axis=-1,keepdims=True)*line)
    k = (l*l-m*m+d*d)/(2*d)
    return a+line*k[...,None]+lateral*np.sqrt(l*l-k*k)[...,None]


def frame(axis, pole):
    y = unit(axis)
    z = unit(np.cross(pole,y))
    return np.stack((np.cross(y,z),y,z), axis=-1)


def segment(start, end, a, b, rest_pole, pole):
    """Align length AND roll by an explicit bending plane."""
    r = frame(b-a,pole) @ frame(end-start,rest_pole).T
    return pose(r, start, a)


def smooth(u):
    v = np.clip(u,0.,1.)
    return (3.-2.*v)*v*v


def keys(t, knots):
    """Smooth steps through poses; repeated adjacent values make real lock intervals."""
    at, data = zip(*knots)
    require(len(at)>=2 and np.all(np.diff(at)>0), "knot times")
    data = np.asarray(data,float)
    idx = np.clip(np.searchsorted(at,t,side="right")-1,0,len(at)-2)
    a = np.asarray(at)
    v = smooth((t-a[idx])/(a[idx+1]-a[idx]))
    return data[idx]+(data[idx+1]-data[idx])*v.reshape(v.shape+(1,)*(data.ndim-1))


def ramp(t, length, ease):
    """Distance fraction with an initial and a final constant-acceleration phase."""
    require(length >= 2*ease > 0, "route ramp")
    u = np.clip(t,0.,length)
    return (u-ease/2+np.maximum(0,ease-u)**2/(2*ease) -
            np.maximum(0,u-length+ease)**2/(2*ease))/(length-ease)


def path(progress, shift, yaw):
    return homogeneous(rotate(UP,progress*yaw),progress[...,None]*np.array(shift))


def transfers(t, count, cohort, anchor, shift, yaw, lift, *, groups=2, ease=.5, cadence=None):
    """Swing groups from and back to rest. Translate and pivot with the same fixed world anchors.
    Input t in swing lengths; at the ends the body and every foot agree.
    """
    require(0<=cohort<groups and count%groups==0 and count>=groups, "transfer groups")
    cadence = cadence if cadence is not None else lambda u:ramp(u,count,ease)
    index = np.clip(np.floor((t-cohort+1e-9)/groups),0,count//groups-1)
    start = index*groups+cohort
    v = np.clip(t-start,0,1)
    # Anchor halfway through each stance interval in route time.
    prev = np.where(index==0,0.,cadence(start-(groups-1)*.5))
    nxt = np.where(index==count//groups-1,1.,cadence(start+1+(groups-1)*.5))
    f = prev+(nxt-prev)*smooth(v)
    foot = path(f,shift,yaw)
    foot[:,2,3] += lift*np.sin(np.pi*v)**2
    body = path(cadence(t),shift,yaw)
    local = np.linalg.inv(body) @ foot
    return local, (v<1e-8)|(v>1-1e-8), apply(foot,anchor)


def paired(t, begin, lock, open_pair, closed_pair):
    """Left and right targets are prescribed separately. No inferred mirror."""
    require(np.shape(open_pair)==np.shape(closed_pair)==(2,3), "pair dimensions")
    return keys(t,[(begin,open_pair),(lock,closed_pair)])


def hold_point(orientation, tip, target):
    """Constrain the working end, not the wrist. Target may follow a moving object."""
    return pose(orientation,np.asarray(tip),np.asarray(target))


def strike(t, rest, high, impact, depth, times):
    """Wind-up, impact, bite into material, anchored hold, release and recovery."""
    wind, hit, plant, free, clear, end = times
    ground = np.asarray(impact)-depth*UP
    return keys(t,[(0,rest),(wind,high),(hit,impact),(plant,ground),
                   (free,ground),(clear,np.asarray(impact)+.18*UP),(end,rest)])


def grasp(t, rest, target, carry, times):
    """Approach, catch, carry, let go, return. Return the actual constrained interval."""
    touch, start, stop, release, end = times
    result = keys(t,[(0,rest),(touch,target),(start,target),(stop,carry),(release,carry),(end,rest)])
    return result, (t>=touch)&(t<=release)


def intervals(t, ranges):
    mask = np.zeros(len(t),bool)
    for a,b in ranges:
        require(-1e-6<=a<=b<=t[-1]+1e-6, "contact interval")
        mask |= (t>=a-1e-7)&(t<=b+1e-7)
    return mask


def stages(mask, t):
    cuts = np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)
    return [[float(t[a]),float(t[b-1])] for a,b in cuts]
