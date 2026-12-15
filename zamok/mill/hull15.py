"""Внешний Python + SciPy. Выбор опорных вершин по каждому камню v14."""
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import ConvexHull

out = Path(sys.argv[1])
assert out.name=='Mill-v15' and not out.is_symlink()
src = np.load(out/'original.npz',allow_pickle=False)
p = src['xyz'].astype(float)
blocks = src['blocks']
tri = src['tri']
parts = np.split(np.arange(len(p)),np.flatnonzero(np.diff(blocks))+1)
assert len(parts)==1342


def reduce(a):
    # Для очень тонких обломков учитывать их собственную толщину.
    span = np.ptp(a,axis=0)
    # Вокруг гнезда сохранить подрезку и тонкие пластинки.
    opening = (a[:,1].max()>2.8 and a[:,0].max()>.81 and a[:,0].min()<1.89
               and a[:,2].max()>1.5)
    factor = np.clip(.11/span,1,16)
    a = a*factor
    # Начать с габарита по шести направлениям, добирать вершины там, где
    # плоскость грани сильнее всего отступает от камня.
    chosen = np.unique(np.r_[a.argmin(0),a.argmax(0)])
    tol = min(.0055,np.ptp(a,axis=0).max()*.024)
    if opening:
        tol *= .5
    while True:
        hull = ConvexHull(a[chosen])
        gap = a@hull.equations[:,:3].T+hull.equations[:,3]
        peak = gap.max(axis=0)
        if peak.max()<=tol:
            break
        add = np.unique(gap.argmax(axis=0)[peak>max(tol,peak.max()*.65)])
        chosen = np.union1d(chosen,add)
    ids = chosen[hull.simplices]
    u,v,w = a[ids].transpose(1,0,2)
    flip = (np.cross(v-u,w-u)*hull.equations[:,:3]).sum(1)<0
    ids[flip] = ids[flip,::-1]
    # При вогнутой форме уточнить сетку на лучах от центра камня.
    a = a/factor
    center = a[chosen].mean(0)
    rays = a-center
    depth = np.linalg.norm(rays,axis=1)
    direction = rays/depth[:,None]
    def radial_error(f):
        inv = np.linalg.inv(rays[f])
        terms = np.einsum('vi,fij->vfj',direction,inv)
        face = terms.min(axis=2).argmax(axis=1)
        coeff = terms[np.arange(len(a)),face]
        return abs(depth-1/coeff.sum(1))
    # Скалярное произведение с плоскостями выпуклой оболочки.
    normals = hull.equations[:,:3]*factor
    r = (-hull.equations[:,3]-normals@center)
    err = abs(depth-1/np.max(direction@(normals/r[:,None]).T,axis=1))
    if err.max()<.010 or opening and span.min()<.05:
        return ids,a
    outer = ids
    sphere = direction.copy()
    # На полюсах исходной параметрической сетки много почти совпадающих лучей.
    # Оставляем один отсчёт на направление, с приоритетом габаритных точек.
    extrema = np.unique(np.r_[a.argmin(0),a.argmax(0)])
    def unique_dirs(index):
        selected = np.zeros(len(a),bool)
        near = direction@direction.T > 1-.009**2/2
        for i in np.r_[extrema,index]:
            if not (near[i]&selected).any():
                selected[i] = True
        return np.flatnonzero(selected)
    chosen = unique_dirs(chosen)
    for _ in range(12):
        h = ConvexHull(sphere[chosen])
        ids = chosen[h.simplices]
        u,v,w = rays[ids].transpose(1,0,2)
        flip = (np.cross(v-u,w-u)*u).sum(1)<0
        ids[flip] = ids[flip,::-1]
        err = radial_error(ids)
        if err.max()<=.009:
            break
        new = unique_dirs(np.r_[chosen,np.flatnonzero(err>.009)])
        if len(new)==len(chosen):
            break
        chosen = new
    # При острых складках и малой глубине впадин оставить внешнюю оболочку.
    u,v,w = a[ids].transpose(1,0,2)
    n = np.cross(v-u,w-u)
    n /= np.linalg.norm(n,axis=1)[:,None]
    edges = np.sort(ids[:,[[0,1],[1,2],[2,0]]].reshape(-1,2))
    i,j = np.lexsort(edges.T).reshape(-1,2).T//3
    fold = (n[i]*n[j]).sum(1).min()
    inset = -((rays@normals.T-r)/np.linalg.norm(normals,axis=1)).max(axis=1).min()
    if fold<-.45 and inset<.012 and span.min()>.04:
        return outer,a
    return ids,sphere*np.mean(depth)


def charts(p,f,k,real):
    # Выпуклые блоки. Проекция обращённых в одну сторону граней однозначна.
    a,b,c = p[f].transpose(1,0,2)
    normals = np.cross(b-a,c-a)
    area = np.linalg.norm(normals,axis=1)
    print('AREA',area.min()/2,'TINY',sum(area<2e-12))
    assert min(area)>2e-12
    axis = abs(normals).argmax(axis=1)
    direction = axis*2+(normals[np.arange(len(f)),axis]<0)
    key = 6*k+direction
    uv = np.empty((len(f),3,2))
    order = np.argsort(key,kind='stable')
    boxes = []
    for group in np.split(order,np.flatnonzero(np.diff(key[order]))+1):
        dim = axis[group[0]]
        u,v = (dim+1)%3,(dim+2)%3
        xy = p[f[group]][:,:,[u,v]].copy()
        if direction[group[0]]%2:
            xy[:,:,0] *= -1
        if np.ptp(xy[:,:,0])<np.ptp(xy[:,:,1]):
            xy = xy[:,:,::-1]*[1,-1]
        xy -= xy.min(axis=(0,1))
        block = real[parts[k[group[0]]]]
        side = 1 if direction[group[0]]%2==0 else -1
        if len(block)==8:
            xy *= .23
        elif block[:,2].max()<.05 or (dim<2 and side*block[:,dim].mean()<-2.7):
            xy *= .44
        elif dim==2:
            xy *= .58
        uv[group] = xy
        boxes.append((*xy.max(axis=(0,1)),group))
    boxes.sort(key=lambda t:-t[1])
    size = 4096
    def layout(scale):
        x=y=h=0
        result = []
        for w,d,g in boxes:
            width,height = int(np.ceil(w*scale))+11,int(np.ceil(d*scale))+11
            if x+width>size:
                y+=h
                x=h=0
            if width>size or y+height>size:
                return None
            result.append((g,x+5.5,y+5.5))
            x+=width
            h=max(h,height)
        return result
    scale = next(i for i in range(320,30,-2) if layout(i))
    uv *= scale
    for g,x,y in layout(scale):
        uv[g] += [x,y]
    print('CHARTS',len(boxes),'px/m',scale)
    return (uv/size).astype('f'),key


virtual = p.copy()
faces = []
for i,ids in enumerate(parts):
    assert (blocks[ids]==i).all()
    if len(ids)==8:
        faces.append(tri[blocks[tri[:,0]]==i])
    else:
        local,virtual[ids] = reduce(p[ids])
        faces.append(ids[local])
f = np.vstack(faces)
block = blocks[f[:,0]]
uv,chart = charts(virtual,f,block,p)
ids,inv = np.unique(f.ravel(),return_inverse=True)
print('OUTPUT',len(ids),len(f))
np.savez(out/'model.npz',ids=ids,faces=inv.reshape(-1,3).astype('i'),uv=uv,chart=chart,block=block)
