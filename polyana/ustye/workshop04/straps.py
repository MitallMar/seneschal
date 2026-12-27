"""Reuse fitted 03 supports. Preserve all component boundaries (including fitting overlaps)."""
import numpy as np
from shared import *

def components(v,f):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    # Weld only identical export coordinates within a material, not across the whole item.
    pts,idx=np.unique(v,axis=0,return_inverse=True)
    faces=idx.reshape(-1)[f]
    x,y=faces.ravel(),np.roll(faces,1,axis=1).ravel()
    graph=coo_matrix((np.ones(len(x)),(x,y)),shape=(len(pts),)*2)
    _,labels=connected_components(graph,directed=False)
    for label in sorted(set(labels[x])):
        selected=faces[labels[faces[:,0]]==label]
        use,inv=np.unique(selected,return_inverse=True)
        a,b=pts[use],inv.reshape(-1,3)
        volume=(a[b[:,0]]*np.cross(a[b[:,1]],a[b[:,2]])).sum()/6
        require(abs(volume)>1.e-13,'degenerate assembly')
        yield a,b if volume>0 else b[:,::-1]

def split(path):
    g=Glb(path)
    for obj in g.j['meshes']:
        for p in obj['primitives']:
            col=g.j['materials'][p['material']]['name']
            v=g.arr(p['attributes']['POSITION'])@YUP.T
            f=g.arr(p['indices']).reshape(-1,3)
            for i,(pts,faces) in enumerate(components(v,f)):
                name=f"{col}_{obj['name']}{i:03}"
                if col=='Suede' and obj['name'] in ('Elbow','Wrist'):
                    # Unfold the hidden side of the folded cushion. Keep its extremal points.
                    from scipy.spatial import ConvexHull
                    hull=ConvexHull(pts)
                    faces=hull.simplices.copy()
                    a,b,c=pts[faces].transpose(1,0,2)
                    reverse=(np.cross(b-a,c-a)*hull.equations[:,:3]).sum(1)<0
                    faces[reverse]=faces[reverse,::-1]
                    ids,inv=np.unique(faces,return_inverse=True)
                    pts,faces=pts[ids],inv.reshape(-1,3)
                data=''.join('v %.9f %.9f %.9f\n'%tuple(q) for q in pts)
                data+=''.join('f %d %d %d\n'%tuple(q+1) for q in faces)
                yield name,data
def export(path,dest):
    stock={}
    dest.mkdir(exist_ok=True,parents=True)
    for name,data in split(path):
        require(name.isidentifier() and name not in stock,'part name collision')
        (dest/(name+'.obj')).write_text(data,'ascii',newline='\n')
        stock[name]='load("'+dest.name+'/'+name+'.obj") | flat()'
    return stock
