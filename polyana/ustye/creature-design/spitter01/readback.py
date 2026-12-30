"""Cross-engine test: use actual Godot arrays and transforms. Compare in Blender metres."""
import sys,json,time
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
def blender(x):
    return x[..., [0,2,1]]*np.array([1.,-1.,1.],dtype='f')
def matrices(a):
    x=np.zeros((*a.shape[:-1],4,4))
    x[...,:3,:]=a.reshape(*a.shape[:-1],4,3).swapaxes(-2,-1)
    x[...,3,3]=1
    return x
def test(folder):
    lab=folder/'lab';check=folder/'verify'
    g=json.loads((lab/'imported.json').read_text('utf8'))
    b=np.load(check/'basis.npz')
    meta={x['clip']:x for x in json.loads((check/'contacts.json').read_text())}
    assert set(meta)==set(g['clips'])
    nb=len(g['bones'])
    assert nb==10
    mi=g['bones'].index('Muzzle')
    allout={'meshes':{},'clips':{}}
    bodykeys=[k[6:] for k in b.files if k.startswith('basis_') and 'Bellows' not in k] if len(g['meshes'])==3 else ['Body']
    def read(m):
        key=m['name'].replace('_','.')
        n=m['vc'];w=m['jc'];ks=m['keys']
        assert m['skin'] and all(m['maps'])
        with (lab/(m['name']+'.bin')).open('rb') as f:
            p=np.fromfile(f,'<f4',n*3).reshape(n,3)
            ids=np.fromfile(f,'<i4',w).reshape(n,-1)
            wt=np.fromfile(f,'<f4',w).reshape(n,-1)
            mo=np.fromfile(f,'<f4',len(ks)*n*3).reshape(len(ks),n,3)
            assert not f.read(1)
        if m['mode']==0:mo-=p[None]
        basis=np.vstack([b['basis_'+k] for k in (bodykeys if key=='Body' else [key])])
        dis,match=cKDTree(basis).query(blender(p))
        maxbasis=dis.max();coverage=len(set(match.tolist()))/len(basis)
        assert coverage>.9999,(key,coverage)
        assert maxbasis<.00005,(key,maxbasis)
        worst=0.
        for idx,name in enumerate(ks):
            d=np.linalg.norm(blender(p+mo[idx])-b['shape_'+key+'_'+name][match],axis=1).max()
            worst=max(worst,float(d))
        assert worst<.0001,(key,worst)
        joint=[k for k,_ in m['bind']]
        assert min(joint)>=0
        inv=matrices(np.array([a for _,a in m['bind']]))
        assert np.allclose(wt.sum(axis=1),1.,atol=.0002)
        allout['meshes'][key]=dict(morph_error=worst,basis_error=maxbasis,vertices=n,coverage=coverage)
        return key,p,ids,wt,mo,match,joint,inv
    meshes=[read(m) for m in g['meshes']]
    for name,item in g['clips'].items():
        assert item['morph_tracks']==8
        gr=meta[name]
        assert not gr['errors'] and gr['slip']<1e-6
        ps=np.array(gr['poses'])
        count=item['ticks']+1
        assert len(ps)==count
        raw=np.fromfile(lab/(name+'.bin'),'<f4').reshape(count,nb*12+8)
        trans=matrices(raw[:,:nb*12].reshape(count,nb,12))
        target=blender(trans[:,mi,:3,3])
        vector=blender(trans[:,mi,:3,1])
        shift=np.max(np.linalg.norm(ps[:,4:7]-target,axis=1))
        dev=np.max(np.linalg.norm(ps[:,7:10]-vector,axis=1))
        vel=0.;peak=0.;worst='';frame=-1;wt=0;points=0;idx=0;loops=0.;floor=0.
        cpu=np.load(check/(name+'.npz'))
        for key,p,ids,w,mo,match,joint,inv in meshes:
            target=(np.concatenate([cpu[k] for k in bodykeys],axis=1) if key=='Body' else cpu[key])[:,match,:]
            blend=trans[:,joint]@inv[None]
            fweights=raw[:,nb*12+idx:nb*12+idx+len(mo)]
            if len(mo):
                offset=14 if key.endswith('.L') else 10
                wt=max(wt,float(np.max(abs(fweights-ps[:,offset:offset+4]))))
                idx+=len(mo)
            # Apply mesh deformation before the skin. Include seam duplicates.
            for first in range(0,count,25):
                end=min(count,first+25)
                v=p[None]+np.einsum('fm,mvc->fvc',fweights[first:end],mo) if len(mo) else np.broadcast_to(p,(end-first,len(p),3))
                vv=np.ones((*v.shape[:2],4));vv[:,:,:3]=v
                r=np.zeros(v.shape)
                for j in range(ids.shape[1]):
                    ok=w[:,j]>0
                    if not ok.any():continue
                    r[:,ok]+=np.einsum('fvij,fvj->fvi',blend[first:end,ids[ok,j],:3,:],vv[:,ok])*w[ok,j][None,:,None]
                coords=blender(r)
                assert np.isfinite(coords).all()
                if first==0:origin=coords[0].copy()
                if key=='Body':
                    foot=blender(p)[:,2]<.1
                    floor=max(floor,float(np.max(np.linalg.norm(coords[:,foot]-origin[None,foot],axis=2))))
                if end==count:loops=max(loops,float(np.max(np.linalg.norm(coords[-1]-origin,axis=1))))
                distances=np.linalg.norm(coords-target[first:end],axis=2)
                points+=int(distances.size)
                if distances.max()>peak:
                    peak=float(distances.max());worst=key
                    frame=first+int(np.argmax(distances)//distances.shape[1])
        print(name,points,'worst',round(peak*1000,4),'mm',worst,frame,'muzzle',round(shift*1000,4),
            round(dev,6),'weights',round(wt,6),'join',round(loops*1000,3),'pads',round(floor*1000,3),flush=True)
        allout['clips'][name]=dict(points=points,peak=peak,part=worst,frame=frame,muzzle=shift,rotation=dev,drive=wt,ends=loops,pads=floor)
    (lab/'accepted.json').write_text(json.dumps(allout,indent=2))
    for k,i in allout['clips'].items():
        assert i['peak']<.0003 and i['drive']<.001 and i['muzzle']<.0001 and i['rotation']<.0002,(k,i)
        assert i['pads']<.0001
        if k!='Wilt':assert i['ends']<.0001,(k,i)
if __name__=='__main__':test(Path(sys.argv[1])/sys.argv[2])
