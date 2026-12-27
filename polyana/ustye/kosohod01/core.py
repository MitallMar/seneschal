"""Inputs and motion contract. Internal surface coordinates are Blender millimetres."""
from pathlib import Path
import hashlib, json, struct
import numpy as np

HERE = Path(__file__).resolve().parent
SCALE = {'K01': 1.5, 'F03': 1.38, 'F01': 1.}
ROT = np.array([[1.,0,0],[0,0,1],[0,-1,0]])
DT = {5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}
WIDTH = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}

def read(f):
    return json.loads(Path(f).read_text(encoding='utf-8-sig'))

def write(f, v):
    Path(f).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')

def digest(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()

def source(work, key, tag='glb'):
    base = work/'input'/key
    r, = [v for v in read(base/'selection.json')['files'] if v['slot']==tag]
    f=base/r['path']
    assert digest(f)==r['sha256']
    return f

def decode(f):
    raw=Path(f).read_bytes()
    magic,rev,length,size,kind=struct.unpack_from('<4sIII4s',raw)
    assert (magic,rev,length,kind)==(b'glTF',2,len(raw),b'JSON')
    sz,flag=struct.unpack_from('<I4s',raw,20+size)
    assert flag==b'BIN\0' and size+sz+28==length
    return json.loads(raw[20:20+size]),raw[28+size:]

def buf(g,raw,i):
    a=g['accessors'][i]
    v=g['bufferViews'][a['bufferView']]
    assert 'byteStride' not in v and 'sparse' not in a
    return np.frombuffer(raw,DT[a['componentType']],a['count']*WIDTH[a['type']],
                         v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)

def bones(g):
    ids=g['skins'][0]['joints']
    names=[g['nodes'][i]['name'] for i in ids]
    parent=[next((j for j,i in enumerate(ids) if child in g['nodes'][i].get('children',[])),-1) for child in ids]
    assert len(names)==len(set(names))==34 and names[0]=='root'
    return names,parent

def schedule(f,key):
    g,_=decode(f)
    clips={}
    for anim in g['animations']:
        end={round(g['accessors'][s['input']]['max'][0]*30) for s in anim['samplers']}
        kind=anim['name'].split('_')[-1]
        assert len(end)==1 and len(anim['channels'])==102
        dx={'Sidestep':-.32,'Brake':-.32*.4*2/3}.get(kind,0.)
        clips[anim['name']]=dict(keys=end.pop()+1,dx=dx,curve='cubic' if kind=='Brake' else 'linear')
    return dict(key=key,scale=SCALE[key],sha256=digest(f),clips=clips)

def tr(a):
    return a.swapaxes(-1,-2)

def mv(a,b):
    return (a@b[...,None])[...,0]

def norm(x):
    return np.linalg.norm(x,axis=-1)

def unit(x):
    return x/np.maximum(norm(x)[...,None],1e-12)

def arrays(folder,tag):
    """Use actual Godot transforms. Keep the parent path separate from skin motion."""
    cfg=read(folder/'stage/plan.json')
    meta=cfg['models'][tag]
    glb=folder/'stage'/(tag+'.glb')
    assert digest(glb)==meta['sha256']
    info=read(folder/'measured.json')[tag]
    data=np.fromfile(folder/(tag+'.bin'),dtype='<f4').astype(float)
    names=cfg['names']
    total=len(names)
    inv=data[:total*12].reshape(total,4,3)
    off=total*12
    n=info['vertices']
    geo=data[off:off+n*4].reshape(-1,4)
    off+=n*4
    idx=geo[:,3].astype(int)
    assert set(idx)==set(range(1,34))
    clips={}
    for label,rec in info['clips'].items():
        spec=meta['clips'][label]
        n=rec['n']
        assert n==4*spec['keys']-3 and abs((n-1)/120-rec['duration'])<1e-5
        raw=data[off:off+n*12*(total+1)].reshape(n,total+1,4,3)
        off+=raw.size
        s=meta['scale']
        u=np.linspace(0,1,n)
        t=(1.5*u-.5*u**3 if spec['curve']=='cubic' else u)
        path=np.outer(t,[spec['dx']*1000,0.,0.])
        assert np.max(abs(raw[:,0,:3]-np.eye(3)*s))<2e-6
        assert norm(raw[:,0,3]@ROT*1000-path*s).max()<.001
        rot=ROT.T@tr(raw[:,1:,:3])
        pos=raw[:,1:,3]@ROT*1000
        D=rot@tr(inv[:,:3])@ROT
        P=pos+mv(rot,inv[:,3])*1000
        clips[label]=dict(R=rot,B=pos,D=D,P=P,path=path)
    assert off==data.size
    return names,geo[:,:3]@ROT*1000,idx,clips

def pose(a,i,x,owner):
    return x@a['D'][i,owner].T+a['P'][i,owner]
