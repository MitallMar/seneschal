"""Make one portable GLB. Replace only appearance data. Retain the three original flight clips."""
import sys, json, struct, hashlib
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from atlas import read, vertices, SHAPE, PANEL, PIN

def png(arr):
    bgr=arr[:,:,[2,1,0,3] if arr.shape[2]==4 else [2,1,0]]
    ok,encoded=cv2.imencode('.png',bgr,[cv2.IMWRITE_PNG_COMPRESSION,5])
    assert ok
    return encoded.tobytes()

def maps(bake,key,old):
    w,h=SHAPE[key]
    def layer(label):
        return np.fromfile(bake/(key+'.'+label),'u1').reshape(h,w,4)
    paint=layer('paint')
    valid=paint[:,:,3]>0
    assert valid.sum()==json.loads((bake/'coverage.json').read_text('utf8'))[key][2]
    dist,labels=cv2.distanceTransformWithLabels((~valid).astype('u1'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    edge=(dist>0)&(dist<22)
    # Copy nearest texel along each island, also across the narrow return of the lining.
    lookup=np.empty(valid.sum()+1,np.int32)
    lookup[labels[valid]]=np.flatnonzero(valid)
    nearest=lookup[labels[edge]]
    for i,(tag,fill) in enumerate([('paint',[77,65,56,255]),('orm',[255,133,19,255]),
                                  ('tilt',[128,128,255,255]),('resin',[36,97,0,255])]):
        im=paint if i==0 else layer(tag)
        im[~valid]=fill
        im[edge]=im.reshape(-1,4)[nearest]
        if i==3:
            coat=im[:,:,:3].copy()
            glow=np.repeat(np.rint(255*np.where(im[:,:,2:3]/255.<=.0031308,12.92*im[:,:,2:3]/255.,
                        1.055*(im[:,:,2:3]/255.)**(1/2.4)-.055)).clip(0,255).astype('u1'),3,axis=2)
            coat[:,:,2]=0
            for name,q in [('lacquer',coat),('amber',glow)]:
                if key=='body':q=np.vstack([np.zeros((2048,2048,3),np.uint8),q])
                yield name,cv2.resize(q,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
            if key=='cases':
                light=cv2.resize(im[:,:,2],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
                yield 'transmit',np.repeat(light[:,:,None],3,axis=2)
            continue
        if key=='body':
            top=cv2.imdecode(np.frombuffer(old[i],np.uint8),cv2.IMREAD_COLOR)[:,:,::-1].copy()
            if tag=='orm':
                top[:,:,1:]=np.rint(top[:,:,1:]*np.array([.91,.42])).astype('u1')
            yield tag,np.vstack([top,im[:,:,:3]])
        else:
            yield tag,im if tag=='paint' else im[:,:,:3]

def material(key,ids,double):
    glint=.21+.75*.27
    tex=lambda k:dict(index=ids[k])
    mat=dict(name='V2 · '+('Hood' if key=='body' else 'Shards'),
             doubleSided=double,alphaMode='OPAQUE',
             pbrMetallicRoughness=dict(baseColorTexture=tex('paint'),metallicRoughnessTexture=tex('orm'),
                                       metallicFactor=1.,roughnessFactor=1.),
             normalTexture=tex('tilt'),occlusionTexture=tex('orm'),
             emissiveFactor=[k*glint for k in (.29,.089,.009)],emissiveTexture=tex('amber'),
             extensions={'KHR_materials_clearcoat':dict(clearcoatFactor=1.,clearcoatRoughnessFactor=1.,
                        clearcoatTexture=tex('lacquer'),clearcoatRoughnessTexture=tex('lacquer'))})
    if key=='cases':
        # A closed solid already has an inner surface. In ordinary glTF viewers BLEND
        # can draw the folded wing through the plate. Transmit only the thin rim.
        mat['extensions']['KHR_materials_transmission']=dict(
            transmissionFactor=.24,transmissionTexture=tex('transmit'))
    return mat

def make(src,bookfile,base,charts,bake,out):
    doc,data=read(src)
    book=json.loads(bookfile.read_text('utf8'))
    assert book['sha']==PIN and book['beat']==6 and book['hit']==56
    out.mkdir()
    views=doc['bufferViews']
    blobs=[data[v['byteOffset']:v['byteOffset']+v['byteLength']] for v in views]
    old=blobs[:3]
    assert [i['bufferView'] for i in doc['images']]==[0,1,2,3]
    doc['asset']['generator']='M4 Trident14'
    doc['scenes'][0]['name']='Trident14'
    doc['extensionsUsed']=['KHR_materials_clearcoat','KHR_materials_transmission']
    assert doc['samplers'][0]['minFilter']==9729
    for key in SHAPE:
        ids={}
        for i,(label,pixels) in enumerate(maps(bake,key,old)):
            tex=png(pixels)
            if key=='body' and i<3:
                idx=i
                blobs[i]=tex
            else:
                idx=len(doc['images'])
                doc['images'].append(dict(mimeType='image/png',bufferView=len(blobs)))
                doc['textures'].append(dict(source=idx,sampler=0))
                blobs.append(tex)
            doc['images'][idx]['name']=key+'_'+label
            ids[label]=idx
            print(key,label,pixels.shape,len(tex),flush=True)
        if key=='body':
            doc['materials'][0]=material(key,ids,True)
        else:
            doc['materials'].extend([material(key,ids,False),material(key,ids,False)])
            doc['materials'][-1]['name']='V2 · Lining'
    for i in PANEL:
        mesh=doc['meshes'][i]
        name=mesh['name']
        prim,=mesh['primitives']
        a=prim['attributes']
        original,_=vertices(doc,data,i)
        mask,rest,soft=np.fromfile(base/(name+'.bin'),'<f4').reshape(3,-1,3)
        new=np.fromfile(charts/(name+'.bin'),'<f4').reshape(-1,6)
        uv,tangent=new[:,:2].copy(),new[:,2:]
        def put(tag,x):
            assert len(x)==len(soft) and np.isfinite(x).all()
            b=np.ascontiguousarray(x,dtype='<f4').tobytes()
            if tag not in a:
                a[tag]=len(doc['accessors'])
                doc['accessors'].append(dict(bufferView=len(blobs),componentType=5126,count=len(x),type='VEC'+str(x.shape[1])))
                blobs.append(b)
            else:
                index=doc['accessors'][a[tag]]['bufferView']
                assert len(blobs[index])==len(b)
                blobs[index]=b
        if not i:
            changed=uv[:,0]>0
            uv[~changed]=original['TEXCOORD_0'][~changed]
            uv[:,1]=(uv[:,1]+changed)*.5
        else:
            inside='Inside' in name
            prim['material']=4 if inside else 3
            # The lining's original brown is already included in the baked reflectance.
            if inside:put('COLOR_0',np.ones_like(soft))
        put('NORMAL',soft)
        put('TEXCOORD_0',uv)
        put('TANGENT',tangent)
    buf=bytearray()
    doc['bufferViews']=[]
    for b in blobs:
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=len(b)))
        buf.extend(b)
        buf.extend(bytes(-len(buf)%4))
    doc['buffers']=[dict(byteLength=len(buf))]
    header=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode('utf8')
    header+=b' '*(-len(header)%4)
    file=out/'Trident14.glb'
    with file.open('xb') as f:
        f.write(struct.pack('<4sIII4s',b'glTF',2,len(header)+len(buf)+28,len(header),b'JSON'))
        f.write(header)
        f.write(struct.pack('<I4s',len(buf),b'BIN\0'))
        f.write(buf)
    book.pop('preservedBytes',None)
    book.update(sha=hashlib.sha256(file.read_bytes()).hexdigest(),source=PIN,stem='Trident14',finish='V2')
    (out/'model.json').write_text(json.dumps(book,indent=2),'utf8')
    print(file.name,book['sha'],file.stat().st_size)
if __name__=='__main__':
    make(*map(Path,sys.argv[1:]))
