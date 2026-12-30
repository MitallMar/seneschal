"""One isolated extension study. Reuse the curved tip, its existing weights and its parent."""
from pathlib import Path
import json,sys,copy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'trident10'))
from motion import A, GLB, sha, dump

def study(model,out,needle=False):
    info=json.loads((model/'model.json').read_text('utf8'))
    src=model/'Trident14.glb'
    assert sha(src)==info['sha'] and info['hit']==56 and info['beat']==6
    g=GLB(src)
    doc=copy.deepcopy(g.doc)
    buf=bytearray(g.bin)
    clip=next(a for a in doc['animations'] if a['name']=='Dive')
    root=next(c for c in clip['channels'] if c['target']==dict(node=0,path='translation'))
    rs=clip['samplers'][root['sampler']]
    def push(x,tag):
        v=np.ascontiguousarray(x,dtype='<f4')
        acc=dict(bufferView=len(doc['bufferViews']),componentType=5126,count=len(v),type=tag)
        if tag=='SCALAR':acc.update(min=[float(v.min())],max=[float(v.max())])
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=v.nbytes))
        doc['accessors'].append(acc)
        buf.extend(v.tobytes())
        return len(doc['accessors'])-1
    # Short preload, then 22 mm of extra reach. Express the stroke in the socket space.
    frames=np.array([0,40,44,48,50,51,52,53,54,55,56,57,58,60,62,65,68,128])
    stroke=np.array([0,0,-1.5,-4,-4,-3,1,7,14,20,22,21,17,9,3,0.6,0,0])
    joint=g.names.index('Sting')
    parent=g.names.index('Sheath')
    assert g.parent[joint]==parent and not any(c['target']==dict(node=joint,path='translation') for c in clip['channels'])
    direction=g.forward('Dive',[56/60.])[0,parent,:3,:3].T @ [0.,-1.,0.]
    a=np.asarray(g.nodes[joint]['translation'])+stroke[:,None]*direction*.001
    clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=joint,path='translation')))
    clip['samplers'].append(dict(input=push(frames/60.,'SCALAR'),output=push(a,'VEC3'),interpolation='LINEAR'))
    # Give the body just enough clearance to keep the very same target and time of contact.
    v=doc['bufferViews'][doc['accessors'][rs['output']]['bufferView']]
    orig=g.array(rs['output']).copy()
    f=np.arange(129)
    ease=lambda x:.5-.5*np.cos(np.clip(x,0.,1.)*np.pi)
    orig[:,1]+=.022*(ease((f-39)/14.)-ease((f-59)/12.))
    buf[v['byteOffset']:v['byteOffset']+v['byteLength']]=orig.astype('<f4').tobytes()
    # Optional test: keep the dark collar with the sheath. Confine the mobile
    # transition to the first, almost straight section of the blade.
    ranges=[(v['byteOffset'],v['byteOffset']+v['byteLength'])]
    if needle:
        attrs=doc['meshes'][0]['primitives'][0]['attributes']
        p=g.array(attrs['POSITION']).astype(float)*1000
        j=g.array(attrs['JOINTS_0']).copy()
        w=g.array(attrs['WEIGHTS_0']).copy()
        mask=(j==joint).any(1)
        amount=(w*(j==joint)).sum(1)
        u=np.clip((p[:,2]-217.)/23.,0.,1.)
        mix=u*u*(3.-2.*u)
        some=mask&(mix<1.)
        for i in np.flatnonzero(some):
            slot=np.flatnonzero(j[i]==joint)[0]
            where=np.flatnonzero(j[i]==parent)
            sheath=where[0] if len(where) else np.flatnonzero(w[i]==0)[0]
            w[i,sheath]+=amount[i]*(1.-mix[i])
            j[i,sheath]=parent
            w[i,slot]=amount[i]*mix[i]
            if not w[i,slot]:j[i,slot]=0
            order=np.argsort(-w[i],kind='stable')
            j[i],w[i]=j[i,order],w[i,order]
        assert np.max(abs(w.sum(1)-1))<.000002
        for key,data in [('JOINTS_0',j),('WEIGHTS_0',w)]:
            view=doc['bufferViews'][doc['accessors'][attrs[key]]['bufferView']]
            begin=view['byteOffset']
            assert data.nbytes==view['byteLength']
            buf[begin:begin+data.nbytes]=data.tobytes()
            ranges.append((begin,begin+data.nbytes))
    doc['buffers'][0]['byteLength']=len(buf)
    doc['asset']['generator']='M4 Trident14 / Sting study'
    doc['scenes'][0]['name']='Sting study'
    out.mkdir()
    dest=out/'Sting.glb'
    g.save(dest,doc=doc,binary=buf)
    h=GLB(dest)
    for key in ['nodes','skins','meshes','images','materials','textures','samplers']:assert h.doc[key]==g.doc[key]
    for k in ([0,3] if needle else range(4)):assert np.array_equal(g.geometry()[k],h.geometry()[k])
    end=0
    for start,stop in sorted(ranges):
        assert h.bin[end:start]==g.bin[end:start]
        end=stop
    assert h.bin[end:len(g.bin)]==g.bin[end:]
    assert all(h.clips[key]==g.clips[key] for key in ['Hover','Takeoff'])
    assert h.clips['Dive']['channels'][:-1]==g.clips['Dive']['channels']
    assert h.clips['Dive']['samplers'][:-1]==g.clips['Dive']['samplers']
    report=dict(source=sha(src),sha=sha(dest),frames=frames.tolist(),extensionMM=stroke.tolist(),bones=len(h.names),
                attachmentVertices=int(some.sum()) if needle else 0)
    dump(out/'study.json',report)
    print(report,flush=True)

def validate(model,out,library):
    b=json.loads((model/'model.json').read_text('utf8'))
    orig=GLB(model/'Trident14.glb')
    g=GLB(out/'Sting.glb')
    xyz,j,w,f=g.geometry()
    nb=sum(b['parts'][tag][0] for tag in ['Body','BodyInside'])
    nf=sum(b['parts'][tag][1] for tag in ['Body','BodyInside'])
    p,ids,inv=np.unique(xyz[:nb],axis=0,return_index=True,return_inverse=True)
    p*=1000.
    tri=inv[f[:nf]]
    jj,ww=j[ids],w[ids]
    tip=b['point']
    assert jj[tip,0]==7 and ww[tip,0]==1
    # All other body parts move rigidly with Root. Measure any risk near the hook in full.
    sample=np.arange(129*4-3)/4
    m=A.frames(g,'Dive',sample/60.)
    old=A.frames(orig,'Dive',sample/60.)
    # Adding a translation track converts the node's JSON rest translation to float32.
    outside=(sample<=39)|(sample>=71)
    assert np.max(abs(old[outside]-m[outside]))<.00001
    assert np.max(abs(m[:,:,:3,:3]-old[:,:,:3,:3]))==0
    diff=m[:,:,:3,3]-old[:,:,:3,3]
    assert np.max(abs(diff[:,:,0:3][:,0][:,[0,2]]))<.001
    drift=diff-diff[:,0:1]
    assert np.max(abs(drift[:,np.arange(130)!=7]))<.001
    joint=np.linalg.norm(drift[:,7],axis=1)
    assert abs(joint.max()-22)<.001 and sample[joint.argmax()]==56
    reach=m[:,7,:3,:3]@p[tip]+m[:,7,:3,3]
    dist=reach-b['target']
    assert np.linalg.norm(dist[224])<.001 and np.min(dist[:,1])>-.001
    tree=A.Tree(library,p,tri)
    faults=[]
    extra=[]
    rigid=(jj[:,0]==7)&(ww[:,0]==1.)
    span=np.max(np.linalg.norm(p[rigid]-p[tip],axis=1))
    # A deliberate reverse stroke tests the local collision detector.
    bad=m[224].copy()
    bad[7,1,3]+=75
    probe=tree.hits(A.skin_subset(p,jj,ww,bad))
    print('injected',len(probe),'contact',dist[224],'travel',joint.max(),flush=True)
    assert len(probe)>0
    for i in np.flatnonzero((sample>=39)&(sample<=71)):
        q=A.skin_subset(p,jj,ww,m[i])
        hits=tree.hits(q)
        if len(hits):faults.append([sample[i],len(hits),hits[0,4:].round(3).tolist()])
        if sample[i] in [48,51,53,55,56,57,60,65]:
            extra.append([float(sample[i]),len(A.case.intersections(q,tri))])
        assert abs(np.linalg.norm(q[rigid]-q[tip],axis=1).max()-span)<.0001
    tree.close()
    print('faults',len(faults),faults[:2],'CGAL',extra,flush=True)
    rep=dict(sha=sha(out/'Sting.glb'),bodySamples=129,poseCount=len(m),injected=len(probe),
             cgal=extra,faults=faults,contactMM=float(np.linalg.norm(dist[224])),
             nearestOtherSampleMM=float(np.delete(dist[:,1],224).min()),maxStrokeMM=float(joint.max()),
             rigidTipVertices=int(rigid.sum()),tipSpanMM=float(span))
    dump(out/'results.json',rep)
    assert not faults and not any(d for _,d in extra)
if __name__=='__main__':
    model,out,lib=map(Path,sys.argv[1:4])
    if not out.exists():study(model,out,'needle' in sys.argv[4:])
    validate(model,out,lib)
