"""Compare all baked channels, deformed surface samples and previous actions."""
from pathlib import Path
import numpy as np,json,hashlib,sys
from scipy.spatial import cKDTree
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'spitter01'),str(HERE.parent/'spitterlook01')]
from score import LENGTHS,KEYS,LIMIT,score
from readback import matrices,blender
from mesh import read,view
def load(p):return json.loads(p.read_text('utf8'))
def glb_check(a,b):
    g,x=read(a);h,y=read(b)
    def data(doc,raw):
        def acc(i):
            k=doc['accessors'][i].copy()
            block=view(doc,raw,k.pop('bufferView'))
            return (k,hashlib.sha256(block).hexdigest())
        meshes={}
        for m in doc['meshes']:
            p=m['primitives'][0]
            meshes[m['name']]=[acc(p['indices']),{k:acc(v)for k,v in p['attributes'].items()},
             [{k:acc(v)for k,v in target.items()}for target in p.get('targets',[])]]
        return meshes
    assert g['materials']==h['materials']
    for i,img in enumerate(g['images']):
        old=view(g,x,img['bufferView']);new=view(h,y,h['images'][i]['bufferView'])
        assert old==new
    first=data(g,x);last=data(h,y)
    assert first.keys()==last.keys()
    for k in first:
        a0,a1,shapes=first[k];b0,b1,extra=last[k]
        assert a0==b0 and a1==b1,(k,[f for f in a1 if a1[f]!=b1[f]])
        assert shapes==extra[:len(shapes)],k
        assert len(extra)==len(shapes)+(5 if k in ('Teeth','Body')else 0)
    return True
def labels(g):return [(m['name'],k)for m in g['meshes']for k in m['keys']]
def analyze(dest):
    root=dest.parent
    ref=root.parent/'SpitterLook01/Compact/B/lab'
    lab=dest/'lab'
    j=load(lab/'imported.json')
    old=load(ref/'imported.json')
    assert len(j['bones'])==10 and j['bones']==old['bones']
    assert len(j['clips'])==10
    assert {k for k in j['clips'] if k not in old['clips']}==set(LENGTHS)
    assert all(v['morph_tracks']==20 and v['tracks']==50 for v in j['clips'].values())
    assert glb_check(root/'Input/Spitter01/v02/Spitter.glb',dest/'Spitter.glb')
    now=labels(j);before=labels(old)
    basis=load(dest/'check.json')
    report=dict(mesh_and_maps=True,original={},actions={})
    for name in old['clips']:
        prev=np.fromfile(ref/(name+'.bin'),'<f').reshape(-1,130)
        current=np.fromfile(lab/(name+'.bin'),'<f').reshape(-1,140)
        assert np.array_equal(prev[:,:120],current[:,:120])
        assert np.array_equal(prev[:,120:],current[:,[120+now.index(key)for key in before]])
        assert not current[:,[120+i for i,k in enumerate(now)if k not in before]].any()
        report['original'][name]=len(prev)
    for name,n in LENGTHS.items():
        state=basis[name]
        assert not state['errors'] and state['drift']<1e-6 and state['loop']<1e-6
        samples=np.array(state['samples'])
        raw=np.fromfile(lab/(name+'.bin'),'<f').reshape(n+1,140)
        trans=matrices(raw[:,:120].reshape(n+1,10,12))
        target=blender(trans[:,j['bones'].index('Muzzle'),:3,3])
        direction=blender(trans[:,j['bones'].index('Muzzle'),:3,1])
        dev=float(np.linalg.norm(target-samples[:,1:4],axis=1).max())
        assert dev<.0001 and abs(direction-samples[:,4:7]).max()<.0001
        assert abs(raw[0]-raw[-1]).max()<1e-6
        for other in ['Idle','Watch','Spit','SpitLeft','SpitRight','Cancel','Flinch','Wilt']:
            parent=np.fromfile(lab/(other+'.bin'),'<f').reshape(-1,140)
            assert abs(parent[0]-raw[0]).max()<1e-6,other
        weights=raw[:,120:]
        lips=weights[:,[now.index(('Body',k))for k in ['Petals']+KEYS]]
        assert np.array_equal(lips,weights[:,[now.index(('Teeth',k))for k in ['Petals']+KEYS]])
        actual=lips[:,0:1]+lips[:,1:]*LIMIT
        assert np.ptp(actual,axis=1).max()>.09 and actual.max()<.35
        assert np.max(abs(lips-samples[:,7:13]))<.0002
        bellows=weights[:,[now.index(('Bellows_'+side,'Inflate'))for side in 'LR']]
        assert abs(bellows-samples[:,13:15]).max()<.0002
        assert np.max(abs(bellows[:,0]-bellows[:,1]))>.02 and not weights[:,[1,2,3,5,6,7]].any()
        a=np.radians(34.)
        screen_x=(np.cos(a)*target[:,0]+np.sin(a)*target[:,1])*448/2.89287448
        yaws=np.degrees(np.arctan2(direction[:,0],-direction[:,1]))
        info=report['actions'][name]=dict(frames=n+1,peak_error=0.,drift=0.,points=0,loop=0.,muzzle_error=dev,
                peak_velocity=state['peak_mps'],muzzle_px=float(np.ptp(screen_x)),yaw=[float(yaws.min()),float(yaws.max())],
                peak_inflate=bellows.max(axis=0).tolist(),peak_lip=actual.max(axis=0).tolist(),
                max_difference=float(np.ptp(actual,axis=1).max()))
        for m in j['meshes']:
            key=m['name'];count=m['vc'];ks=m['keys']
            with (lab/(key+'.bin')).open('rb') as f:
                p=np.fromfile(f,'<f',count*3).reshape(count,3)
                ids=np.fromfile(f,'<i',m['jc']).reshape(count,-1)
                wt=np.fromfile(f,'<f',m['jc']).reshape(count,-1)
                mo=np.fromfile(f,'<f',len(ks)*count*3).reshape(len(ks),count,3)
                assert not f.read(1)
            if m['mode']==0:mo-=p[None]
            joint=[k for k,_ in m['bind']]
            inv=matrices(np.array([a for _,a in m['bind']]))
            blend=trans[:,joint]@inv[None]
            assert m['skin'] and all(m['maps']) and min(joint)>=0 and np.allclose(wt.sum(axis=1),1.,atol=.0002)
            shaped=weights[:,[now.index((key,k))for k in ks]]
            expected=np.load(dest/(name+'-'+key.replace('_','.')+'.npy'),mmap_mode='r')
            for first in range(0,n+1,18):
                end=min(n+1,first+18)
                vertices=np.broadcast_to(p,(end-first,count,3))
                if ks:vertices=vertices+np.einsum('fm,mvc->fvc',shaped[first:end],mo)
                vv=np.ones((*vertices.shape[:2],4));vv[:,:,:3]=vertices
                result=np.zeros_like(vertices)
                for col in range(ids.shape[1]):
                    ok=wt[:,col]>0
                    if not ok.any():continue
                    result[:,ok]+=np.einsum('fvij,fvj->fvi',blend[first:end,ids[ok,col],:3,:],vv[:,ok])*wt[ok,col][None,:,None]
                coords=blender(result)
                if not first:
                    origin=coords[0].copy()
                    dis,match=cKDTree(expected[0]).query(origin)
                    assert len(set(match.tolist()))==len(expected[0]) and dis.max()<.0001,(key,len(set(match.tolist())),len(expected[0]),dis.max())
                err=np.linalg.norm(coords-expected[first:end,match,:],axis=2)
                info['points']+=err.size
                if err.max()>info['peak_error']:
                    info.update(peak_error=float(err.max()),part=key,tick=first+int(np.argmax(err)//count))
                if end==n+1:info['loop']=max(info['loop'],float(np.linalg.norm(origin-coords[-1],axis=1).max()))
                if key=='Body':
                    foot=origin[:,2]<.1
                    info['drift']=max(info['drift'],float(np.linalg.norm(coords[:,foot]-origin[None,foot],axis=2).max()))
        print(name,info,flush=True)
        assert info['peak_error']<.0003 and info['drift']<.0001 and info['loop']<.0001
    (dest/'verified.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':analyze(Path(sys.argv[1]))
