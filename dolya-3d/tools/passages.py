"""Cavern12. Corridor graph + chamber clusters. Coordinates are tile centres."""
import json
from itertools import groupby
from pathlib import Path

import networkx as nx
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from skimage.graph import route_through_array

SEED = 3286
AX, AY = 8, 9
N = 200
ROOT = Path(__file__).resolve().parents[1]
# Named chambers (centre and half-extents in 2.5 m cells).
HALLS = {
    'A':(23,23,20,20), 'B':(68,18,17,13),
    'C':(127,23,23,20), 'D':(177,23,19,20),
    'E':(21,77,18,23), 'F':(65,67,16,17),
    'G':(115,75,20,21), 'H':(173,76,23,22),
    'I':(25,126,22,18), 'J':(79,123,20,20),
    'K':(128,126,18,16), 'L':(176,130,20,20),
    'M':(20,176,17,20), 'N':(70,177,23,19),
    'O':(127,176,26,20), 'P':(179,179,16,14),
}
# Junctions are points on the trunk, never implicit extra rooms.
FORKS = {'u':(95,40),'v':(45,48),'w':(144,104),'s':(51,151),'t':(104,150),
         'x':(96,53),'y':(147,50),'r':(126,149),'j':(180,156)}
# Explicit bends reserve passage length even where two chambers are close.
LINKS = [
    ('A','B',[(38,19),(45,23),(54,20)]),
    ('A','E',[(12,36),(16,47),(11,58)]),
    ('B','u',[(82,15),(95,20),(98,29)]),
    ('u','v',[(82,42),(68,38),(54,42)]),
    ('v','E',[(37,52),(32,64)]),
    ('v','F',[(48,56),(56,60)]),
    ('u','C',[(105,34),(110,23)]),
    ('u','x',[(92,47)]),
    ('x','G',[(99,62),(104,69)]),
    ('x','y',[(106,51),(116,46),(134,52)]),
    ('C','D',[(142,14),(154,17),(160,28)]),
    ('D','H',[(189,36),(182,48),(185,60)]),
    ('C','y',[(137,36),(146,42)]),
    ('y','H',[(146,58),(154,68)]),
    ('E','I',[(14,89),(11,98),(15,103),(23,106),(26,116)]),
    ('F','J',[(75,76),(79,89),(70,97),(74,109)]),
    ('G','J',[(117,92),(107,102),(93,100),(81,108)]),
    ('G','w',[(129,87),(139,91)]),
    ('H','w',[(162,90),(154,102)]),
    ('w','K',[(134,107),(129,114)]),
    ('w','L',[(150,115),(162,118)]),
    ('I','s',[(43,127),(50,137)]),
    ('s','M',[(39,154),(31,164)]),
    ('s','N',[(60,155),(68,164)]),
    ('I','M',[(10,140),(13,152),(8,165)]),
    ('J','t',[(93,127),(103,137)]),
    ('K','r',[(122,139)]),
    ('r','t',[(114,153)]),
    ('r','j',[(138,146),(146,151),(166,157)]),
    ('t','O',[(99,160),(106,170)]),
    ('N','O',[(86,181),(96,190),(110,187)]),
    ('L','j',[(187,145)]),
    ('j','P',[(182,163),(188,167)]),
    ('O','P',[(143,169),(154,179),(164,176)]),
]
# Branch origin, intermediate bends, closed pocket centre and radii.
DENS = [
    ([(15,48),(22,50),(29,45)],4,3),
    ([(97,24),(99,12),(94,7)],4,3),
    ([(131,51),(125,57),(123,63)],4,3),
    ([(96,53),(87,60),(90,72)],3,5),
    ([(78,90),(85,90),(89,84)],4,3),
    ([(71,98),(59,97),(50,104)],5,4),
    ([(22,106),(29,101),(37,96)],4,4),
    ([(50,137),(55,128),(52,119)],3,5),
    ([(154,102),(158,108),(169,106)],5,3),
    ([(103,138),(109,131),(108,115)],3,4),
    ([(146,151),(148,142),(143,135)],4,4),
    ([(40,153),(43,165),(39,176)],3,4),
]
LAKES = [(19,72,10,7,.6),(176,70,12,8,-.4),(128,183,13,6,.22)]
PITS = [(68,17,8,4,-.33),(81,127,7,5,.2),(72,120,4,3,-.25)]
FAULTS = [(124,121,11,3,-.74),(135,132,9,3,-.7)]


def drift(p,amp,phase,wave):
    return amp*np.sin((p-phase)/wave)

def bend(p,d):
    return p+d*np.sin(np.pi*p/199.)

def undo(q,d):
    p=q
    for _ in range(7):
        p=q-d*np.sin(np.pi*p/199.)
    return p

def warp(pts):
    x,y = np.array(pts,dtype=float).T
    x=bend(x,drift(y,AX,38,19))
    y=bend(y,drift(x,AY,68,21))
    return np.stack((x,y),axis=-1)

def unwarp(xx,yy):
    y=undo(yy,drift(xx,AY,68,21))
    x=undo(xx,drift(y,AX,38,19))
    return x,y

def pos(point):
    return np.rint(warp(point)).astype(int).tolist()

def curve(points):
    t = np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
    spline = CubicSpline(t,points,bc_type="natural")
    return warp(spline(np.linspace(0,t[-1],int(10*t[-1])+1)))


def draw(scale=1.1):
    rng = np.random.default_rng(SEED)
    yy,xx = np.mgrid[:N,:N]
    grid = np.stack((xx,yy),axis=2)
    gx,gy = unwarp(xx,yy)
    def noise(sigma):
        v = ndi.gaussian_filter(rng.normal(size=xx.shape),sigma)
        return v/v.std()
    x = gx+1.6*noise(6.)+.35*noise(2.2)
    y = gy+1.6*noise(6.)+.35*noise(2.2)

    def blob(cx,cy,rx,ry,angle=0,power=2.):
        c,s = np.cos(angle),np.sin(angle)
        return (np.abs(((x-cx)*c+(y-cy)*s)/rx)**power +
                np.abs(((y-cy)*c-(x-cx)*s)/ry)**power)<1

    nodes = {k:v[:2] for k,v in HALLS.items()} | FORKS
    network = nx.Graph()
    curves = []
    for a,b,bends in LINKS:
        network.add_edge(a,b)
        curves.append(curve([nodes[a],*bends,nodes[b]]))
    assert nx.is_connected(network)
    assert all(2<=network.degree(k)<=3 for k in HALLS)
    assert all(3<=network.degree(k)<=4 for k in FORKS)
    # Build differently sized chambers with rock between adjoining ones.
    centers = np.array([v[:2] for v in HALLS.values()])
    d,idx = cKDTree(centers).query(np.stack((gx,gy),axis=2),k=2)
    pair = centers[idx]
    margin = (d[:,:,1]**2-d[:,:,0]**2)/(2*np.linalg.norm(pair[:,:,1]-pair[:,:,0],axis=2))
    rooms = np.zeros_like(xx)
    for i,(name,(cx,cy,rx,ry)) in enumerate(HALLS.items()):
        mask = blob(cx,cy,rx*scale,ry*scale,rng.uniform(-.31,.31),rng.uniform(2.35,4.2))
        rooms[mask & (idx[:,:,0]==i) & (margin>2.25)]=i+1

    branches = [curve(line) for line,_,_ in DENS]
    # Keep a rock shoulder between passages and unrelated rooms.
    for (a,b,_),path in zip(LINKS,curves):
        unrelated = ~np.isin(rooms,[i+1 for i,k in enumerate(HALLS) if k in (a,b)])
        rooms[unrelated & (cKDTree(path).query(grid)[0]<4.9)] = 0
    side = np.zeros_like(xx,dtype=bool)
    for (line,rx,ry),path in zip(DENS,branches):
        cx,cy = pos(line[-1])
        rooms[(cKDTree(path).query(grid)[0]<4.25) |
              (((xx-cx)/(rx+2.7))**2+((yy-cy)/(ry+2.7))**2<1)] = 0
        side |= ((xx-cx)/rx)**2+((yy-cy)/ry)**2<=1
    for px,py in warp(list(FORKS.values())):
        rooms[np.hypot(xx-px,yy-py)<7.5]=0
    for i in range(1,len(HALLS)+1):
        mask = rooms==i
        labels,_ = ndi.label(ndi.binary_opening(mask,iterations=2))
        rooms[mask & (labels!=np.bincount(labels.ravel())[1:].argmax()+1)] = 0
    spine = np.concatenate(curves+branches)
    dist = cKDTree(spine).query(grid)[0]
    floor = (rooms>0) | (dist<=1.72) | side
    floor[:2] = floor[-2:] = floor[:,:2] = floor[:,-2:] = False
    layer = floor.astype(np.uint8)
    for kind,blobs in [(2,LAKES),(3,PITS),(4,FAULTS)]:
        for args in blobs:
            layer[floor & blob(*args)] = kind
    for params in [(22,74,2,2),(170,69,2,3),(130,182,2,2),(46,52,5,4),
                   (59,61,3,2),(20,121,4,3),(30,129,2,3),(177,134,3,6),
                   (125,22,3,5),(21,179,2,3),(74,172,3,4),(180,181,4,3)]:
        layer[blob(*params) & (rooms>0)] = 0
    return layer,rooms,curves,branches,side,spine


def profile(layer,rooms,pockets,spine):
    # Project actual passage rims towards the spline. Clamp to the same
    # displacement budget as the terrain; room boundaries retain natural jitter.
    grid = np.stack(np.meshgrid(np.arange(N+1),np.arange(N+1)),axis=2)-.5
    solid = layer==0
    eligible = (rooms==0) & ~pockets
    def corners(mask):
        p = np.pad(mask,1).astype(int)
        return p[:-1,:-1]+p[1:,:-1]+p[:-1,1:]+p[1:,1:]
    count = corners(solid)
    valid = (count>0)&(count<4)&(corners(eligible)==4)
    d,idx = cKDTree(spine).query(grid[valid])
    shifts = (grid[valid]-spine[idx])*(1.72/np.maximum(d,.01)-1)[:,None]
    return [[int(i),round(float(dx),4),round(float(dy),4)]
            for i,(dx,dy) in zip(np.flatnonzero(valid),np.clip(shifts,-.24,.24))]


def recipe(layer,rooms,curves,branches,pockets,spine):
    floor = layer==1
    assert floor.mean()>.6 and ndi.label(floor)[1]==1
    assert [ndi.label(layer==t)[1] for t in (2,3,4)] == [3,3,2]
    mouths,air = {},[]
    for i,name in enumerate(HALLS,1):
        inside = (rooms==i)&floor
        assert ndi.label(inside)[1]==1
        rim = ndi.binary_dilation(inside)&(rooms==0)&floor
        mask,num = ndi.label(rim,structure=np.ones((3,3)))
        assert num==sum(name in (a,b) for a,b,_ in LINKS)
        mouths[name] = [[round(x,2),round(y,2)] for y,x in
                        ndi.center_of_mass(rim,mask,range(1,num+1))]
        if name in "ADGHINO":
            d = ndi.distance_transform_edt(inside)
            z,x = np.unravel_index(d.argmax(),d.shape)
            assert d[z,x]>=8
            air.append([int(x),int(z),9,12])
    dens = []
    main = cKDTree(np.concatenate(curves))
    for line,rx,ry in DENS:
        x,z = pos(line[-1])
        assert floor[z,x] and main.query([x,z])[0]>rx+2
        dens.append([x,z,min(rx,ry)*2.-1])
    print("cells",np.bincount(layer.ravel()),"mouths",sum(map(len,mouths.values())),
          "forks",len(FORKS),"pockets",len(dens),"air",air)
    return dict(mouths=mouths,forks={k:pos(v) for k,v in FORKS.items()},dens=dens,air=air,
                offsets=profile(layer,rooms,pockets,spine))


def bake():
    data = draw()
    layer = data[0]
    plan = recipe(*data)
    d = ndi.distance_transform_edt(layer==1)
    cost = np.where(layer==1,1+7/np.maximum(d,1)**2,np.inf)
    def route(end):
        path,_ = route_through_array(cost,(38,68),end,fully_connected=False)
        return {"cells":[int(y*N+x) for y,x in path]}

    paths = dict(target="third",a=route((175,17)),b=route((171,180)))
    tiles = []
    for value,run in groupby(layer.ravel()):
        tiles.extend((len(list(run)),int(value)))
    layer_data = dict(schema="dolya.layer/1",width=N,height=N,step_m=2.5,order="east,south",
                      materials=["Rock","Floor","Water","Drop","Rift"],origin_cell=[0,0],
                      config=dict(Seed=SEED),map_id="passages12",tiles=tiles,routes=[paths],plan=plan)
    (ROOT/"passages.json").write_text(json.dumps(layer_data,separators=(",",":"))+"\n")


def widths(filename):
    # Reconstruct transverse sections against the actual displaced wall edges
    # exported by Godot. Skip the flares at rooms, forks and pocket entrances.
    _,rooms,curves,branches,pockets,_ = draw()
    a,b = np.loadtxt(filename,delimiter=",").reshape(-1,2,2).transpose(1,0,2)
    radius = ndi.distance_transform_edt((rooms==0)&~pockets)
    nodes = cKDTree(warp(list(FORKS.values())+[p[0] for p,_,_ in DENS]))
    measured = []
    for path in curves+branches:
        points = path[5:-5:5]
        tangents = path[10::5]-path[:-10:5]
        for p,t in zip(points,tangents):
            if radius[tuple(np.rint(p).astype(int)[::-1])]<3 or nodes.query(p)[0]<6:
                continue
            t = t/np.linalg.norm(t)
            q = (p+.5)*2.5
            u,v = (a-q)@t,(b-q)@t
            hit = (u>0)!=(v>0)
            k = u[hit]/(u[hit]-v[hit])
            values = (a[hit]-q+(b[hit]-a[hit])*k[:,None])@[-t[1],t[0]]
            measured.append(values[values>0].min()-values[values<=0].max())
    w = np.array(measured)
    print("sections",len(w),"metres min, p5, median, p95, max",
          np.percentile(w,[0,5,50,95,100]),"outside 7-10",np.sum((w<7)|(w>10)))
    assert len(w)>500 and np.all((w>=7)&(w<=10))


if __name__=="__main__":
    import sys
    if len(sys.argv)>1:
        widths(sys.argv[1])
    else:
        bake()
