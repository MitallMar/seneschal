"""Cross-verify all ten exported source rigs, outfits, Blender reloads and UE audits."""
from pathlib import Path
import struct,json,sys,hashlib
from collections import Counter
import numpy as np
lab=Path(sys.argv[1])
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def digest(b):return hashlib.sha256(b).hexdigest()
def glb(p):
    data=p.read_bytes()
    sig,version,size,n,kind=struct.unpack_from('<4sIII4s',data)
    assert sig==b'glTF' and version==2 and size==len(data) and kind==b'JSON'
    g=json.loads(data[20:20+n])
    assert not any('uri' in obj for obj in g['images']+g['buffers'])
    raw=memoryview(data)[28+n:]
    def view(i):
        item=g['bufferViews'][i];start=item.get('byteOffset',0)
        return raw[start:start+item['byteLength']]
    def accessor(i):
        a=g['accessors'][i]
        x=view(a['bufferView'])
        return np.frombuffer(x,dtype={5126:'<f4',5125:'<u4',5123:'<u2',5121:'<u1'}[a['componentType']],offset=a.get('byteOffset',0),count=a['count']*{'VEC3':3,'VEC4':4,'MAT4':16,'SCALAR':1}[a['type']]).reshape(a['count'],-1)
    return g,view,accessor
catalog=read(Path(__file__).with_name('residents.json'))
def mass(p):return sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
checks=[];seen=Counter();seen_bytes={};heads=[];textures={};regions=[]
for item in catalog:
    case=item['id'];folder=lab/'finished'
    dto=read(folder/(case+'.json'));lod=read(folder/(case+'-lod.json'))
    file=folder/(case+'.glb')
    g,view,accessor=glb(file)
    src,source,data=glb(lab/'exports'/(case+'.glb'))
    n=0 if item['cut']=='none' else 1
    assert len(g['meshes'])==len(g['skins'])==1 and len(g['skins'][0]['joints'])==52
    rig=accessor(g['skins'][0]['inverseBindMatrices'])
    assert np.array_equal(rig,data(src['skins'][0]['inverseBindMatrices']))
    srcbody=src['meshes'][n]['primitives'][0]
    body=data(srcbody['attributes']['POSITION'])
    assert abs(body[:,1].max()-dto['height'])<1e-5
    offset=body-np.array(dto['eye'])
    # Compare homologous source vertices, far from neck, scalp and ears.
    zone=(abs(offset[:,0])<.055)&(offset[:,1]>-.09)&(offset[:,1]<.058)&(offset[:,2]>-.006)
    regions.append(zone)
    heads.append(offset)
    export=g['meshes'][0];prims=export['primitives']
    assert len(export['extras']['targetNames'])==51 and not any(export['weights'])
    assert len(prims)==8+n
    assert all(len(p['targets'])==51 for p in prims)
    tri=0
    for p in prims:
        idx=accessor(p['indices'])
        av=p['attributes']
        assert np.isfinite(accessor(av['POSITION'])).all()
        assert accessor(av['JOINTS_0']).max()<52
        assert np.allclose(accessor(av['WEIGHTS_0']).sum(1),1.,atol=.00002)
        assert idx.max()<len(accessor(av['POSITION']))
        tri+=len(idx)//3
    assert tri==lod['newFaces']
    validation=read(folder/('validate_'+case+'.json'))['issues']
    assert not validation['numErrors'] and not validation['numWarnings'] and not validation['truncated']
    tex={}
    for ix,img in enumerate(g['images']):
        encoded=view(img['bufferView'])
        sha=digest(encoded)
        tex[ix]=sha
        textures.setdefault(ix+2*(1-n),[]).append(dict(sha=sha,size=struct.unpack_from('>2I',encoded,16),bytes=len(encoded)))
        seen[sha]+=1;seen_bytes[sha]=len(encoded)
    bl=read(folder/'proof'/(case+'.json'))
    assert bl['reopened'] and bl['bones']==52 and bl['keys']==51 and bl['tris']==tri and bl['textures']==len(tex)
    ue=read(lab/'logs'/('ueA_import_'+case+'.json'))
    result,=ue['meshes'].values()
    assert result['tris']==tri and len(result['morphs'])==51
    assert ue['classes']['SkeletalMesh']==1 and ue['classes']['Skeleton']==1
    assert len(result['materials'])==7+n
    verify=read(lab/'logs/ueE_verify.json')[case]
    assert len(verify['slots'])==7+n
    for kind in ['face','full','step','back']:
        assert (folder/'proof'/(case+'-'+kind+'.png')).stat().st_size>10000
    assert (lab/'projects'/(case+'.humanoit')).stat().st_size>1000
    assert (lab/'blender'/(case+'.blend')).stat().st_size>1000000
    checks.append(dict(id=case,tri=tri,bytes=file.stat().st_size,sha256=digest(file.read_bytes()),height=round(100*dto['height'],1),
        ue_slots=len(result['materials']),ue_bytes=mass(lab/'UE59/Content/Townsfolk'/case),images=len(tex),
        body_hash=digest(body),face_hash=digest(accessor(prims[n]['attributes']['POSITION'])),
        hair_hash=digest(accessor(prims[0]['attributes']['POSITION'])) if n else 'bald',rig_hash=digest(rig),
        clothes_hash=digest(accessor(prims[-2]['attributes']['POSITION'])),skin_map=tex[2*n+1]))
assert len(checks)==10
for key in ('id','sha256','body_hash','face_hash','hair_hash','rig_hash','clothes_hash','skin_map'):
    assert len(set(m[key] for m in checks))==10,key
totals=dict(checks=checks,images=sum(seen.values()),distinct_payloads=len(seen),duplicates_bytes=sum((v-1)*seen_bytes[k] for k,v in seen.items()),
    glb_bytes=sum(m['bytes'] for m in checks),ue_body_bytes=sum(m['ue_bytes'] for m in checks),
    triangles=sum(m['tri'] for m in checks),slots=sum(m['ue_slots'] for m in checks))
(lab/'logs/audit.json').write_text(json.dumps(totals,indent=2))
print({k:v for k,v in totals.items() if k!='checks'})
common=np.logical_and.reduce(regions)
assert common.sum()>=1000
pairs=[]
for i in range(len(heads)):
    for j in range(i):
        # Best-fit translation, uniform scale and proper 3D rotation. Report at the pair's mean scale.
        def center(v):
            x=v[common];x=x-x.mean(0)
            rms=np.sqrt(np.mean(np.sum(x*x,axis=1)))
            return x/rms,rms
        a,ra=center(heads[i]);b,rb=center(heads[j])
        u,s,vt=np.linalg.svd(a.T@b)
        q=u@vt
        assert np.linalg.det(q)>0.
        delta=np.linalg.norm(a@q-b,axis=1)*(ra+rb)*500
        rms=float(np.sqrt(np.mean(delta**2)))
        assert rms>.05
        pairs.append(dict(a=checks[i]['id'],b=checks[j]['id'],rms_mm=round(rms,3),p95_mm=round(float(np.quantile(delta,.95)),3)))
assert len(pairs)==45
by_role=[]
roles=['hair base','hair aux','body MR','body base','body normal','iris right','iris left','mouth MR','mouth base','mouth normal','wool base']
for j,records in sorted(textures.items()):
    sizes=set(r['size'] for r in records)
    assert len(sizes)==1
    unique={r['sha']:r['bytes'] for r in records}
    by_role.append(dict(role=roles[j],count=len(records),unique=len(unique),size=next(iter(sizes)),
        repeated_bytes=sum(r['bytes'] for r in records)-sum(unique.values())))
faces=dict(landmark_vertices=int(common.sum()),pairs=pairs,textures=by_role)
(lab/'logs/faces.json').write_text(json.dumps(faces,indent=2))
sorted_pairs=sorted(pairs,key=lambda q:q['rms_mm'])
print('face region',common.sum(),[sorted_pairs[k] for k in (0,22,-1)])
