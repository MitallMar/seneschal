"""Build the 500 m tunnel fixture offline. Runtime only needs the baked JSON.
Python 3, numpy, scipy, networkx, scikit-image. All coordinates here are cells.
"""
import json
from itertools import groupby
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import networkx as nx
from skimage.morphology import skeletonize

N = 200
SEED = 3265
ROOT = Path(__file__).resolve().parents[1]


def draw(seed):
    rng = np.random.default_rng(seed)
    side = 15
    g = nx.grid_2d_graph(side, side)
    for a, b in g.edges():
        g[a][b]['weight'] = rng.random()
    tree = nx.minimum_spanning_tree(g)
    # Retain short branches. Open a few bypasses between distant paths.
    edges = list(g.edges)
    for i in rng.permutation(len(edges)):
        a, b = edges[i]
        if tree.number_of_edges() >= side ** 2 + 17:
            break
        if not tree.has_edge(a, b) and nx.shortest_path_length(tree, a, b) >= 8:
            tree.add_edge(a, b)
    # A variable pitch and smooth distortion break up the construction grid.
    def axis():
        v = np.r_[0., rng.uniform(7., 15., side)].cumsum()
        return 2. + v * (N-5) / v[-1]

    xs, ys = axis(), axis()
    walls = []
    for (x,y), (u,v) in g.edges:
        if tree.has_edge((x,y),(u,v)):
            continue
        if x == u:
            p, q = (xs[x],ys[v]), (xs[x+1],ys[v])
        else:
            p, q = (xs[u],ys[y]), (xs[u],ys[y+1])
        walls.extend(np.linspace(p,q,64))
    yy, xx = np.mgrid[:N,:N]
    def noise(sigma):
        v = ndi.gaussian_filter(rng.normal(size=xx.shape),sigma)
        return v/v.std()
    def warp():
        return 1.9*noise(10.)+.54*noise(3.9)
    # Two shears bend the long runs without the pinching of a radial warp.
    fade = lambda u: np.clip(np.minimum(u,N-1-u)/22.,0.,1.)
    x = xx + fade(xx)*(warp()+5.6*np.sin(yy/8.7))
    y = yy + fade(yy)*(warp()+5.2*np.sin(x/9.3))
    dist = cKDTree(walls).query(np.stack((x,y),axis=2))[0]
    # Keep narrow rock partitions continuous on the orthogonal grid.
    scale = np.clip(1+.39*noise(7.)+.11*noise(2.2),.72,1.9)
    score = dist/scale
    score[:2] = score[-2:] = score[:,:2] = score[:,-2:] = 0.
    mask = score > np.quantile(score,.302)
    # Require a connected backbone with room for a 3x3 cell window.
    window = np.ones((3,3))
    labels, _ = ndi.label(ndi.binary_erosion(mask,structure=window))
    core = labels == (1+np.bincount(labels.ravel())[1:].argmax())
    return ndi.binary_dilation(core,structure=window)


def graph(mask):
    # Skip redundant diagonals at stair steps on the medial axis.
    sk = skeletonize(mask)
    net = nx.Graph()
    for y,x in zip(*np.where(sk)):
        for dy,dx in [(0,1),(1,0),(1,1),(1,-1)]:
            if sk[y+dy,x+dx]:
                if dy and dx and (sk[y+dy,x] or sk[y,x+dx]):
                    continue
                net.add_edge((y,x),(y+dy,x+dx))
    # Prune corner whiskers below 10 m.
    for _ in range(3):
        for v in list(net):
            if v not in net or net.degree(v)!=1:
                continue
            line=[v]
            while len(line)<=4:
                nbr=[p for p in net[line[-1]] if p not in line]
                if not nbr: break
                line.append(nbr[0])
                if net.degree(line[-1])!=2: break
            if len(line)<=4 and net.degree(line[-1])>2:
                net.remove_nodes_from(line[:-1])
    return net


def analyse(mask):
    from skimage.feature import peak_local_max
    d=ndi.distance_transform_edt(mask)
    centres=peak_local_max(d,min_distance=7,threshold_abs=5.52,exclude_border=False)
    net=graph(mask)
    ends=[p for p in net if net.degree(p)==1]
    forks=[p for p in net if net.degree(p)>2]
    # Treat neighbouring skeleton branches within 10 metres as one choice.
    groups = nx.Graph()
    groups.add_nodes_from(range(len(forks)))
    groups.add_edges_from(cKDTree(forks).query_pairs(4))
    print("junctions",nx.number_connected_components(groups))
    print('floor',mask.sum(),mask.mean(),'components',ndi.label(mask)[1],
          'eroded components',ndi.label(d>=2)[1],'halls',len(centres),
          'ends',len(ends),'junction pixels',len(forks),'max radius',d.max(),
          'loops',ndi.label(~mask,structure=np.ones((3,3)))[1]-1)
    return d,centres,ends,forks


def bake(seed):
    from skimage.graph import route_through_array
    mask = draw(seed)
    d, halls, ends, forks = analyse(mask)
    assert .6 < mask.mean() <= .8 and ndi.label(d>=2)[1] == 1

    def nearest(points, x, y):
        return min(points, key=lambda p: (p[0]-y)**2 + (p[1]-x)**2)

    start = nearest(np.argwhere(d>=4),94,87)
    cost = np.where(mask, 1 + 8/np.maximum(d,1)**2, np.inf)
    def path(end):
        cells, _ = route_through_array(cost, tuple(start), tuple(end), fully_connected=False)
        return {"cells":[int(y*N+x) for y,x in cells]}

    route = dict(target="third",a=path(nearest(halls,17,30)),b=path(nearest(halls,176,166)))
    tiles = []
    for value,run in groupby(mask.ravel()):
        tiles.extend((len(list(run)),int(value)))
    layer = dict(schema="dolya.layer/1",width=N,height=N,step_m=2.5,order="east,south",
                 materials=["Rock","Floor","Water","Drop","Rift"],origin_cell=[0,0],
                 config=dict(Seed=seed),map_id="tunnels10",tiles=tiles,routes=[route])
    (ROOT/"tunnels.json").write_text(json.dumps(layer,separators=(",",":"))+"\n")
    for p in (start, nearest(forks,125,124), nearest(ends,70,42), halls[0], nearest(halls,164,45)):
        print("cell",list(map(int,p[::-1])), "metres", (np.array(p[::-1])+.5)*2.5)


if __name__ == "__main__":
    bake(SEED)
