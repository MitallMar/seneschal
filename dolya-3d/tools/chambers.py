"""Cavern11. Chambers come first. Coordinates are in 2.5 m cells."""
import json
from itertools import groupby
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.graph import route_through_array

SEED = 3279
N = 200
ROOT = Path(__file__).resolve().parents[1]
# Irregular basins, with an inland sea (13), rockfall (6), pits (11,20)
# and small side chambers. Radii limit how far a basin may expand.
ROOMS = [
    (22,21,24),(60,14,18),(94,24,20),(130,18,24),(174,28,30),
    (14,55,18),(49,49,22),(82,60,21),(117,49,17),(152,57,20),(186,69,21),
    (26,90,25),(57,80,17),(98,97,32),(138,90,19),(169,99,23),
    (14,124,18),(52,120,25),(83,135,18),(121,129,20),(158,131,22),(188,137,19),
    (30,163,22),(63,169,25),(97,160,17),(134,170,28),(174,178,24),
    (14,186,14),(90,189,15)
]
# Deliberate loops through landmarks and short dead ends off the main walk.
LINKS = [
    (0,1),(0,5),(1,6),(2,7),(2,3),(3,4),(4,9),(4,10),
    (5,11),(6,7),(7,13),(7,12),(8,9),(9,14),(10,15),
    (11,12),(11,16),(12,17),(13,14),(13,18),(14,15),(15,20),
    (16,22),(17,18),(18,24),(19,20),(20,21),(20,25),(21,26),
    (22,27),(22,23),(23,28),(24,25),(25,26)
]


def draw(wall=2.45):
    rng = np.random.default_rng(SEED)
    yy, xx = np.mgrid[:N,:N]

    def noise(sigma):
        v = ndi.gaussian_filter(rng.normal(size=xx.shape),sigma)
        return v/v.std()

    x = xx + 1.65*noise(7.) + .42*noise(2.1)
    y = yy + 1.65*noise(7.) + .42*noise(2.1)
    grid = np.stack((x,y),axis=2)
    rooms = np.array(ROOMS)
    centres = rooms[:,:2]
    dist, labels = cKDTree(centres).query(grid,k=2)
    first, second = labels[:,:,0], labels[:,:,1]
    across = np.linalg.norm(centres[first]-centres[second],axis=2)
    # Distance to a shared partition, with a rounder edge at the corners.
    margin = (dist[:,:,1]**2-dist[:,:,0]**2)/(2*across)
    radius = rooms[first,2] - dist[:,:,0]
    space = np.minimum(margin-wall, radius) + .62*noise(5.)
    # Keep a few long galleries and side pockets between the big basins.
    for index,angle,width in [(1,.18,10),(8,-.25,8),(10,-1.,10),
                              (16,1.22,8),(19,-.48,11)]:
        cx,cy,_ = ROOMS[index]
        side = (y-cy)*np.cos(angle)-(x-cx)*np.sin(angle)
        space = np.where(first==index,np.minimum(space,width-np.abs(side)),space)
    space = ndi.gaussian_filter(space,1.8)

    def cut(line, width):
        pts = [np.linspace(a,b,90) for a,b in zip(line,line[1:])]
        return cKDTree(np.concatenate(pts)).query(grid)[0] < width

    floor = ndi.binary_opening(space>0,structure=ndi.iterate_structure(ndi.generate_binary_structure(2,1),3))
    for a,b in LINKS:
        p,q = centres[a],centres[b]
        v = q-p
        normal = np.array([-v[1],v[0]])/np.linalg.norm(v)
        bend = normal*rng.uniform(-7.,7.)
        floor |= cut([p,p+.36*v+bend,p+.68*v+bend*.55,q],rng.uniform(2.3,3.8))

    def blob(cx,cy,rx,ry,angle=0):
        c,s = np.cos(angle),np.sin(angle)
        return (((x-cx)*c+(y-cy)*s)/rx)**2+(((y-cy)*c-(x-cx)*s)/ry)**2<1

    # A flooded basin around a headland with isolated stacks and two beaches.
    floor |= blob(98,97,24,20,-.26)
    water = blob(96,96,18,13,-.42) | blob(107,99,13,9,.54) | blob(86,102,9,10)
    water &= ~blob(98,108,7,9,.12)
    # A broken fault with a dry neck between its two ends.
    fissure = cut([(144,126),(148,128),(153,133)],2.9)
    fissure |= cut([(163,138),(166,139),(167,138)],3.5)
    pits = blob(24,93,11,6,.79) | blob(31,83,4,3) | blob(176,23,9,5,-.4)

    # Lobes of fallen rock jut into the room from one side. Free-standing
    # blocks trace the runout. The dry path skirts the fan on the south.
    rock = blob(40,40,13,7,.55) | blob(47,44,9,5,.3)
    for block in [(53,48,4,3),(47,51,3,2),(56,53,2,1.7),(61,48,1.8,2),
                  (101,96,3,2),(88,93,2,3),(116,102,2,2),(135,168,5,8),
                  (125,175,2,3),(142,162,2,4),(173,102,5,4),(166,91,3,2),
                  (94,24,3,6),(34,158,4,4),(58,166,3,2),(24,20,3,4)]:
        rock |= blob(*block)
    # Southern route around the slide and the west gate below the break.
    floor |= cut([(39,54),(53,56),(64,52),(77,56)],3.7)
    floor |= cut([(119,129),(131,131),(146,133)],3.6)
    rock &= ~cut([(39,54),(53,56),(64,52)],2.55)
    floor[:3] = floor[-3:] = floor[:,:3] = floor[:,-3:] = False
    layer = np.zeros_like(xx,dtype=np.uint8)
    layer[floor] = 1
    layer[floor & water] = 2
    layer[floor & pits] = 3
    layer[floor & fissure] = 4
    layer[rock] = 0
    # Trim slivers trapped between walls and the cuts.
    labels,_ = ndi.label(layer==1)
    layer[(layer==1) & (labels!=labels[108,98])] = 0
    # Keep a generous inner walk behind the visible boundary.
    core,_ = ndi.label(ndi.distance_transform_edt(layer==1)>=2)
    connected = core==core[104,98]
    layer[(layer==1) & ~ndi.binary_dilation(connected,structure=np.ones((3,3)))] = 0
    # Remove detached spikes where a gallery grazes the fault.
    rocks,_ = ndi.label(layer==0)
    tiny = np.bincount(rocks.ravel())[rocks]<7
    layer[tiny & ndi.binary_dilation(layer==1)] = 1
    return layer


def bake():
    layer = draw()
    floor = layer==1
    d = ndi.distance_transform_edt(floor)
    labels,_ = ndi.label(d>=2)
    start = (104,98)
    costs = np.where(floor,1+12/np.maximum(d,1)**2,np.inf)
    print("counts",np.bincount(layer.ravel()),"floor",floor.mean(),"spawn",d[start])
    print("clearance components",sorted(np.bincount(labels.ravel())[1:])[-6:])
    print("rooms",len(ROOMS),"links",len(LINKS))
    assert floor.mean() > .60 and ndi.label(floor)[1]==1 and ndi.label(d>=2)[1]==1
    assert min(d[start],d[103,97],d[105,99])>=2
    assert [ndi.label(layer==t)[1] for t in (2,3,4)] == [1,3,2]
    for x,y,_ in ROOMS:
        assert d[y-8:y+9,x-8:x+9].max()>=3

    def route(*points):
        path = [start]
        for x,y in points:
            segment,_ = route_through_array(costs,path[-1],(y,x),fully_connected=False)
            path.extend(segment[1:])
        return {"cells":[int(y*N+x) for y,x in path]}

    paths = dict(target="third",a=route((52,55)),b=route((158,144),(158,135),(158,123)))
    tiles = []
    for value,run in groupby(layer.ravel()):
        tiles.extend((len(list(run)),int(value)))
    data = dict(schema="dolya.layer/1",width=N,height=N,step_m=2.5,order="east,south",
                materials=["Rock","Floor","Water","Drop","Rift"],origin_cell=[0,0],
                config=dict(Seed=SEED),map_id="chambers11",tiles=tiles,routes=[paths])
    (ROOT/"chambers.json").write_text(json.dumps(data,separators=(",",":"))+"\n")


if __name__ == "__main__":
    bake()
