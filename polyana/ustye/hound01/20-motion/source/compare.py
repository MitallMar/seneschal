"""Compare animation data bytes across three independently bound meshes."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import math
folder=Path(sys.argv[1])
def clips(tier):
    p=folder/tier
    raw=(p/'Hound.glb').read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+n])
    data=memoryview(raw)[28+n:]
    def accessor(index):
        a=doc['accessors'][index]
        view=doc['bufferViews'][a['bufferView']]
        assert a['componentType']==5126 and 'byteStride' not in view
        start=view.get('byteOffset',0)+a.get('byteOffset',0)
        size=4*a['count']*{'MAT4':16,'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
        result=data[start:start+size].tobytes()
        assert len(result)==size and all(math.isfinite(x[0]) for x in struct.iter_unpack('<f',result))
        return result
    h=hashlib.sha256()
    joints=[doc['nodes'][i]['name'] for i in doc['skins'][0]['joints']]
    assert len(set(joints))==32
    h.update(' '.join(joints).encode())
    h.update(accessor(doc['skins'][0]['inverseBindMatrices']))
    count=0
    for a in doc['animations']:
        h.update(a['name'].encode())
        for c in a['channels']:
            target=c['target']
            key=(doc['nodes'][target['node']]['name'],target['path'])
            h.update(str(key).encode())
            s=a['samplers'][c['sampler']]
            assert s.get('interpolation','LINEAR')=='LINEAR'
            for k in ('input','output'):h.update(accessor(s[k]))
            count+=doc['accessors'][s['input']]['count']
    meta=json.loads((p/'motion.json').read_text())
    checks=json.loads((p/'measured.json').read_text())
    tri=sum(doc['accessors'][prim['indices']]['count']//3 for m in doc['meshes'] for prim in m['primitives'])
    max_slip=max((m['slip_mm'][0],k) for k,m in checks.items())
    min_floor=min((m['floor_mm'][0],k) for k,m in checks.items())
    print(tier,'tri',tri,'joints',len(joints),'animations',len(doc['animations']),'keys',count,'skid mm',max_slip,'floor mm',min_floor,h.hexdigest())
    return meta['clips'],h.digest()

A=clips('H')
for k in 'ML':assert clips(k)==A,k
print('M2_MOTION_LODS_MATCH')
