"""Only replace the three terminal PNGs. Refuse changes in any other GLB field."""
from pathlib import Path
import numpy as np, cv2 as cv
import sys,struct,json,hashlib,copy
cv.setNumThreads(2)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(path):
    b=path.read_bytes()
    sig,version,size,n,key=struct.unpack_from('<4sIII4s',b)
    assert (sig,version,size,key)==(b'glTF',2,len(b),b'JSON')
    info=json.loads(b[20:20+n])
    length,marker=struct.unpack_from('<I4s',b,20+n)
    assert marker==b'BIN\0' and length+28+n==len(b)
    data=b[28+n:]
    assert len(data)==info['buffers'][0]['byteLength']
    assert [i['bufferView'] for i in info['images']]==list(range(len(info['bufferViews'])-3,len(info['bufferViews'])))
    assert not any(a.get('bufferView',-1)>=len(info['bufferViews'])-3 for a in info['accessors'])
    return info,data
def picture(info,data,i):
    v=info['bufferViews'][info['images'][i]['bufferView']]
    p=v['byteOffset']
    return data[p:p+v['byteLength']]
def normalised(info):
    c=copy.deepcopy(info)
    del c['buffers'][0]['byteLength']
    for v in c['bufferViews'][-3:]:del v['byteOffset'],v['byteLength']
    return c
def pad(b,fill=b'\0'):return b+fill*(-len(b)%4)
def run(original,folder,write):
    info,buf=read(original)
    assert sha(original.read_bytes())=='54a6cc12bf6229f5aa028766a46c6e588b9cf2f27d60e74ebe4736f6615fc9c2'
    off=info['bufferViews'][-3]['byteOffset']
    assert max(x['byteOffset']+x['byteLength'] for x in info['bufferViews'][:-3])<=off
    stats={'original':sha(original.read_bytes()),'protected_bytes':off,'protected_sha':sha(buf[:off]),
           'actions':len(info['animations']),'bones':len(info['skins'][0]['joints']),'files':{}}
    assert (stats['actions'],stats['bones'])==(25,32)
    keys=[k for k in 'ABCDE' if (folder/k/'albedo.png').exists()]
    assert keys
    for k in keys:
        path=folder/k/('Hound_'+k+'.glb')
        new=copy.deepcopy(info)
        binary=buf[:off]
        changed={}
        for i,key in enumerate(('albedo','normal','orm')):
            assert info['images'][i]['name']=='Hound_'+key
            png=(folder/k/(key+'.png')).read_bytes()
            a=cv.imdecode(np.frombuffer(png,np.uint8),-1)
            b=cv.imdecode(np.frombuffer(picture(info,buf,i),np.uint8),-1)
            assert a.shape==b.shape==(2048,2048,3) and a.dtype==b.dtype==np.uint8
            if key=='orm':assert np.array_equal(a[:,:,[0,2]],b[:,:,[0,2]]) # BGR, only G may differ
            if key=='normal' and png!=picture(info,buf,i):assert np.max(np.abs(np.linalg.norm(a.astype('f')/127.5-1,axis=-1)-1))<.009
            err=float(np.abs(a.astype('f')-b.astype('f')).mean())
            if k in ('D','E') and key!='albedo':
                assert png==picture(info,buf,i)
            else:assert err>.15,(k,key,err)
            changed[key]={'mean_byte_difference':round(err,4),'sha256':sha(png)}
            new['bufferViews'][-3+i].update(byteOffset=len(binary),byteLength=len(png))
            binary+=pad(png)
        new['buffers'][0]['byteLength']=len(binary)
        head=pad(json.dumps(new,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode(),b' ')
        if write:
            with path.open('xb') as f:
                f.write(struct.pack('<4sIII4s',b'glTF',2,28+len(head)+len(binary),len(head),b'JSON'))
                f.write(head);f.write(struct.pack('<I4s',len(binary),b'BIN\0'));f.write(binary)
        final,chunk=read(path)
        assert normalised(info)==normalised(final)
        assert chunk[:off]==buf[:off] and chunk==binary and final==new
        for i,key in enumerate(changed):assert sha(picture(final,chunk,i))==changed[key]['sha256']
        stats['files'][k]={'glb':sha(path.read_bytes()),'maps':changed}
        print(k,stats['files'][k]['glb'][:12],[m['mean_byte_difference'] for m in changed.values()])
    assert len({v['glb'] for v in stats['files'].values()})==len(keys)
    if write:(folder/'audit.json').write_text(json.dumps(stats,indent=2))
    print('PASS all non-image fields plus',off,'protected bytes')
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),'--verify' not in sys.argv)
