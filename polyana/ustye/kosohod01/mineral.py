"""Spatial fields in the undistorted rest coordinate system of each part."""
from stone import *
import cv2 as cv
from functools import lru_cache

def smooth(x):
    x=np.clip(x,0.,1.)
    return x*x*(3-2*x)

def ramp(a,b,x):
    return smooth((x-a)/(b-a))

def shade(a,b,t):
    return np.asarray(a)+(np.asarray(b)-a)*np.asarray(t)[...,None]

def bell(x):
    return np.exp(-x*x)

def lookup(img,x,y):
    # CV uses signed short coordinate limits. Tile the list rather than any artwork.
    out=np.empty(len(x),np.float32)
    for i in range(0,len(x),31500):
        a,b=x[i:i+31500],y[i:i+31500]
        out[i:i+len(a)]=cv.remap(img,a.astype('f')[None],b.astype('f')[None],cv.INTER_LINEAR,
                                  borderMode=cv.BORDER_REFLECT_101)[0]
    return out

@lru_cache(maxsize=24)
def field(n):
    return np.random.default_rng(n).standard_normal((1024,1024),dtype='f')

def noise(x,y,n=14):
    return lookup(field(n),x+111,y+409)

def plane(key,name,xyz):
    if name in ('Fault','matrix0','matrix1','calcite0','calcite1'):
        return np.array([[.793,.608,.0],[-.608,.793,.0],[0.,0.,1.]])
    if name in ('Shovel','Cutter') or name.startswith(('Tooth.R','Rake.R')):
        u=unit(V(240,-171,0))
        return np.array([u,np.cross(Z,u),Z])
    if name in ('Sickle','Latch','Knuckle') or name.startswith('Pivot'):
        u=unit(V(160,-150,0))
        return np.array([u,Z,np.cross(u,Z)])
    d=xyz[-1]-xyz[0]
    if norm(d)<1.e-4:d=Z
    u,v,w=frame(d,Z)
    return np.stack((w,u,v))

def local_fields(parts,v):
    result=[]
    for p in parts:
        a=v[p['point']:p['point']+p['count']]
        origin=a[0]
        if p['name']=='Fault':origin=V(0,0,0)
        elif p['name'] in ('Shovel','Cutter') or p['name'].startswith(('Tooth.R','Rake.R')):
            origin=V(-505,-506,156)
        elif p['name'] in ('Sickle','Latch','Knuckle') or p['name'].startswith('Pivot'):
            origin=V(-610,-370,660)
        result.append((plane(None,p['name'],a),origin))
    return np.stack([r[0] for r in result]),np.array([r[1] for r in result])

def valley(x,y,q):
    # Broken vein fading to a hairline at its end.
    m=np.full(len(x),1.e4)
    for (a,b,r),(c,d,s) in zip(q,q[1:]):
        dx,dy=c-a,d-b
        use=np.flatnonzero((x>min(a,c)-22)&(x<max(a,c)+22)&(y>min(b,d)-22)&(y<max(b,d)+22))
        u,v=x[use]-a,y[use]-b
        t=np.clip((u*dx+v*dy)/(dx*dx+dy*dy),0.,1.)
        m[use]=np.minimum(m[use],np.hypot(u-dx*t,v-dy*t)/np.maximum(.05,r+(s-r)*t))
    return m

def faults(xyz,key):
    x,y,z=xyz.T
    x=x+2.6*noise(x/14,y/13)+.7*noise(x/3,y/4,13)
    y=y+2.3*noise(x/16,y/12,11)+.85*noise(x/4,y/3,23)
    if key=='K01':
        cuts=[
            [(-73,-360,7),(-62,-312,5),(-60,-288,4.2),(-85,-254,2.1),(-79,-221,.8),(-84,-199,.05)],
            [(-62,-286,2.1),(-42,-274,1.3),(-20,-239,.08)],
            [(445,32,5),(370,37,4),(326,66,2.8),(280,63,2.1),(235,98,1.2),(173,101,.05)],
            [(326,66,2.1),(308,103,1.3),(262,125,.1)],
            [(-425,-48,5),(-369,-37,3),(-331,4,1.7),(-232,15,.1)],
            [(-144,315,4),(-125,244,1.2),(-132,199,.05)],
            [(169,-321,3),(158,-269,1.7),(174,-253,1.3),(177,-229,.05)]]
    else:
        cuts=[
            [(95,-368,5),(83,-317,3.8),(99,-282,2.2),(83,-250,1.1),(79,-219,.08)],
            [(-395,175,4.8),(-315,154,3.2),(-245,94,2.),(-203,90,1.),(-159,64,.1)],
            [(-315,154,1.8),(-295,169,.8),(-253,172,.08)],
            [(384,-177,4.2),(313,-144,2.1),(276,-103,.1)],
            [(125,316,5),(101,277,2.9),(50,255,1.8),(0,185,.07)]]
    d=np.minimum.reduce([valley(x,y,q) for q in cuts])
    return np.minimum(100.,d+6*ramp(280,244,z))

def stratum(x,y,z):
    # Tilted geological laminae. A random phase per chip breaks regular spacing.
    a=.49*x-.68*y+.34*z
    h=z-.08*x+.145*y+6*noise(x/153,y/123,62)+1.4*noise(a/24,y/33,86)
    width=19.+.009*a
    return (h/width+.2*noise(a/86,h/49,89))%1.

def relief(key,p,xyz,axis,c):
    x,y,z=((xyz-c)@axis.T).T
    r=seed(p['name'])%11
    u=x+.24*z
    v=y+.75*z
    q=noise((x-.67*z)/44,(y+.15*z)/36,21+r)
    grit=noise(u/8,v/7,34)
    flute=noise((u+3*q)/36,(v+5*q)/7,93)
    h=.84*q+.24*flute+.22*grit
    mat=p['mat']
    if mat in ('eye','glint','iris','pupil'):return np.zeros_like(x),np.zeros_like(x)
    if mat=='slate':
        d=faults(xyz,key)
        a,b,k=xyz.T
        lam=stratum(a,b,k)
        # Shelf break, incision and softer erosion, independently editable.
        cut=-4.8*bell(d*.75)+1.44*bell((d-2.25)*1.6)
        chip=2.1*(smooth(lam)-smooth((lam-.89)/.11)-.44)
        h=2.1*q+.68*noise(x/31,y/19,100)+.45*grit+.78*flute
        return h+chip,cut
    if mat in ('hide','lid','lip','dark'):
        return .27*h,.38*noise(u/3,v/27,83)
    if mat in ('calcite','matrix'):
        return .43*h,.6*noise(u/9,v/7,r+92)
    if mat in ('horn','claw','smallTooth','bite','bite2'):
        return .3*h,.095*flute
    if mat in ('spade','finger','ivory','hook','minor','smallHorn'):
        a=ramp(190,239,x)
        if mat in ('ivory','hook'):a=ramp(144,193,x)
        return (.96*h)*(1-a),.5*flute*(1-a)
    return 1.07*h,.54*noise(u/34,(v+q*3)/11,57)
