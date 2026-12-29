"""Make a local offline viewer. Neither its mesh data nor its frames go into Git."""
import base64
import json
from pathlib import Path
import sys
import numpy as np
from surface import Surface
from model import Model, ZONES


def pack(a,t='f4'):
    return base64.b64encode(np.ascontiguousarray(a,dtype=t).tobytes()).decode('ascii')


def build(w):
    m,s = Model(w),Surface(w)
    first = np.load(w/'pieces.npz')['first']
    bind = np.load(w/'bind.npz')
    meta = json.loads((w/'timeline.json').read_text())
    src = dict(np.load(w/'play.npz'))
    controls = dict(np.load(w/'forecast.npz'))
    ids = controls['ids'].tolist()
    data = dict(x=pack(s.x),tri=pack(np.load(w/'pieces.npz')['f'],'u2'),
                part=pack(s.part,'i1'),ids=pack(bind['ids'][first],'u1'),
                weights=pack(bind['weights'][first]),c=m.c.tolist(),r=m.radii.tolist(),
                bone=m.bone.tolist(),names=m.names,bpart=m.part.tolist(),
                cases={})

    def add(name,a,index,z):
        delta = a['d'][index]
        points = []
        best = []
        for i,k in enumerate(index):
            h = s.tree.hits(s.pose(delta[i]))
            label,ex = s.label(h)
            pick = h[(label==z)&~ex]
            points.append(dict(x=pack(pick[:,4:]),count=len(pick),mm=round(float(pick[:,2].sum())*1000,1)))
            worst = a['pair'][k,:,z]
            best.append(np.stack([m.i[worst],m.j[worst]],axis=1).tolist())
        data['cases'][name] = dict(zone=ZONES[z],d=pack(delta[:,:,:3,:]),points=points,
            best=best,mm=(1000*a['depth'][index,:,z]).round(3).tolist(),
            flags=a['flag'][index].tolist(),hold=a['hold'][index].tolist() if 'hold' in a else None)

    for name,z in [('runTrot',17),('start',14),('miss',18),('run',14),('leapLeft360',9)]:
        start,n,_ = meta['offsets'][name]
        add(name,src,np.arange(start,start+n),z)
    for which in ('both','R'):
        add(which,controls,[0]+[ids.index(f'F.{which}.{k}') for k in range(1,21)],13)
    # Shoulder first, elbow second. Both sampled at 10 degrees.
    add('arm',controls,[ids.index(f'FR.{i}.{j}') for i in range(-80,81,10)
                        for j in range(-100,121,10)],9)
    s.tree.close()
    raw = json.dumps(data,separators=(',',':'),allow_nan=False)
    (w/'geometry.js').write_text('const D='+raw+';',encoding='utf8')
    (w/'index.html').write_bytes(Path(__file__).with_name('viewer.html').read_bytes())
    print('offline cases',len(data['cases']),'bytes',len(raw))


if __name__=='__main__':
    build(Path(sys.argv[1]))
