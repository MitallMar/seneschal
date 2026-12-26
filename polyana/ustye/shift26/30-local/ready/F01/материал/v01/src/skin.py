"""Static copy for UTX, immutable animated input for material variants."""
from pathlib import Path
import copy,sys,struct,json,hashlib,io,shutil
import numpy as np
from PIL import Image
mine=next(p for p in Path(__file__).resolve().parents if p.name=='30-local')
stage=mine/'lab4'
root=mine.parent
source=root/'20-motion/ready/F01/движение/v01'
art=root/'10-art/ready/F01/виды/v01'
model=source/'F01.glb'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,d):
    with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def glb(p):
    with p.open('rb') as f:
        magic,rev,total,size,kind=struct.unpack('<4sIII4s',f.read(20))
        assert magic==b'glTF' and rev==2 and kind==b'JSON' and total==p.stat().st_size
        j=json.loads(f.read(size))
        ln,typ=struct.unpack('<I4s',f.read(8))
        buf=bytearray(f.read(ln))
        assert typ==b'BIN\0' and f.tell()==total
    return j,buf
def read(g,idx):
    j,buf=g
    a=j['accessors'][idx]
    b=j['bufferViews'][a['bufferView']]
    t={5121:'<u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
    dim={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    stride=b.get('byteStride',dim*np.dtype(t).itemsize)
    q=np.ndarray((a['count'],dim),dtype=t,buffer=buf,offset=b.get('byteOffset',0)+a.get('byteOffset',0),strides=(stride,np.dtype(t).itemsize))
    return q.astype('f4')/np.iinfo(q.dtype).max if a.get('normalized') else q
def write(p,j,buf):
    j['buffers']=[{'byteLength':len(buf)}]
    buf=bytes(buf)+b'\0'*(-len(buf)%4)
    raw=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode('utf-8');raw+=b' '*(-len(raw)%4)
    with p.open('xb') as f:
        f.write(struct.pack('<4sIII4s',b'glTF',2,len(raw)+28+len(buf),len(raw),b'JSON'));f.write(raw)
        f.write(struct.pack('<I4s',len(buf),b'BIN\0'));f.write(buf)
def surface(g):
    return [dict(v=read(g,p['attributes']['POSITION']),n=read(g,p['attributes']['NORMAL']),uv=read(g,p['attributes']['TEXCOORD_0']),color=read(g,p['attributes']['COLOR_0']) if 'COLOR_0' in p['attributes'] else None,f=read(g,p['indices']).reshape(-1,3)) for p in g[0]['meshes'][0]['primitives']]
def static():
    assert not (root/'00-stage/STOP.md').exists()
    inputs=stage/'ComfyUI/input'
    target=inputs/'F01_static.glb'
    ref=inputs/'F01_front.png'
    g=glb(model)
    j=copy.deepcopy(g[0])
    assert [m['name'] for m in j['materials']]==['F01_Matte','F01_Shield']
    assert len(j['skins'])==1 and len(j['animations'])==2
    j['nodes']=[{'name':'F01_static','mesh':0}]
    j['scenes']=[{'nodes':[0]}];j['scene']=0
    j.pop('skins');j.pop('animations')
    old=j.pop('accessors')
    j['accessors']=[];j['bufferViews']=[]
    buf=bytearray()
    def transfer(index):
        a=old[index];w=read(g,index)
        a['bufferView']=len(j['bufferViews'])
        a['byteOffset']=0
        j['bufferViews'].append(dict(buffer=0,byteLength=w.nbytes,byteOffset=len(buf)))
        j['accessors'].append(a)
        buf.extend(w.tobytes());buf.extend(b'\0'*(-len(buf)%4))
        return len(j['accessors'])-1
    for p in j['meshes'][0]['primitives']:
        p['attributes']={k:transfer(v) for k,v in p['attributes'].items() if k in ['POSITION','TEXCOORD_0','NORMAL']}
        p['indices']=transfer(p['indices'])
    write(target,j,buf)
    checked=glb(target)
    assert 'skins' not in checked[0] and 'animations' not in checked[0]
    for a,b in zip(surface(g),surface(checked),strict=True):
        for key in ['v','n','uv','f']:assert np.array_equal(a[key],b[key])
    shutil.copyfile(art/'01_front.png',ref)
    assert sha(ref)==sha(art/'01_front.png')
    result={'animated':sha(model),'static':sha(target),'front':sha(ref),'atlas':sha(source/'atlas.json'),'triangles':sum(len(a['f']) for a in surface(g)),'uv_unchanged':True}
    save(stage/'inputs.json',result)
    print(result)
def embed(j,buf,p):
    data=p.read_bytes()
    buf.extend(b'\0'*(-len(buf)%4))
    view=len(j['bufferViews'])
    j['bufferViews'].append(dict(buffer=0,byteLength=len(data),byteOffset=len(buf)))
    buf.extend(data)
    j.setdefault('images',[]).append(dict(bufferView=view,mimeType='image/png',name=p.stem))
    j.setdefault('textures',[]).append({'source':len(j['images'])-1})
    return len(j['textures'])-1
def variant(d,filename='F01.glb'):
    j,buf=glb(model)
    oldlen=len(buf)
    assert not j.get('images') and not j.get('textures')
    color=embed(j,buf,d/'BaseColor.png')
    orm=embed(j,buf,d/'ORM.png')
    normal=embed(j,buf,d/'Normal.png')
    for p in j['meshes'][0]['primitives']:
        p['attributes'].pop('COLOR_0')  # linear pigment already baked into atlas
    for m in j['materials']:
        pbr=m['pbrMetallicRoughness']
        pbr.update(baseColorTexture={'index':color},metallicRoughnessTexture={'index':orm},roughnessFactor=1.,metallicFactor=0.)
        m['normalTexture']={'index':normal,'scale':1.}
    p=d/filename
    write(p,j,buf)
    a,old=glb(model);b,new=glb(p)
    assert oldlen==len(old) and new[:oldlen]==old
    for k in ['skins','animations','nodes','scenes','accessors']:assert a[k]==b[k]
    assert b['bufferViews'][:len(a['bufferViews'])]==a['bufferViews']
    for orig,result in zip(a['meshes'][0]['primitives'],b['meshes'][0]['primitives'],strict=True):
        orig['attributes'].pop('COLOR_0');assert orig==result
    for im in b['images']:
        v=b['bufferViews'][im['bufferView']];off=v['byteOffset']
        raw=new[off:off+v['byteLength']]
        assert raw==(d/(im['name']+'.png')).read_bytes()
        with Image.open(io.BytesIO(raw)) as image: assert image.size==(2048,2048);image.verify()
    return dict(source=sha(model),variant=sha(p),preserved_bytes=len(old),joints=len(b['skins'][0]['joints']),clips=[a['name'] for a in b['animations']],triangles=sum(len(part['f']) for part in surface((b,new))),maps={f.name:sha(f) for f in d.glob('*.png')})
if __name__=='__main__':static()
