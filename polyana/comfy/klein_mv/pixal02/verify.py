"""Audit the local batch after generation without submitting anything."""
from roundtrip import root, old, read, sha, shared, Image, Path, here
import struct,json
def vertices(folder):
    assert sha(folder/'model.glb')==read(folder/'generation.json')['model']
    with (folder/'model.glb').open('rb') as f:
        assert struct.unpack('<4sII',f.read(12))==(b'glTF',2,(folder/'model.glb').stat().st_size)
        n,t=struct.unpack('<I4s',f.read(8))
        j=json.loads(f.read(n))
        assert t==b'JSON' and j['nodes']==[{'mesh':0}]
        n,t=struct.unpack('<I4s',f.read(8))
        assert t==b'BIN\0'
        raw=f.read(n)
    def array(index):
        a=j['accessors'][index]
        view=j['bufferViews'][a['bufferView']]
        assert 'byteStride' not in view
        return np.frombuffer(raw,dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],
            offset=view.get('byteOffset',0)+a.get('byteOffset',0),
            count=a['count']*(3 if a['type']=='VEC3' else 1)).reshape(-1,3)
    m,=j['meshes'][0]['primitives']
    faces=array(m['indices'])
    xyz=array(m['attributes']['POSITION'])
    assert faces.max()<len(xyz)
    unique=len(np.unique(np.sort(faces,axis=1),axis=0))
    if unique!=len(faces):print(folder.parent.name,folder.name,'duplicate triangles',len(faces)-unique)
    assert unique==read(folder/'mesh.json')['triangles']
    return xyz
import numpy as np
from statistics import mean
queue=read(root/'plan.json')
worker=Path((root/'worker.txt').read_text(encoding='utf-8-sig').strip())
assert len(queue)==7 and [r['graph'] for r in queue]==read(worker/'submit.json')
tickets=set()
overlap=[]
for i,row in enumerate(queue,1):
    d=root/f'case{i}'
    a=old/d.name
    assert row['case']==i and read(worker/(d.name+'.done'))['status']=='ok'
    assert sha(d/'graph.json')==row['graph']
    g=read(d/'graph.json')
    assert g['319']['inputs']['unet_name']=='pixal3d_multiview_int8_convrot.safetensors'
    assert g['324']['class_type']=='Pixal3DMultiViewConditioning'
    assert sum(x['class_type']=='LoadImage' for x in g.values())==4
    src=Image.open(a/'views.png')
    for j,(tag,name) in enumerate(zip('FLBR',['front','left','back','right'])):
        key,slot=g['324']['inputs'][name]
        assert slot==0 and g[key]['class_type']=='LoadImage'
        png=shared/'input'/g[key]['inputs']['image']
        assert sha(png)==read(d/'inputs.json')[tag]
        x,y=j%2*1024,j//2*1024
        assert src.crop((x,y,x+1024,y+1024)).tobytes()==Image.open(png).tobytes()
    tickets.add((d/'ticket.txt').read_text())
    assert read(d/'status.json')['status_str']=='success'
    for folder in (a,d):
        v=vertices(folder)
        assert np.isfinite(v).all()
        if i==7:
            x,y,z=v.T
            h=y.min()+.16*np.ptp(y)
            sample=z[(abs(y-h)<.007)&(abs(x-np.median(x))<.035)]
            print(folder.parent.name,'blade depth ranges',sample.min(),sample.max())
    overlap.extend(read(d/'iou.json'))
assert len(tickets)==7 and len(overlap)==28
print('Seven distinct jobs, 28 original inputs and 14 GLBs verified. Mean silhouette IoU',mean(overlap))
