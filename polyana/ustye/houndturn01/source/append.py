"""Append animation samplers only. All previous byte offsets stay valid."""
import sys,json,hashlib,copy,struct,shutil,math
from pathlib import Path
src,build,out=map(Path,sys.argv[1:4])
def pad(b,fill=b'\0'):return b+fill*(-len(b)%4)
def read(p):
    data=p.read_bytes()
    sig,v,size,n,kind=struct.unpack_from('<4sIII4s',data)
    assert (sig,v,size,kind)==(b'glTF',2,len(data),b'JSON')
    info=json.loads(data[20:20+n])
    assert struct.unpack_from('<I4s',data,20+n)==(len(data)-28-n,b'BIN\0')
    return info,data[28+n:]
def sub(doc,data,i):
    v=doc['bufferViews'][i]
    off=v.get('byteOffset',0)
    return data[off:off+v['byteLength']]
def sha(data):return hashlib.sha256(data).hexdigest()
original,old=read(src/'Hound.glb')
extra,new=read(build/'extra.glb')
assert len(original['animations'])==25 and len(extra['animations'])==8
assert extra['nodes']==original['nodes']
assert extra['skins'][0]['joints']==original['skins'][0]['joints']
def matrices(doc,data):
    a=doc['accessors'][doc['skins'][0]['inverseBindMatrices']]
    return sub(doc,data,a['bufferView'])
assert matrices(original,old)==matrices(extra,new)
doc=copy.deepcopy(original);data=bytearray(old);seen={}
def add(i):
    if i in seen:return seen[i]
    ac=copy.deepcopy(extra['accessors'][i])
    assert ac['componentType']==5126 and 'sparse' not in ac
    key=ac['bufferView']
    v=copy.deepcopy(extra['bufferViews'][key])
    assert v['buffer']==0 and 'byteStride' not in v
    v['byteOffset']=len(data)
    data.extend(pad(sub(extra,new,key)))
    ac['bufferView']=len(doc['bufferViews'])
    doc['bufferViews'].append(v)
    seen[i]=len(doc['accessors'])
    doc['accessors'].append(ac)
    return seen[i]
prev=json.loads((src/'motion.json').read_text())
book=json.loads((build/'motion.json').read_text())
assert {k:book['clips'][k] for k in prev['clips']}==prev['clips']
for k in prev:
    if k!='clips':assert prev[k]==book[k]
for anim in extra['animations']:
    k=anim['name']
    assert k not in prev['clips'] and k in book['clips']
    assert len(anim['channels'])==96
    for ch in anim['samplers']:
        assert ch['interpolation']=='LINEAR'
        ch['input']=add(ch['input']);ch['output']=add(ch['output'])
    doc['animations'].append(anim)
    clip=book['clips'][k]
    goal=int(k.split('Left' if 'Left' in k else 'Right')[1])*(1 if 'Left' in k else -1)
    yaw=[math.degrees(row[3]) for row in clip['root']]
    assert abs(yaw[-1]-goal)<1e-5 and max(abs(x-y) for x,y in zip(yaw,yaw[1:]))<20
assert {a['name'] for a in doc['animations']}==set(book['clips'])
doc['buffers'][0]['byteLength']=len(data)
header=pad(json.dumps(doc,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode(),b' ')
out.mkdir(parents=True,exist_ok=False)
path=out/'Hound.glb'
path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(header)+len(data),len(header),b'JSON')+header+struct.pack('<I4s',len(data),b'BIN\0')+data)
final,chunk=read(path)
assert chunk[:len(old)]==old
for k in ['bufferViews','accessors','animations']:final[k]=final[k][:len(original[k])]
final['buffers'][0]['byteLength']=len(old)
assert final==original
for name in ['Hound.blend','motion.json','movement.json']:shutil.copyfile(build/name,out/name)
(out/'protected.json').write_text(json.dumps({'base':sha((src/'Hound.glb').read_bytes()),'sha256':sha(path.read_bytes()),
     'protected_bytes':len(old),'unchanged':list(prev['clips']),'added':[a['name'] for a in extra['animations']]},indent=2))
print('PASS appended',len(extra['animations']),len(old),'protected bytes,',len(data)-len(old),'new bytes')
