"""One-way export of bind data. No node TRS or animation data in the output."""
import hashlib
import json
import struct
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
CAT = HERE.parents[2] / 'library/catalog/DI-0001.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified(work, slot):
    catalog = json.loads(CAT.read_text(encoding="utf-8-sig"))
    assert catalog['id'] == 'DI-0001'
    version = next(v for v in catalog['versions'] if v['rev'] == 'v11')
    item = next(f for f in version['files'] if f['slot'] == slot)
    path = work / 'input' / Path(item['path']).name
    if sha(path) != item['sha256']:
        raise ValueError(f'wrong DI-0001@v11 {slot}')
    return path


def read_glb(path):
    f = path.read_bytes()
    magic, version, length, n, typ = struct.unpack_from('<4sIII4s', f)
    assert (magic, version, length, typ) == (b'glTF', 2, len(f), b'JSON')
    doc = json.loads(f[20:20+n])
    assert f[24+n:28+n] == b'BIN\0'

    def array(i):
        a = doc['accessors'][i]
        view = doc['bufferViews'][a['bufferView']]
        cols = dict(SCALAR=1, VEC3=3, VEC4=4, MAT4=16)[a['type']]
        t = np.dtype({5121:'u1', 5123:'<u2', 5125:'<u4', 5126:'<f4'}[a['componentType']])
        assert not a.get('normalized') and 'sparse' not in a and view['buffer'] == 0
        start = 28+n+view.get('byteOffset', 0)+a.get('byteOffset', 0)
        return np.ndarray((a['count'], cols), dtype=t, buffer=f, offset=start,
                          strides=(view.get('byteStride', t.itemsize*cols), t.itemsize)).copy()
    return doc, array


def neutral(work):
    doc, array = read_glb(verified(work, 'glb'))
    skin, = doc['skins']
    mesh, = doc['meshes']
    p, = mesh['primitives']
    att = p['attributes']
    joints = skin['joints']
    nodes = doc['nodes']
    names = np.array([nodes[i]['name'] for i in joints])
    parent = np.full(len(joints), -1)
    for k,i in enumerate(joints):
        for j in nodes[i].get('children', []):
            parent[joints.index(j)] = k
    assert (parent < np.arange(len(parent))).all() and (parent < 0).sum() == 1
    inv = array(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(float)
    xyz = array(att['POSITION']).astype(float)
    faces = array(p['indices']).reshape(-1,3).astype(np.int32)
    ids = array(att['JOINTS_0']).astype(int)
    weights = array(att['WEIGHTS_0']).astype(float)
    assert abs(weights.sum(1)-1).max() < 1e-5 and (weights >= 0).all()
    weights /= weights.sum(1,keepdims=True)
    data = dict(names=names,parent=parent,inv=inv,xyz=xyz,faces=faces,ids=ids,weights=weights)
    np.savez(work/'bind.npz', **data)
    bind = np.linalg.inv(inv)
    print('axes XYZ, mm', np.round([xyz.min(0)*1000,xyz.max(0)*1000]).astype(int))
    print('max non-rigidity',abs(bind[:,:3,:3].transpose(0,2,1)@bind[:,:3,:3]-np.eye(3)).max())
    owner = ids[np.arange(len(xyz)),weights.argmax(1)]
    for i,name in enumerate(names):
        x = xyz[owner==i]*1000
        coords = np.rint(bind[i,:3,3]*1000).astype(int)
        print(f'{name:9}',coords,len(x),np.rint([x.min(0),x.max(0)]).astype(int).ravel() if len(x) else '')
    _,unique = np.unique(xyz,axis=0,return_inverse=True)
    edges = unique[faces][:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    _,counts = np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    print('welded xyz / edge incidences',unique.max()+1,np.unique(counts,return_counts=True))


if __name__ == '__main__':
    neutral(Path(sys.argv[1]))
