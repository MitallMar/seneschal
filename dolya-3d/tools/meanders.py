"""Cavern13. A spine of five halls with three optional excursions."""
import json
from itertools import groupby
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from skimage.graph import route_through_array

from passages import profile

ROOT = Path(__file__).resolve().parents[1]
SEED = 3417
N = 200
# x, south, half-lengths, bearing. A through E form the main route.
HALLS = {
    "A": (23,165,16,22,.24), "B": (65,134,19,15,-.4),
    "C": (95,84,21,21,.51), "D": (148,74,14,20,-.34),
    "E": (168,26,20,14,.22), "F": (28,55,18,24,-.58),
    "G": (151,160,26,17,.4), "H": (83,22,22,13,-.09),
}

# Ordered waypoints for each alternative. Only adjacent halls share a gallery.
LINKS = [
    ("AB",[(31,145),(39,138),(49,140)]),
    ("AB",[(31,184),(46,191),(61,180),(58,166),(66,153)]),
    ("BC",[(68,116),(56,106),(63,100),(77,97)]),
    ("BC",[(85,148),(98,142),(104,124),(96,110)]),
    ("CD",[(112,69),(121,55),(130,58),(136,68)]),
    ("CD",[(115,89),(119,103),(131,105),(139,91)]),
    ("DE",[(147,50),(140,43),(134,31),(141,17),(152,16)]),
    ("DE",[(160,63),(177,60),(178,49),(171,38)]),
    ("BF",[(44,129),(28,114),(12,115),(7,99),(15,88),(18,77)]),
    ("BF",[(55,119),(43,112),(41,98),(34,89),(32,76)]),
    ("DG",[(151,93),(155,102),(140,113),(135,127),(144,134),(154,143)]),
    ("DG",[(166,79),(177,85),(176,95),(190,116),(185,142),(171,150)]),
    ("CH",[(78,66),(67,59),(66,46),(70,35)]),
    ("CH",[(101,63),(106,49),(97,35)]),
]
BYPASSES = [
    [(98,142),(97,155),(88,173),(91,191),(106,181),(108,161),(122,142),(116,128),(104,124)],
    [(67,59),(55,57),(53,38),(38,20),(46,9),(56,21),(56,31),(66,46)],
]
DENS = [
    [(61,180),(70,181),(79,161)],
    [(39,138),(25,130),(12,136)],
    [(56,106),(50,101),(50,84)],
    [(108,161),(117,167),(123,188)],
    [(121,55),(114,38),(120,24),(112,8)],
    [(177,60),(191,64),(190,81)],
    [(134,31),(128,24),(130,10)],
    [(15,88),(27,94),(25,105)],
    [(155,102),(170,109),(168,131)],
    [(185,142),(191,161),(182,181),(159,191)],
    [(38,20),(26,16),(12,23)],
    [(106,49),(95,50),(88,44)],
]


def survey(seed):
    rng = np.random.default_rng(seed)
    y,x = np.mgrid[:N,:N]
    def noise(sigma):
        v = ndi.gaussian_filter(rng.normal(size=x.shape),sigma)
        return v/v.std()
    u = x + noise(6.)*2.85 + .66*noise(1.7)
    v = y + noise(6.)*2.85 + .66*noise(1.7)
    def oval(cx,cy,rx,ry,angle):
        c,s = np.cos(angle),np.sin(angle)
        return (((u-cx)*c+(v-cy)*s)/rx)**2+(((v-cy)*c-(u-cx)*s)/ry)**2<1
    rooms = np.zeros_like(y)
    for i,params in enumerate(HALLS.values(),1):
        rooms[oval(*params)]=i
    return rooms,oval


GRID = np.stack(np.meshgrid(np.arange(N),np.arange(N)),axis=2)

def curve(points):
    t = np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
    spline = CubicSpline(t,points,bc_type="natural")
    return spline(np.linspace(0,t[-1],int(10*t[-1])+1))


def draw():
    paths = [curve([HALLS[a][:2],*points,HALLS[b][:2]]) for (a,b),points in LINKS]
    paths.extend(curve(points) for points in DENS+BYPASSES)
    return render(paths,DENS)


def render(paths,dens):
    rooms,oval = survey(SEED)
    pockets = np.zeros_like(rooms,dtype=bool)
    for points in dens:
        x,y = points[-1]
        pockets |= np.linalg.norm(GRID-[x,y],axis=2)<=3.7
    spine = np.concatenate(paths)
    floor = (cKDTree(spine).query(GRID)[0]<=1.72) | pockets | (rooms>0)
    layer = floor.astype(np.uint8)
    interior = ndi.distance_transform_edt(rooms>0)>3
    for kind,blobs in [
        (2,[(25,50,8,6,.45),(170,23,7,6,-.5),(153,161,10,6,.35)]),
        (3,[(84,20,6,3,.1),(63,136,5,4,.6),(149,79,4,5,.9)]),
        (4,[(95,81,3,10,.5),(18,169,2,7,-.25)])]:
        for blob in blobs:
            layer[oval(*blob)&interior] = kind
    for blob in [(28,158,3,4,.7),(58,131,2,2,.1),(77,132,2,3,.6),
                 (82,84,3,4,.4),(99,95,3,2,.8),(106,80,2,2,.2),
                 (148,67,3,4,.1),(160,26,2,4,.3),(36,65,4,2,.3),
                 (19,42,3,3,.2),(139,164,3,2,.3),(164,158,2,2,.1)]:
        layer[oval(*blob)&interior&(layer==1)] = 0
    return layer,rooms,paths,pockets



def topology(floor, rooms):
    # Remove all hall footprints and reconstruct the graph from the remaining
    # floor. Run again at 3x scale with the game's actual clearance mask.
    sections,n = ndi.label(floor & (rooms==0))
    links = {}
    for i in range(1,n+1):
        m = sections==i
        rim = np.unique(rooms[ndi.binary_dilation(m)])
        pair = "".join(list(HALLS)[j-1] for j in rim if j)
        assert len(pair)==2, (i,pair,m.sum())
        links.setdefault(pair,[]).append(i)
    assert sorted(k for k in links for _ in links[k])==sorted(k for k,_ in LINKS)
    for h in range(1,9):
        assert ndi.label(floor & (rooms==h))[1]==1
    print("galleries",n,"independent pairs",list(links))
    return sections,links


def bake():
    layer,rooms,paths,pockets = draw()
    floor = layer==1
    assert [ndi.label(layer==t)[1] for t in (1,2,3,4)]==[1,3,3,2]
    sections,links = topology(floor,rooms)
    save(layer,rooms,paths,pockets,sections,links,DENS,
         {k:sum(k in pair for pair,_ in LINKS) for k in HALLS},
         "meanders", "meanders13", [[0]*4,[1]*4])


def save(layer,rooms,paths,pockets,sections,links,branches,counts,name_base,map_id,choices,via=((),())):
    floor = layer==1
    mouths,air = {},[]
    for h,name in enumerate(HALLS,1):
        inside = (rooms==h)&floor
        rim = ndi.binary_dilation(inside)&(rooms==0)&floor
        masks,n = ndi.label(rim,np.ones((3,3)))
        assert n==counts[name], (name,n)
        mouths[name] = [[round(x,2),round(y,2)] for y,x in
                        ndi.center_of_mass(rim,masks,range(1,n+1))]
        d = ndi.distance_transform_edt(inside)
        z,x = np.unravel_index(d.argmax(),d.shape)
        assert d[z,x]>=7
        air.append([int(x),int(z),9,12])
    dens = [[*p[-1],6] for p in branches]
    plan = dict(mouths=mouths,dens=dens,air=air,
                offsets=profile(layer,rooms,pockets,np.concatenate(paths)))
    print("tiles",np.bincount(layer.ravel()),"in halls",np.bincount(rooms[floor]),
          "gross",np.count_nonzero(rooms),"air",air)
    # Pick a connected corridor for each leg of A-B-C-D-E.
    d = ndi.distance_transform_edt(floor)
    def route(index):
        ids = [links[k][i] for k,i in zip(("AB","BC","CD","DE"),choices[index])]
        allowed = floor & ((rooms>0)|np.isin(sections,ids))
        cost = np.where(allowed,1+7/np.maximum(d,1)**2,np.inf)
        stops = [(171,30),*via[index],(34,177)]
        cells = [171*N+30]
        for start,end in zip(stops,stops[1:]):
            path,_ = route_through_array(cost,start,end,fully_connected=False)
            cells.extend(int(y*N+x) for y,x in path[1:])
        assert len(set(cells))==len(cells), "route doubles back"
        return {"cells":cells}

    routes = dict(target="third",a=route(0),b=route(1))
    tiles = []
    for value,run in groupby(layer.ravel()):
        tiles.extend((len(list(run)),int(value)))
    data = dict(schema="dolya.layer/1",width=N,height=N,step_m=2.5,order="east,south",
                materials=["Rock","Floor","Water","Drop","Rift"],origin_cell=[0,0],
                config=dict(Seed=SEED),map_id=map_id,tiles=tiles,routes=[routes],plan=plan)
    (ROOT/(name_base+".json")).write_text(json.dumps(data,separators=(",",":"))+"\n")


def verify(directory):
    _,rooms,paths,pockets = draw()
    blocked = np.fromfile(directory/"blocked.bin",dtype=np.uint8).reshape(600,600)
    topology(blocked==0,rooms.repeat(3,0).repeat(3,1))
    widths(directory,rooms,paths,pockets,[p[0] for p in DENS+BYPASSES]+[p[-1] for p in BYPASSES])


def widths(directory,rooms,paths,pockets,junctions):
    # Sample actual wall intersections every ~1.25 m. Omit room and pocket
    # flares and six cells around junctions, as for Cavern12.
    a,b = np.loadtxt(directory/"edges.csv",delimiter=",").reshape(-1,2,2).transpose(1,0,2)
    radius = ndi.distance_transform_edt((rooms==0)&~pockets)
    nodes = cKDTree(junctions)
    measured = []
    for path in paths:
        for p,t in zip(path[5:-5:5],path[10::5]-path[:-10:5]):
            if radius[tuple(np.rint(p).astype(int)[::-1])]<3 or nodes.query(p)[0]<6:
                continue
            t = t/np.linalg.norm(t)
            q = (p+.5)*2.5
            u,v = (a-q)@t,(b-q)@t
            hit = (u>0)!=(v>0)
            k = u[hit]/(u[hit]-v[hit])
            values = (a[hit]-q+(b[hit]-a[hit])*k[:,None])@[-t[1],t[0]]
            width = values[values>0].min()-values[values<=0].max()
            measured.append(width)
            if not 7<=width<=10:
                print("outside",p,width)
    print("sections",len(measured),"min, p5, median, p95, max",
          np.percentile(measured,[0,5,50,95,100]))
    assert len(measured)>1000 and min(measured)>=7 and max(measured)<=10


if __name__=="__main__":
    import sys
    if len(sys.argv)>1:
        verify(Path(sys.argv[1]))
    else:
        bake()
