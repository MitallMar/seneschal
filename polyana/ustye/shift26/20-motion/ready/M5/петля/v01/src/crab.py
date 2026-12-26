"""Shared rigid-motion helpers. Coordinates in metres. X- is the animal's right, Y- anterior."""
from math import sin, cos, pi, tau, sqrt
from mathutils import Vector as V, Matrix as M, Quaternion as Q

def smooth(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)
def wave(t,points):
    for (a,wa),(b,wb) in zip(points,points[1:]):
        if t<=b: return wa+(wb-wa)*smooth((t-a)/(b-a))
    return points[-1][1]
def xf(pos,rot=None):
    return M.Translation(V(pos)) @ (rot.to_matrix().to_4x4() if rot else M.Identity(4))
def around(c,rot):
    return xf(c,rot) @ xf(-V(c))
def point(a,b,u,v):
    return xf(u,(b-a).rotation_difference(v-u)) @ xf(-a)
def hinge(a,b,l1,l2,pole):
    ray=b-a
    length=ray.length
    if not abs(l1-l2)<length<l1+l2: raise ValueError(f'hinge length {length} vs {l1} + {l2}')
    direction=ray.normalized()
    d=(l1*l1-l2*l2+length*length)/(2*length)
    up=(pole-direction*pole.dot(direction)).normalized()
    return a+d*direction+sqrt(max(0,l1*l1-d*d))*up
