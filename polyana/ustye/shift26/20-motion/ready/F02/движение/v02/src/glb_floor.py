"""Evaluate the GLB directly, including joint matrices and actual skinned paw vertices."""
from mathutils import Matrix as M,Vector as V,Quaternion as Q
import sys,json,struct
from pathlib import Path
src=Path(sys.argv[sys.argv.index('--')+1])
raw=src.read_bytes()
size=struct.unpack_from('<I',raw,12)[0]
j=json.loads(raw[20:20+size])
def data(i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']]
    n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    fmt='<'+str(n)+{5120:'b',5121:'B',5122:'h',5123:'H',5125:'I',5126:'f'}[a['componentType']]
    width=struct.calcsize(fmt)
    start=28+size+v.get('byteOffset',0)+a.get('byteOffset',0)
    stride=v.get('byteStride',width)
    return [struct.unpack_from(fmt,raw,start+k*stride) for k in range(a['count'])]
def rot(vals):return Q((vals[-1],*vals[:3])).normalized()
nodes=j['nodes']
skin=j['skins'][0]
def matrix(a):return M([a[k*4:k*4+4] for k in range(4)]).transposed()
ibm=[matrix(v) for v in data(skin['inverseBindMatrices'])]
anim=next(a for a in j['animations'] if a['name']=='F02_Run')
channels={}
for ch in anim['channels']:
    sam=anim['samplers'][ch['sampler']]
    channels[(ch['target']['node'],ch['target']['path'])]=[data(sam[x]) for x in ('input','output')]
attrs=j['meshes'][0]['primitives'][0]['attributes']
positions=[V(p) for p in data(attrs['POSITION'])]
indices=data(attrs['JOINTS_0']);ws=data(attrs['WEIGHTS_0'])
names=[nodes[i]['name'] for i in skin['joints']]
parents={c:i for i,v in enumerate(nodes) for c in v.get('children',[])}
def pose(t,drop=None):
    mats={}
    def trs(i,k,default):
        cast=rot if k=='rotation' else V
        if (i,k) not in channels:return cast(nodes[i].get(k,default))
        times,values=channels[i,k]
        n=next((k for k,(time,) in enumerate(times) if time>=t),len(times)-1)
        if n==0:return cast(values[0])
        m=n-1
        if drop and drop[0]==nodes[i]['name'] and k=='rotation':
            if n==drop[1]:n+=1
            if m==drop[1]:m-=1
        a,b=cast(values[m]),cast(values[n])
        q=max(0,min(1,(t-times[m][0])/(times[n][0]-times[m][0])))
        return a.slerp(b,q) if k=='rotation' else a.lerp(b,q)
    def world(i):
        if i not in mats:
            local=M.LocRotScale(trs(i,'translation',(0,0,0)),trs(i,'rotation',(0,0,0,1)),trs(i,'scale',(1,1,1)))
            mats[i]=world(parents[i])@local if i in parents else local
        return mats[i]
    return [world(i) for i in skin['joints']]
anchors=json.loads((src.parent/'anchors.json').read_text())
for bone in ['paw.R1','paw.L1']:
    b=names.index(bone)
    pick=[v for v,joint in enumerate(indices) if joint[0]==b and ws[v][0]>.999]
    local=V(anchors[bone]['local'])
    side=bone[-2:]
    key=8 if side=='R1' else 17
    print(bone,len(pick))
    for f in range(2*key-2,2*key+3):
        m=pose(f/60)[b]
        p=m@local
        floor=min((m@ibm[b]@positions[i]).y for i in pick)
        print(f,tuple(round(x*1000,4) for x in p),'floor mm',round(floor*1000,5))
    for tag in ['hips','spine','upper.'+side,'lower.'+side,bone]:
        p=pose(key/30,(tag,key))[b]@local
        print('skip',tag,tuple(round(x*1000,4) for x in p))
