"""Confirm what changed, then compare the skinned wings with the actual preview."""
from pathlib import Path
import numpy as np
from copy import deepcopy
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'trident08'))
from fold import lifted,GLB,Rig,A
from compare import surface

def attrs(g,side):
    node=next(i for i in g.nodes if 'mesh' in i and i['name']=='Membrane.'+side)
    a=g.doc['meshes'][node['mesh']]['primitives'][0]
    return a['attributes'],g.array(a['indices']).reshape(-1,3)

def check(root,old,work,trial):
    folder=root/'a2'
    g,b,data=A.parts(folder)
    g0=GLB(old/'Trident07.glb')
    assert b['parent']==A.sha(old/'Trident07.glb')
    masks=np.zeros(len(g.bin),bool)
    def allow(i):
        view=g.doc['bufferViews'][g.doc['accessors'][i]['bufferView']]
        k=view['byteOffset'];masks[k:k+view['byteLength']]=True
    doc=deepcopy(g.doc)
    doc['asset']=g0.doc['asset']
    doc['scenes'][0]['name']=g0.doc['scenes'][0]['name']
    for side in ['L','R']:
        a,f=attrs(g,side)
        for k in ['POSITION','NORMAL','WEIGHTS_0','JOINTS_0']:allow(a[k])
        p=g.array(a['POSITION'])
        acc=doc['accessors'][a['POSITION']]
        assert np.array_equal(acc['min'],p.min(0)) and np.array_equal(acc['max'],p.max(0))
        for k in ['min','max']:acc[k]=g0.doc['accessors'][a['POSITION']][k]
    # Only the last two rotation channels of each pleat may differ.
    targets={f'Pleat{ray}.0{idx}.{side}' for ray in 'AB' for idx in [4,5] for side in 'LR'}
    for clip in g.clips.values():
        hits=set()
        for ch in clip['channels']:
            t=ch['target'];name=g.nodes[t['node']]['name']
            if t['path']=='rotation' and name in targets:
                hits.add(name);allow(clip['samplers'][ch['sampler']]['output'])
        assert hits==targets
    assert doc==g0.doc and len(g.bin)==len(g0.bin)
    delta=np.frombuffer(g.bin,'u1')!=np.frombuffer(g0.bin,'u1')
    assert delta.sum()>0 and not (delta&~masks).any()
    r=Rig(work/'source')
    left,fl=attrs(g,'L');right,fr=attrs(g,'R')
    assert np.array_equal(fl,fr[:,::-1])
    for key in left:
        a=g.array(left[key]);z=g.array(right[key])
        if key in ['POSITION','NORMAL']:a=a*np.array([-1.,1.,1.])
        if key=='JOINTS_0':a=r.sides[a]
        assert np.array_equal(a,z),key
    report=dict(sha=b['sha'],protected=int((~masks).sum()),changed=int(delta.sum()),wing={},transitions={})
    mats=A.frames(g,'Unfurl',np.arange(217)/60.)
    oldm=A.frames(g0,'Unfurl',np.arange(217)/60.)
    for name,n in b['clips'].items():
        m=A.frames(g,name,[0,n/60.])
        report['transitions'][name]=float(np.max(abs(m-mats[0])))
    assert max(report['transitions'].values())<.001
    for side in ['L','R']:
        indices,tri=attrs(g,side)
        get=lambda k:g.array(indices[k])
        x=get('POSITION').astype(float)*1000;j=get('JOINTS_0').astype(int);w=get('WEIGHTS_0').astype(float)
        n=len(x)//2
        upper=tri[(tri<n).all(1)]
        edges=np.unique(np.sort(upper[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),axis=0)
        def edge(p):return np.linalg.norm(p[edges[:,1]]-p[edges[:,0]],axis=1)
        def local(p,m):
            base=m[g.names.index('Thorax')]
            return (p-base[:3,3])@base[:3,:3]
        bind=edge((x[:n]+x[n:])*.5)
        lengths=[];strains=[];thick=[];area=[];errors=[];unchanged=[];drift=[]
        clip='Right' if side=='L' else 'Left'
        rest=A.frames(g,clip,np.arange(217)/60.)
        uv=get('TEXCOORD_0')
        fixed=np.isin(uv[:,1],np.array([1/6,1/2,5/6],'f'))
        assert fixed.sum()>200
        assert np.allclose(uv,r.fan.uv)
        # Compare actual binary attributes, including texture and vertex order.
        raw=(trial/('form1.'+side+'.bin')).read_bytes()
        assert raw==b''.join(get(k).tobytes() for k in ['POSITION','NORMAL','JOINTS_0','WEIGHTS_0'])
        x0=g0.array(indices['POSITION']).astype(float)*1000
        j0=g0.array(indices['JOINTS_0']);w0=g0.array(indices['WEIGHTS_0']).astype(float)
        for i,m in enumerate(mats):
            p=A.skin_subset(x,j,w,m)
            u=local(p,m);mid=(u[:n]+u[n:])*.5
            oldpose=A.skin_subset(x0[fixed],j0[fixed],w0[fixed],oldm[i])
            unchanged.append(np.max(np.linalg.norm(p[fixed]-oldpose,axis=1)))
            preview=A.skin_subset(x,j,w,lifted(oldm[i],r,'.'+side,i))
            errors.append(np.max(np.linalg.norm(p-preview,axis=1)))
            if i==0:hold=u
            piece=local(A.skin_subset(x,j,w,rest[i]),rest[i])
            drift.append(np.max(np.linalg.norm(piece-hold,axis=1)))
            lengths.append([np.linalg.norm(np.diff(np.vstack([r.p[r.map['Wing.'+side]],mid[r.fan.keep//65==row]]),axis=0),axis=1).sum() for row in [16,48,80]])
            strains.append(np.percentile(edge(mid)/bind,[0,1,50,99,100]))
            thick.append(np.min(np.linalg.norm(u[:n]-u[n:],axis=1)))
            area.append(surface(mid,upper))
        q=dict(minLength=np.min(lengths,axis=0).tolist(),maxLength=np.max(lengths,axis=0).tolist(),
            strainMin=np.min(strains,axis=0).tolist(),strainMax=np.max(strains,axis=0).tolist(),
            minLayerDistance=float(min(thick)),area116=area[116],rangeArea=[min(area),max(area)],
            previewError=float(max(errors)),veinDrift=float(max(unchanged)),oppositeDrift=float(max(drift)))
        print(side,q,flush=True)
        assert max(q['previewError'],q['veinDrift'],q['oppositeDrift'])<.001
        report['wing'][side]=q
    A.dump(folder/'measures.json',report)
    print('Protected',report['protected'],'changed',report['changed'])
if __name__=='__main__':check(*map(Path,sys.argv[1:5]))
