"""Check indexed triangles saved by form.py or skin.py (coordinates in mm)."""
import argparse
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

p = argparse.ArgumentParser()
p.add_argument('file')
p.add_argument('--parts', type=int, default=1)
args = p.parse_args()
with np.load(args.file, allow_pickle=False) as data:
    v, f = data['V'], data['F']
    for key in ('C', 'N'):
        if key in data:
            attr = data[key]
            if len(attr) != len(v) or not np.isfinite(attr).all():
                raise ValueError(key)
if any(a.ndim != 2 or a.shape[1] != 3 or not len(a) for a in (v, f)):
    raise ValueError("Expected nonempty Nx3 arrays")
if not np.isfinite(v).all() or f.dtype.kind not in 'iu' or f.min() < 0 or f.max() >= len(v):
    raise ValueError("Invalid vertex or index")
tri = v[f].astype('d')
cross = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
flat = int((np.linalg.norm(cross, axis=1) <= 1e-12).sum())
del tri, cross
i, j = f.ravel(), np.roll(f, -1, axis=1).ravel()
graph = coo_matrix((np.ones(len(i), dtype='i'), (i,j)), shape=(len(v),len(v))).tocsr()
parts, labels = connected_components(graph, directed=False)
edges = (graph + graph.T).data
boundary = int((edges == 1).sum()//2)
over = int((edges > 2).sum()//2)
wrong = int((graph.data > 1).sum())
print(args.file, len(v), 'V', len(f), 'F', 'mm', np.ptp(v,axis=0).round(3))
print('parts', parts, 'largest', sorted(np.bincount(labels),reverse=True)[:5],
      'boundary', boundary, 'overused', over, 'repeated_direction', wrong, 'flat', flat)
raise SystemExit(int(parts != args.parts or any((boundary,over,wrong,flat))))
