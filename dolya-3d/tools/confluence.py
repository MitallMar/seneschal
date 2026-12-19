"""Cavern14: vary the links while keeping the eight Cavern13 halls fixed."""
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

import meanders as base
from meanders import HALLS, SEED, curve

# Reuse both AB paths, two outside BC paths, lower CD path and both CH paths.
# Lowercase names are real Y junctions, never hidden inside a chamber.
FORKS = {"u":(132,53), "v":(131,33), "w":(25,106),
         "x":(163,106), "y":(158,132)}
LINKS = [
    base.LINKS[i] for i in (0,1,2,3,5,12,13)
] + [
    ("BC",[(81,122),(85,114),(84,102)]),
    ("Du",[(133,71),(123,65),(125,56)]),
    ("Du",[(167,67),(171,56),(157,48),(145,47)]),
    ("uv",[(134,43)]),
    ("vE",[(128,18),(140,9),(153,14)]),
    ("vE",[(143,34),(154,36)]),
    ("Bw",[(44,129),(34,117)]),
    ("wF",[(10,111),(7,99),(15,88),(18,77)]),
    ("wF",[(40,104),(36,91),(32,76)]),
    ("Dx",[(150,93),(150,102)]),
    ("Dx",[(166,79),(177,85),(176,95)]),
    ("xy",[(166,117),(160,124)]),
    ("yG",[(142,122),(134,133),(138,147)]),
    ("yG",[(180,124),(190,133),(185,142),(171,150)]),
]
DENS = list(base.DENS)
DENS[4] = [(106,49),(118,44),(120,24),(112,8)]
DENS[5] = [(171,56),(187,66),(190,81)]
DENS[6] = [(187,66),(192,53),(193,42)]
DENS[7] = [(15,88),(22,95),(28,94)]
DENS[8] = [(150,102),(141,110),(134,115)]
BYPASSES = base.BYPASSES
NODES = {k:p[:2] for k,p in HALLS.items()} | FORKS


def draw():
    paths = [curve([NODES[a],*points,NODES[b]]) for (a,b),points in LINKS]
    paths.extend(curve(points) for points in DENS+BYPASSES)
    return base.render(paths,DENS)

# Pair -> mouth counts at both ends of each connected gallery.
EXPECTED = {"AB":[(1,1)]*2, "BC":[(1,1)]*3, "CD":[(1,1)], "DE":[(2,2)],
            "BF":[(1,2)], "DG":[(2,2)], "CH":[(1,1)]*2}


def topology(floor,rooms):
    assert ndi.label(floor)[1]==1
    sections,n = ndi.label(floor & (rooms==0))
    links,ends = {},{}
    for h in range(1,9):
        assert ndi.label(floor & (rooms==h))[1]==1
    for i in range(1,n+1):
        m = sections==i
        mouths = {}
        for h,name in enumerate(HALLS,1):
            rim = m & ndi.binary_dilation(floor & (rooms==h))
            if rim.any():
                mouths[name] = ndi.label(rim,np.ones((3,3)))[1]
        pair = "".join(mouths)
        links.setdefault(pair,[]).append(i)
        ends.setdefault(pair,[]).append(tuple(mouths.values()))
    print("mouths by connected gallery",ends)
    assert ends==EXPECTED
    # Sever the common passage midway. The two sides must separate.
    scale = len(floor)//base.N
    for pair,x,y in [("DE",134,43),("DG",166,117),("BF",34,117)]:
        m = sections==links[pair][0]
        m[(y-3)*scale:(y+4)*scale,(x-3)*scale:(x+4)*scale] = False
        labels,count = ndi.label(m)
        assert count==2,(pair,count)
        sides = []
        for name in pair:
            rim = m & ndi.binary_dilation(floor & (rooms==list(HALLS).index(name)+1))
            sides.append(set(labels[rim]))
        assert sides[0].isdisjoint(sides[1])
    return sections,links


def bake():
    layer,rooms,paths,pockets = draw()
    assert [ndi.label(layer==t)[1] for t in (1,2,3,4)]==[1,3,3,2]
    sections,links = topology(layer==1,rooms)
    counts = {k:sum(k in edge for edge,_ in LINKS) for k in HALLS}
    base.save(layer,rooms,paths,pockets,sections,links,DENS,counts,
              "confluence","confluence14",[[0,0,0,0],[1,2,0,0]],
              via=([(65,123),(9,140)],[(56,171),(34,143)]))


def verify(directory):
    _,rooms,paths,pockets = draw()
    blocked = np.fromfile(directory/"blocked.bin",dtype=np.uint8).reshape(600,600)
    topology(blocked==0,rooms.repeat(3,0).repeat(3,1))
    junctions = list(FORKS.values())+[p[0] for p in DENS+BYPASSES]+[p[-1] for p in BYPASSES]
    base.widths(directory,rooms,paths,pockets,junctions)


if __name__=="__main__":
    import sys
    if len(sys.argv)>1:
        verify(Path(sys.argv[1]))
    else:
        bake()
