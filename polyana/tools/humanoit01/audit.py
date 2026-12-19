"""Independently compare glTF data arrays and the Blender QA renders."""
import json,sys,struct
from pathlib import Path
import numpy as np
import cv2
root=Path(sys.argv[1])
files=root/'exports'
logs=root/'logs'
images=root/'evidence'/'cast'
class GLB:
    def __init__(self,id):
        self.id=id
        self.file=files/(id+'.glb')
        with self.file.open('rb') as f:
            magic,v,size,n,tag=struct.unpack('<4s4I',f.read(20))
            assert magic==b'glTF' and v==2 and size==self.file.stat().st_size
            self.g=json.loads(f.read(n))
            b,tag=struct.unpack('<I4s',f.read(8))
            assert tag==b'BIN\0'
            self.bin=f.read(b)
    def block(self,bv):
        v=self.g['bufferViews'][bv]
        x=v.get('byteOffset',0)
        return self.bin[x:x+v['byteLength']]
    def attr(self,i):
        a=self.g['accessors'][i];n=a['count']
        k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        typ={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}
        dtype=np.dtype(typ[a['componentType']])
        z=np.zeros((n,k),dtype)
        if 'bufferView' in a:
            v=self.g['bufferViews'][a['bufferView']]
            x=v.get('byteOffset',0)+a.get('byteOffset',0)
            z[:]=np.ndarray((n,k),dtype,self.bin,x,(v.get('byteStride',k*dtype.itemsize),dtype.itemsize))
        if 'sparse' in a:
            p=a['sparse'];ix=p['indices'];val=p['values']
            ids=np.frombuffer(self.block(ix['bufferView']),typ[ix['componentType']],p['count'],ix.get('byteOffset',0))
            z[ids]=np.frombuffer(self.block(val['bufferView']),dtype,p['count']*k,val.get('byteOffset',0)).reshape(-1,k)
        return z
def test_arrays(a,b):
    maps=json.loads((logs/(b.id+'-map.json')).read_text())
    for k in ['nodes','materials','textures','samplers','scenes','extensionsUsed']:
        assert a.g.get(k)==b.g.get(k),k
    assert len(a.g['images'])==len(b.g['images'])==24
    for i,j in zip(a.g['images'],b.g['images']):assert a.block(i['bufferView'])==b.block(j['bufferView'])
    assert len(a.g['skins'])==len(b.g['skins'])
    count=0; shapes=0; vertices=0; all_faces=0
    for s,t in zip(a.g['skins'],b.g['skins']):
        assert s['joints']==t['joints'] and len(s['joints'])==52
        assert np.array_equal(a.attr(s['inverseBindMatrices']),b.attr(t['inverseBindMatrices']))
    for i,(m,n) in enumerate(zip(a.g['meshes'],b.g['meshes'])):
        nm=next(o['name'] for o in a.g['nodes'] if o.get('mesh')==i)
        keep=np.array(maps[nm]);vertices+=len(keep)
        assert np.all(np.diff(keep)>0)
        assert m.get('extras')==n.get('extras') and m.get('weights')==n.get('weights')
        assert len(m['primitives'])==len(n['primitives'])
        for p,q in zip(m['primitives'],n['primitives']):
            assert p['material']==q['material']
            ids=b.attr(q['indices']).reshape(-1,3)
            assert np.max(ids)<len(keep) and len(ids)>0
            assert len(ids)==len(np.unique(np.sort(ids,axis=1),axis=0))
            all_faces+=len(ids)
            def same(x,y):
                assert set(x)==set(y)
                for k,v in x.items():
                    orig=a.attr(v)[keep];new=b.attr(y[k])
                    assert np.array_equal(orig,new),(nm,k)
                    if k=='WEIGHTS_0':assert np.max(np.abs(new.sum(axis=1)-1))<1e-4
                    if k=='JOINTS_0':assert np.max(new)<52
                return len(x)
            count+=same(p['attributes'],q['attributes'])
            assert len(p.get('targets',[]))==len(q.get('targets',[]))
            for x,y in zip(p.get('targets',[]),q.get('targets',[])):
                count+=same(x,y);shapes+=1
    assert shapes==6*51
    return dict(face_count=all_faces,attributes_checked=count,total_targets=shapes,vertices=vertices,bytes=b.file.stat().st_size)
def get_image(id,view):
    p=images/(id+'-'+view+'.png')
    return cv2.imdecode(np.frombuffer(p.read_bytes(),np.uint8),cv2.IMREAD_UNCHANGED)
def compare(a,b):
    assert a.shape==b.shape and a.shape[2]==4
    ma=a[:,:,3]>=128;mb=b[:,:,3]>=128
    union=ma|mb
    assert min(ma.sum(),mb.sum())>500
    def rgb(x):return x[:,:,:3].astype(float)*x[:,:,3:]/255 + 29*(1-x[:,:,3:]/255)
    d=np.abs(rgb(a)-rgb(b)).mean(axis=2)
    return dict(height_px=int(np.ptp(np.where(ma)[0]))+1,
        iou_pct=round(float(100*(ma&mb).sum()/union.sum()),3),
        mean_error=round(float(d[union].mean()),2),
        p95_error=round(float(np.percentile(d[union],95)),2),
        pixels_above_24_pct=round(float(100*(d[union]>24).mean()),3))
source=GLB('CinderGame')
report={'repeat':{v:compare(get_image('CinderGame',v),get_image('CinderGameRepeat',v)) for v in ['full','step','town','far','head','headturn','side','back']}}
for id in ['CinderTrim','CinderTown','CinderFar']:
    x=GLB(id)
    rec=test_arrays(source,x)
    rec['views']={}
    for view in (['town','headturn'] if id=='CinderTrim' else ['full','step','town','far','head','headturn','side','back']):
        rec['views'][view]=compare(get_image(source.id,view),get_image(id,view))
    report[id]=rec
    print(id,rec['face_count'],rec['attributes_checked'],rec['views']['town'])
(logs/'audit.json').write_text(json.dumps(report,indent=2))
ready=GLB('CinderPlay')
merged=ready.g['meshes'][0]
assert len(ready.g['meshes'])==1 and len(merged['primitives'])==14
assert merged['extras']['targetNames']==source.g['meshes'][1]['extras']['targetNames']
ids=ready.g['skins'][0]['joints']
assert [ready.g['nodes'][i]['name'] for i in ids]==[source.g['nodes'][i]['name'] for i in source.g['skins'][0]['joints']]
assert np.array_equal(ready.attr(ready.g['skins'][0]['inverseBindMatrices']),source.attr(source.g['skins'][0]['inverseBindMatrices']))
assert all(source.block(i['bufferView'])==ready.block(j['bufferView']) for i,j in zip(source.g['images'],ready.g['images']))
assert ready.g['materials']==source.g['materials']
original=GLB('CinderFar')
head=[ready.g['nodes'][i]['name'] for i in ids].index('mixamorigHead')
pairs=zip((p for mesh in original.g['meshes'] for p in mesh['primitives']),merged['primitives'],strict=True)
for p,q in pairs:
    assert p['material']==q['material'] and np.array_equal(original.attr(p['indices']),ready.attr(q['indices']))
    for k,i in p['attributes'].items():assert np.array_equal(original.attr(i),ready.attr(q['attributes'][k]))
    if 'COLOR_0' not in p['attributes']:assert np.all(ready.attr(q['attributes']['COLOR_0'])==255)
    if 'JOINTS_0' not in p['attributes']:
        assert np.all(ready.attr(q['attributes']['JOINTS_0'])[:,0]==head)
        assert np.all(ready.attr(q['attributes']['WEIGHTS_0'])==[1,0,0,0])
    for j,tgt in enumerate(q['targets']):
        for k,i in tgt.items():
            if 'targets' in p:assert np.array_equal(ready.attr(i),original.attr(p['targets'][j][k]))
            else:assert not np.any(ready.attr(i))
report['CinderPlay']={v:compare(get_image('CinderGame',v),get_image('CinderPlay',v)) for v in report['repeat']}
report['far_to_play']={v:compare(get_image('CinderFar',v),get_image('CinderPlay',v)) for v in report['repeat']}
(logs/'audit.json').write_text(json.dumps(report,indent=2))
print('Combined model verified',report['CinderPlay']['town'])
street=GLB('CinderStreet')
def audit_street(a,b):
    for key in ['skins','scenes','nodes']:
        def skeleton(obj):
            return json.dumps(obj.g[key],sort_keys=True).replace(obj.id,'Cinder')
        if key=='skins':
            assert a.g[key][0]['joints']==b.g[key][0]['joints']
            assert np.array_equal(a.attr(a.g[key][0]['inverseBindMatrices']),b.attr(b.g[key][0]['inverseBindMatrices']))
        else: assert skeleton(a)==skeleton(b)
    orig=a.g['meshes'][0]['primitives']
    packed=b.g['meshes'][0]['primitives']
    assert len(packed)==9 and len(b.g['images'])==14
    assert a.g['meshes'][0]['extras']==b.g['meshes'][0]['extras']
    def coords(obj,p):
        mat=obj.g['materials'][p['material']]
        pbr=mat['pbrMetallicRoughness']
        uv=obj.attr(p['attributes']['TEXCOORD_0'])
        color=obj.attr(p['attributes']['COLOR_0'])
        if color.dtype==np.uint8:color=color/255.
        textures=[pbr['baseColorTexture'],mat['normalTexture']]
        def image(t):
            tex=obj.g['textures'][t['index']]
            return obj.block(obj.g['images'][tex['source']]['bufferView'])
        return (color*pbr['baseColorFactor'],
                [uv*t['extensions']['KHR_texture_transform']['scale'] for t in textures],
                [image(t) for t in textures])
    max_uv=max_tint=0.
    for j,p in enumerate(packed):
        ids=[[0],[1],[2],[3],[4],[5],[6],[7,8],[9,10,11,12,13]][j]
        vs=fs=0
        for i in ids:
            q=orig[i]
            nv=len(a.attr(q['attributes']['POSITION']))
            old_idx=a.attr(q['indices'])
            assert np.array_equal(old_idx+vs,b.attr(p['indices'])[fs:fs+len(old_idx)])
            span=slice(vs,vs+nv)
            assert set(q['attributes'])==set(p['attributes'])
            for k,idx in q['attributes'].items():
                if i>=7 and k in ('TEXCOORD_0','COLOR_0'):continue
                assert np.array_equal(a.attr(idx),b.attr(p['attributes'][k])[span]),(i,k)
            for x,y in zip(q['targets'],p['targets'],strict=True):
                assert set(x)==set(y)
                for k,idx in x.items():assert np.array_equal(a.attr(idx),b.attr(y[k])[span])
            if i>=7:
                t1,v1,b1=coords(a,q);t2,v2,b2=coords(b,p)
                assert b1==b2
                max_uv=max(max_uv,max(float(np.max(abs(v-w[span]))) for v,w in zip(v1,v2)))
                max_tint=max(max_tint,float(np.max(abs(t1-t2[span]))))
            vs+=nv;fs+=len(old_idx)
        assert vs==len(b.attr(p['attributes']['POSITION'])) and fs==len(b.attr(p['indices']))
    assert max_uv<1e-5 and max_tint<1e-6
    return dict(max_uv_delta=max_uv,max_tint_delta=max_tint)
report['street_cloth']=audit_street(ready,street)
report['play_to_street']={v:compare(get_image(ready.id,v),get_image(street.id,v)) for v in report['repeat']}
report['CinderStreet']={v:compare(get_image(source.id,v),get_image(street.id,v)) for v in report['repeat']}
print('Street matched',report['street_cloth'],report['play_to_street']['step'])
(logs/'audit.json').write_text(json.dumps(report,indent=2))
