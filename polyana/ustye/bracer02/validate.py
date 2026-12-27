"""Independent measurements of the delivered meshes and Godot renders."""
import sys,json,time
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from arm import Body,TAGS,Glb,points,read,save,params,parts,sha
from glb import YUP
def dimensions(folder):
    recipe=read(folder/'recipe.json')
    result={}
    for name,p,f in parts(folder/'raw.glb'):
        if name.startswith('Horn') or name=='Hide_body':
            key=recipe['parts'][name]['params']
            az=key.get('axis',0. if name=='Hide_body' else [0,50,-51][int(name[4])])
            axis=np.deg2rad(az)
            elevation=float(np.ptp(p[:,2]));width=float(np.ptp(p[:,:2]@[np.cos(axis),np.sin(axis)]))
            result[name]=[round(elevation,2),round(width,2),round(elevation/width,3)]
        if name.startswith('Bronze_ring'):
            # Remove the rigid frame for the actual dimensions in the buckle plane.
            s=recipe['parts'][name]['params']
            if 'tangent' in s:
                v=p@np.array(s['tangent'])
                extent=np.ptp(v,axis=0)
                assert np.max(abs(extent-[24,4,24]))<.01,extent
                result[name]=extent.round(4).tolist()
    return result
def raw_match(folder,path):
    a=Glb(path)
    x,f=a.mesh()
    p=[];t=[];n=0
    for name,u,tri in parts(folder/('raw_lod.glb' if '_lod' in path.name else 'raw.glb')):
        p.extend(u);t.extend(tri+n);n+=len(u)
    original=np.asarray(p)[np.array(t)]
    current=x[f]
    assert original.shape==current.shape
    # Compare complete triangles by a one-to-one pairing of their centroids and corners.
    dis,ids=cKDTree(original.mean(1)).query(current.mean(1))
    assert len(np.unique(ids))==len(ids) and dis.max()<.0002,(path,len(ids)-len(np.unique(ids)))
    errors=np.linalg.norm(original[ids][:,:,None,:]-current[:,None,:,:],axis=3).min(2)
    assert errors.max()<.0002
    return dict(triangles=len(f),max_mm=round(float(errors.max()),8),sha256=a.sha)
def final(w,art,prior):
    report={'dimensions':{},'files':{},'frames':{},'verify':{}}
    exposure=read(art/'frames/cameras.json')
    assert len(exposure)==176
    bodies={person:Body(prior/person) for person in ('orc_m','human_f')}
    stations={'seat':art/'seat','crest':art/'crest','original':prior/'orc_m','human':prior/'human_f'}
    for key,folder in stations.items():
        report['dimensions'][key]=dimensions(folder)
        if key in ['original','human']:continue
        for path in folder.glob('*/*.glb'):
            report['files'][str(path.relative_to(art).as_posix())]=raw_match(folder,path)
    # Confirm the captured camera and the actual gear socket against independent glTF evaluation.
    errors=[];offset=[];motion=read(art/'seat/straps.json')['clips']
    for name,m in exposure.items():
        person='human_f' if name.startswith('human_') else 'orc_m'
        b=bodies[person];clip=m['clip'];t=m['frame']
        P=b.g.pose(clip,[t/60.])[0]@b.ibm
        assert np.isfinite(P).all()
        raw=name.split('_',1)[1]
        if not name.startswith('human_') and not raw.endswith('_static'):
            v=exposure['seat_'+raw]
            assert m['frame']==v['frame'] and m['clip']==v['clip']
            assert np.max(abs(np.asarray(v['camera'])-m['camera']))<1e-5 and v['span']==m['span']
        for k,tag in zip(('right','left'),TAGS):
            if k=='right' and m['mode'] in (2,3):continue
            T=b.frame(tag,P)
            OBS=np.asarray(m[k])
            err=np.linalg.norm(YUP.T@T[:3,3]-OBS[3]*1000)
            deviation=np.max(np.abs(YUP.T@T[:3,:3]@YUP-OBS[:3].T))
            errors.append(err);offset.append(deviation)
        path=art/'frames'/(name+'.png')
        with Image.open(path) as im:
            assert list(im.size)==m['resolution']
            x=np.asarray(im.convert('RGB'))
            assert np.ptp(x.astype(float))>30
        report['frames'][name]=sha(path)
    print("BR_POSE",len(errors),np.percentile(errors,[50,95,100]).round(5),max(offset))
    assert max(errors)<.1 and max(offset)<.00025
    report['verify']['socket']=dict(n=len(errors),max_origin_mm=max(errors),max_basis=max(offset))
    def frame(name):return np.array(Image.open(art/'frames'/(name+'.png')).convert('RGB'),int)
    counts={}
    for tag in ['arm','elbow','wrist']:
        for k in ('original','seat','crest','human'):
            a=frame(k+'_'+tag)
            under=frame(k+'_'+tag+'_off')
            count=int((np.max(np.abs(a-under),axis=2)>12).sum())
            assert count>350,(k,tag,count)
            counts[k+'_'+tag]=count
            if k in ('original','crest'):
                assert np.max(np.abs(under-frame('seat_'+tag+'_off')))==0
    for tag in ['arm','elbow','wrist','tension']:
        x=frame('seat_'+tag);y=frame('seat_'+tag+'_static')
        counts['pull_'+tag]=int((np.max(np.abs(x-y),axis=2)>12).sum())
    report['verify']['pixels']=counts
    print("BR_PIXELS",counts)
    # Godot baked the two posed meshes with the live eight weights in six captures.
    matches=[]
    for path in sorted((art/'frames').glob('*.bin')):
        m=exposure[path.stem];suffix='_lod' if m['low'] else ''
        mesh=Glb(art/'seat/drive'/('steel'+suffix+'.glb'))
        p,_=mesh.mesh()
        delta=np.asarray([mesh.arr(q['POSITION'])@YUP.T*1000 for q in mesh.j['meshes'][0]['primitives'][0]['targets']])
        with path.open('rb') as f:
            for tag in TAGS:
                n=int.from_bytes(f.read(4),'little')
                points=np.frombuffer(f.read(n*12),dtype='<f4').reshape(n,3)@YUP.T*1000
                weights=np.array(motion[m['clip']][tag][int(m['frame'])])/8
                predicted=p+np.einsum('k,kij->ij',weights,delta)
                diff=max(cKDTree(predicted).query(points)[0].max(),cKDTree(points).query(predicted)[0].max())
                assert n>0 and diff<.001,(tag,n,diff)
                matches.append([path.stem,tag,n,round(float(diff),7)])
    assert len(matches)==12
    report['verify']['baked']=matches
    print('BR_BAKED',sum(o[2] for o in matches),max(o[3] for o in matches))
    save(w/'verified.json',report)
if __name__=='__main__':final(*map(Path,sys.argv[1:]))
