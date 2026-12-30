"""Separate overlapping panels at existing UV boundaries. The index buffers never change."""
import hashlib, json, struct, sys
from pathlib import Path
import cv2, igl, numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components

PIN = 'e585368a65d9f81987ed7171fc3cc5d52234de8605724a484eba357b602b4b01'
PANEL = (0, 2, 3, 8, 9)
SHAPE = {'body': (2048, 2048), 'cases': (2048, 3072)}
PAD = 9

def read(path):
    b = path.read_bytes()
    assert hashlib.sha256(b).hexdigest() == PIN
    size = struct.unpack_from('<I', b, 12)[0]
    return json.loads(b[20:20+size]), b[28+size:]

def vertices(doc, data, i):
    def arr(index):
        a = doc['accessors'][index]
        view = doc['bufferViews'][a['bufferView']]
        k = {'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'SCALAR': 1}[a['type']]
        assert 'byteStride' not in view and not a.get('byteOffset')
        return np.frombuffer(data, {5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],
                             a['count']*k, view.get('byteOffset', 0)).reshape(-1, k)
    p, = doc['meshes'][i]['primitives']
    return {k: arr(a) for k,a in p['attributes'].items()}, arr(p['indices']).reshape(-1,3)

def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1.e-16)

def flatten(p, t):
    # Pin a distant pair on the boundary. All fitted charts have consistent orientation.
    b = igl.boundary_loop(t)
    far = lambda x: b[np.argmax(np.linalg.norm(p[b]-x, axis=1))]
    a = far(p.mean(0))
    y, _ = igl.lscm(p, t, np.array([a, far(p[a])], np.int64), np.array([[0.,0.],[1.,0.]]))
    area = np.linalg.norm(np.cross(p[t[:,1]]-p[t[:,0]], p[t[:,2]]-p[t[:,0]]), axis=1)
    det = np.linalg.det(y[t[:,1:]]-y[t[:,:1]])
    assert np.min(det) > 0
    y *= (area.sum()/det.sum())**.5
    angle = np.deg2rad(cv2.minAreaRect(y.astype('f'))[2])
    c, s = np.cos(angle), np.sin(angle)
    y = y @ np.array([[c,-s],[s,c]])
    if np.ptp(y[:,0]) < np.ptp(y[:,1]):
        y = y[:,::-1]*[1,-1]
    return y-y.min(0)

def pack(shapes, name, scale):
    # MaxRects, short-side fit. Keep a gutter for mipmaps on both sides.
    free = [(0,0,*SHAPE[name])]
    items = []
    for i, ids, y, density in shapes:
        shape = y * (scale*density)
        w,h = map(int,np.ceil(shape.max(0))+2*PAD)
        items.append((w,h,i,ids,shape))
    result = []
    for w,h,i,ids,shape in sorted(items,key=lambda q:(-q[0],-q[1])):
        fits = []
        for l,b,r,t in free:
            for a,d,rot in [(w,h,False),(h,w,True)]:
                x,z = r-l-a, t-b-d
                if min(x,z) >= 0:
                    fits.append((min(x,z),max(x,z),l,b,l+a,b+d,rot))
        if not fits:
            return None
        _,_,x1,y1,x2,y2,rot = min(fits)
        if rot:
            shape = shape[:,::-1]*[-1,1]
            shape -= shape.min(0)
        result.append((i,ids,shape+[x1+PAD,y1+PAD]))
        remain = set()
        for l,b,r,t in free:
            if l>=x2 or r<=x1 or b>=y2 or t<=y1:
                remain.add((l,b,r,t))
            else:
                if x1>l: remain.add((l,b,x1,t))
                if x2<r: remain.add((x2,b,r,t))
                if y1>b: remain.add((l,b,r,y1))
                if y2<t: remain.add((l,y2,r,t))
        free = [(l,b,r,t) for l,b,r,t in sorted(remain)
                if not any(i0<=l and j0<=b and i1>=r and j1>=t and
                           (i0,j0,i1,j1)!=(l,b,r,t) for i0,j0,i1,j1 in remain)]
    return result

def tangent_frame(x, f, n, uv):
    p,q,r = x[f].transpose(1,0,2)
    a,b,c = uv[f].transpose(1,0,2)
    du = (q-p)*(c-a)[:,1:2] - (r-p)*(b-a)[:,1:2]
    # Coordinates are already in glTF convention (V points down).
    out = np.zeros_like(n)
    for k in range(3):
        v,w,z = np.roll(x[f],-k,axis=1).transpose(1,0,2)
        angle = np.arccos(np.clip(np.sum(unit(w-v)*unit(z-v),axis=1),-1,1))
        np.add.at(out, f[:,k], unit(du)*angle[:,None])
    return unit(out - n*np.sum(n*out,axis=1,keepdims=True))

def run(src, base, out):
    doc, data = read(src)
    shapes = {k:[] for k in SHAPE}
    parts = {}
    out.mkdir()
    for i in PANEL:
        attrs, f = vertices(doc,data,i)
        name = doc['meshes'][i]['name']
        mask,rest,soft = np.fromfile(base/(name+'.bin'),'<f4').reshape(3,-1,3)
        x = attrs['POSITION'].astype(float)*1000
        assert np.isfinite(mask).all() and len(mask)==len(x)
        graph = sparse.coo_matrix((np.ones(f.size),(f.ravel(),np.roll(f,1,1).ravel())),shape=(len(x),len(x)))
        _,label = connected_components(graph,directed=False)
        active = np.bincount(label,weights=mask[:,0]>0)>0
        chosen = active[label]
        parts[i] = (name,attrs,x,f,chosen,soft,np.zeros((len(x),2)))
        assert (chosen[f]==chosen[f[:,:1]]).all()
        if 'Inside' not in name:
            assert np.all(attrs['COLOR_0'][chosen]==1)
        for k in np.flatnonzero(active):
            ids = np.where(label==k)[0]
            t = np.searchsorted(ids,f[label[f[:,0]]==k]).astype(np.int64)
            flat = flatten(x[ids],t)
            # Prioritize the hood and exposed faces over the recessed lining.
            density = .55 if 'Inside' in name else 1.
            if not i and not np.any(mask[ids,0]>.6): density=.75
            if not i and np.mean(rest[ids,2])>115 and np.mean(rest[ids,1])>20: density=1.30
            shapes['cases' if i else 'body'].append((i,ids,flat,density))
    report = {}
    for key, islands in shapes.items():
        for step in range(40,10,-1):
            tiles = pack(islands,key,step/10)
            if tiles:break
        assert tiles
        report[key] = dict(size=SHAPE[key],charts=len(tiles),density=step/10)
        for i,ids,y in tiles:
            parts[i][-1][ids] = y/SHAPE[key]
    for i,(name,attrs,x,f,chosen,soft,uv) in parts.items():
        tangent = attrs.get('TANGENT',np.zeros((len(x),4))).copy()
        t = f[chosen[f[:,0]]]
        tangent[chosen,:3] = tangent_frame(x,t,soft.astype(float),uv)[chosen]
        tangent[chosen,3] = 1.
        assert np.min(np.linalg.norm(tangent[:,:3],axis=1))>.9999
        assert np.min(uv[chosen])>0 and np.max(uv[chosen])<1
        np.column_stack([uv,tangent]).astype('<f4').tofile(out/(name+'.bin'))
        print(name,len(t),chosen.sum(),flush=True)
    (out/'atlas.json').write_text(json.dumps(report,indent=2),'utf8')
    print(report)
if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
