"""Apply the approved pigment treatment to existing rigs. Never round-trip the mesh."""
import sys,json,hashlib,copy,struct,shutil
import numpy as np
import cv2 as cv
from pathlib import Path
cv.setNumThreads(2)
work,target=map(Path,sys.argv[1:3])
source=work/'original'
spec={
'M':('Hound','Hound01/30-surface/v05/Hound-M-2k-v08.glb','Hound01/20-motion/v08/H/motion.json',25),
'F':('Flanker','Flanker01/v02/Flanker.glb','Flanker01/v02/motion.json',27),
'T':('Matron','Matron01/v08/M/Matron.glb','Matron01/v08/M/motion.json',33)}
trial=source/'HoundLook01'
refs=json.loads((trial/'source/verified.json').read_text(encoding='utf-8-sig'))
def digest(data):return hashlib.sha256(data).hexdigest()
def pad(b,fill=b'\0'):return b+fill*(-len(b)%4)
def read(p):
    b=p.read_bytes()
    sig,v,size,n,kind=struct.unpack_from('<4sIII4s',b)
    assert (sig,v,size,kind)==(b'glTF',2,len(b),b'JSON')
    info=json.loads(b[20:20+n])
    assert struct.unpack_from('<I4s',b,20+n)==(len(b)-28-n,b'BIN\0')
    assert len(b)-28-n==info['buffers'][0]['byteLength']
    return info,b[28+n:]
def view(doc,b,i):
    v=doc['bufferViews'][i]
    a=v.get('byteOffset',0)
    return b[a:a+v['byteLength']]
def roles(doc):
    m=doc['materials'][0]
    pbr=m['pbrMetallicRoughness']
    assert m['occlusionTexture']['index']==pbr['metallicRoughnessTexture']['index']
    ids={'albedo':pbr['baseColorTexture'],'normal':m['normalTexture'],'orm':pbr['metallicRoughnessTexture']}
    return {k:doc['images'][doc['textures'][v['index']]['source']]['bufferView'] for k,v in ids.items()}
def maps(p):
    doc,b=read(p)
    return {key:view(doc,b,n) for key,n in roles(doc).items()}
def normalize(doc):
    j=copy.deepcopy(doc)
    del j['buffers'][0]['byteLength']
    for i,bv in enumerate(j['bufferViews']):
        bv.pop('byteOffset',None)
        if i in roles(doc).values():del bv['byteLength']
    return j
def pack(original,dest,new):
    doc,data=read(original)
    ids=roles(doc)
    assert len(set(ids.values()))==3
    assert not any(a.get('bufferView') in ids.values() for a in doc['accessors'])
    res=copy.deepcopy(doc)
    buf=bytearray()
    at=0
    # Image views are at the end in Hound, interleaved with animation data in its relatives.
    for name,i in sorted(ids.items(),key=lambda x:doc['bufferViews'][x[1]]['byteOffset']):
        bv=doc['bufferViews'][i];start=bv['byteOffset'];end=start+bv['byteLength']
        assert start>=at and start%4==0
        buf.extend(data[at:start])
        res['bufferViews'][i].update(byteOffset=len(buf),byteLength=len(new[name]))
        buf.extend(pad(new[name]))
        at=min(len(data),(end+3)//4*4)
        assert not any(data[end:at])
    buf.extend(data[at:])
    for i,bv in enumerate(doc['bufferViews']):
        if i in ids.values():continue
        pos=bv.get('byteOffset',0)
        delta=sum(((len(new[k])+3)//4-(doc['bufferViews'][j]['byteLength']+3)//4)*4 for k,j in ids.items() if doc['bufferViews'][j]['byteOffset']<pos)
        if delta:res['bufferViews'][i]['byteOffset']=pos+delta
    res['buffers'][0]['byteLength']=len(buf)
    head=pad(json.dumps(res,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode(),b' ')
    dest.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(head)+len(buf),len(head),b'JSON')+head+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
    out,final=read(dest)
    assert normalize(out)==normalize(doc)
    assert maps(dest)==new
    protected=hashlib.sha256();count=0
    for i in range(len(doc['bufferViews'])):
        if i in ids.values():continue
        before=view(doc,data,i)
        assert before==view(out,final,i)
        protected.update(before);count+=1
    return dict(sha256=digest(dest.read_bytes()),protected_views=count,protected_sha256=protected.hexdigest(),
                actions=len(out['animations']),bones=len(out['skins'][0]['joints']))
c=trial/'looks/v04/C/Hound_C.glb'
x=source/'HoundMix01/v01/Hound_Mix.glb'
assert digest(c.read_bytes())==refs['labels']['C']['glb']
assert digest(x.read_bytes())=='4f80a1a552cea30da964a84da62143bbea505824acdb18910cb9dc05135f770a'
assert digest((source/'Hound01/30-surface/v05/bake/model.bin').read_bytes())==refs['inputs']['30-surface/v05/bake/model.bin']
clean,mix=maps(c),maps(x)
base=maps(source/spec['M'][1])
r=np.memmap(work/'atlas0.f32',dtype='float32',mode='r',shape=(2048,2048,15))
valid=r[:,:,13]>=0
part=r[:,:,14][valid]
plate=part==8
face=(r[:,:,13][valid]==0)&np.isin(part,[0,5])
_,labels=cv.distanceTransformWithLabels((~valid).astype('uint8'),cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
assert int(plate.sum())==527539
def pixels(raw):
    a=cv.imdecode(np.frombuffer(raw,np.uint8),-1)
    assert a.dtype==np.uint8 and a.shape==(2048,2048,3)
    return a
target.mkdir(parents=True,exist_ok=False)
folder=target/'maps';folder.mkdir()
report={'coat':digest(c.read_bytes()),'accent':digest(x.read_bytes()),'maps':{},'models':{}}
new={}
for name in clean:
    a,b=pixels(clean[name]),pixels(mix[name])
    assert np.array_equal(a[valid][~(plate|face)],b[valid][~(plate|face)])
    changed=np.any(a[valid]!=b[valid],axis=1)&face
    assert changed.any()
    pick=changed[labels-1]
    result=a.copy();result[pick]=b[pick]
    assert np.array_equal(result[valid][plate],a[valid][plate])
    assert np.array_equal(result[valid][face],b[valid][face])
    assert np.array_equal(result[valid][~face],a[valid][~face])
    if name=='albedo':assert int(changed.sum())==144905
    f=folder/(name+'.png')
    assert cv.imwrite(str(f),result,[cv.IMWRITE_PNG_COMPRESSION,5])
    new[name]=f.read_bytes()
    assert np.array_equal(pixels(new[name]),result)
    report['maps'][name]=dict(sha256=digest(new[name]),face_changed=int(changed.sum()),plates_preserved=int(plate.sum()))
parents=json.loads((Path(__file__).parent/'parents.json').read_text())
for tag,(name,model,motion,n) in spec.items():
    path=source/model
    assert digest(path.read_bytes())==parents[tag]['glb']
    assert digest((source/motion).read_bytes())==parents[tag]['motion']
    assert maps(path)==base
    dst=target/name;dst.mkdir()
    stats=pack(path,dst/(name+'.glb'),new)
    assert stats['actions']==n and stats['bones']==32
    shutil.copyfile(source/motion,dst/'motion.json')
    assert (source/motion).read_bytes()==(dst/'motion.json').read_bytes()
    stats['motion']=digest((dst/'motion.json').read_bytes())
    stats['original']=parents[tag]['glb']
    report['models'][tag]=stats
    print(tag,stats['sha256'][:12],stats['actions'],stats['protected_views'])
assert sum(s['actions'] for s in report['models'].values())==85
(target/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS 85 actions; all three maps matched')
