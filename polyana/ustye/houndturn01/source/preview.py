"""Standalone inspection GLB. The production clip library and world tracks stay separate."""
from pathlib import Path
import math,sys,struct,json,copy
import numpy as np
from scipy.spatial.transform import Rotation
root=Path(sys.argv[1])
raw=(root/'Hound.glb').read_bytes()
length=struct.unpack_from('<I',raw,12)[0]
doc=json.loads(raw[20:20+length])
buf=bytearray(raw[28+length:])
motion=json.loads((root/'motion.json').read_text())
native={a['name']:a for a in doc['animations']}
names=json.loads((root/'protected.json').read_text())['added']
sequence=json.loads((root/'sequence.json').read_text())
assert doc['nodes'][31]['name']=='Root' and doc['nodes'][33]=={'children':[32,31],'name':'Skeleton'}
def read(ac):
    a=doc['accessors'][ac]
    b=doc['bufferViews'][a['bufferView']]
    assert a['componentType']==5126 and 'byteStride' not in b
    off=b['byteOffset']+a.get('byteOffset',0)
    return np.frombuffer(buf,dtype='<f4',count=a['count']*int(a['type'][-1]),offset=off).reshape(a['count'],-1).astype('d')
def add(x,form):
    off=len(buf)
    buf.extend(np.asarray(x,'<f4').tobytes())
    ac=dict(bufferView=len(doc['bufferViews']),count=len(x),componentType=5126,type=form)
    if form=='SCALAR':
        ac.update(min=[float(x[0])],max=[float(x[-1])])
    doc['bufferViews'].append(dict(buffer=0,byteOffset=off,byteLength=len(buf)-off))
    doc['accessors'].append(ac)
    return len(doc['accessors'])-1
def make(name,seq):
    motion_keys={}
    yaw=0.;offset=np.zeros(3);n=0
    for part in seq:
        a=native[part];clip=motion['clips'][part]
        path=np.array(clip['root'])
        r=Rotation.from_rotvec((yaw+path[:,3,None])*np.array([0.,1.,0.]))
        world=offset+Rotation.from_rotvec([0.,yaw,0.]).apply(np.column_stack((path[:,1],path[:,0]*0,path[:,2])))
        n+=len(path)-1
        for ch in a['channels']:
            idx=ch['target']['node']
            method=ch['target']['path']
            values=read(a['samplers'][ch['sampler']]['output'])
            assert len(values)==len(path)
            if idx==31 and method=='rotation':values=(r*Rotation.from_quat(values)).as_quat()
            if idx==31 and method=='translation':values=world+r.apply(values)
            data=motion_keys.setdefault((idx,method),[])
            if data:
                l=data[-1][-1];q=values[0]
                diff=min(np.linalg.norm(l-q),np.linalg.norm(l+q)) if method=='rotation' else np.linalg.norm(l-q)
                assert diff<1e-4,(name,part,idx,method,diff)
            data.append(values[1:] if data else values)
        offset=world[-1];yaw+=path[-1,3]
    assert len(motion_keys)==96
    idx=add(np.arange(n+1)/60.,'SCALAR')
    samplers=[];channels=[]
    for (node,method),pieces in motion_keys.items():
        arr=np.concatenate(pieces)
        assert len(arr)==n+1
        if method=='rotation':
            for j in range(1,len(arr)):
                if arr[j]@arr[j-1]<0:arr[j]*=-1
        if len(seq)==1 and node!=31:
            old=native[seq[0]]
            track=next(t for t in old['channels'] if t['target']==dict(node=node,path=method))
            target=old['samplers'][track['sampler']]['output']
        else:target=add(arr,'VEC4' if method=='rotation' else 'VEC3')
        channels.append(dict(sampler=len(samplers),target=dict(node=node,path=method)))
        samplers.append(dict(input=idx,output=target,interpolation='LINEAR'))
    return dict(name=name,channels=channels,samplers=samplers)
animations=[make(k,[k]) for k in names]
animations.append(make('missTurnStrike',sequence['phases']))
doc['animations']=animations
doc['buffers'][0]['byteLength']=len(buf)
head=json.dumps(doc,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
head+=b' '*(-len(head)%4)
dest=root/'Hound_preview.glb'
with dest.open('xb') as f:
    f.write(struct.pack('<4sIII4s',b'glTF',2,28+len(head)+len(buf),len(head),b'JSON'))
    f.write(head);f.write(struct.pack('<I4s',len(buf),b'BIN\0'));f.write(buf)
print('PREVIEW',len(animations),'with travel. Do not apply motion.json twice.')
