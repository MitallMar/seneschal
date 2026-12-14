"""Внешний Python с NumPy и SciPy. Измеряем ошибку высоты в исходных точках XY."""
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import maximum_filter
from scipy.spatial import Delaunay

folder = Path(sys.argv[1])
assert folder.name=='Mill-v13' and not folder.is_symlink()
source = np.load(folder/'original.npz',allow_pickle=False)
xyz,attr,cells = (source[k] for k in ('xyz','values','cells'))
xy = np.rint((xyz[:,:2]+[33,-6])/.04).astype('i')
assert np.max(abs(xy*.04- [33,-6]-xyz[:,:2]))<.000003
x,y = xy.T
edge,press,rut,tone,ridge = attr.T
# Защитить видимую часть и полосу прозрачности. Граничные точки исходной сетки
# фиксируют невыпуклый контур при триангуляции в целочисленных координатах.
border = np.bincount(cells.ravel())<4
assert edge[border].min()>.42
keep = border | ((x%7==0)&(y%7==0))
active = edge<=.56
z = xyz[:,2]
values = np.column_stack([z,edge,press,rut,tone,ridge])
sensitive = (rut>.045)|(ridge>.055)
tol = np.where((xyz[:,0]<-21.7)|(edge>-.05),.0032,.0055)
tol = np.where(sensitive,.0022,tol)
grid = np.zeros((x.max()+1,y.max()+1))
grid[x[cells[:,0]],y[cells[:,0]]] = 1

for step in range(24):
    index = np.flatnonzero(keep)
    tri = Delaunay(xy[index])
    missing = np.flatnonzero(~keep & active)
    region = tri.find_simplex(xy[missing])
    assert min(region)>=0
    t = tri.transform[region]
    ab = np.einsum('ijk,ik->ij',t[:,:2],xy[missing]-t[:,2])
    weights = np.column_stack([ab,1-ab.sum(axis=1)])
    faces = index[tri.simplices]
    estimate = np.einsum('ij,ijk->ik',weights,values[faces[region]])
    diff = np.abs(estimate-values[missing])
    scores = diff/np.array([1.,.073,.16,.098,.126,.185])
    scores[:,0] /= tol[missing]
    scores[edge[missing]<-.55,1] = 0
    error = scores.max(axis=1)
    print(step,len(index),'bad',sum(error>1),'max',error.max(),flush=True)
    if error.max()<=1:
        break
    local = np.zeros_like(grid)
    a,b = xy[missing].T
    local[a,b] = error
    top = maximum_filter(local,size=5 if step<2 else 3)
    keep[missing[(error>1)&(error==top[a,b])]] = True
else:
    raise RuntimeError('Не достигнут допуск')

# Центр треугольника внутри исходного пятна. Удалять только полностью прозрачное.
center = xy[faces].mean(axis=1).astype('i')
inside = grid[center[:,0],center[:,1]]==1
faces = faces[inside & (edge[faces].min(1)<=.49)]
ids,lookup = np.unique(faces.ravel(),return_inverse=True)
new = lookup.reshape(-1,3).astype('i')
print('RESULT',len(ids),len(new),flush=True)
np.savez(folder/'thin.npz',ids=ids,faces=new)
