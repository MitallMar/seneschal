"""Independent period count and channel-level verification of the Trident11 flight."""
import sys,json
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'trident10'))
from motion import A,GLB,dump,sha

def read(p):return json.loads(p.read_text('utf8'))

def verify(old,new,work):
    g,b,data=A.parts(new/'flight2')
    h,book,parts=A.parts(old/'flight2')
    assert b['keys']==book['keys'] and b['point']==book['point'] and b['hit']==book['hit']
    assert np.max(abs(np.subtract(b['target'],book['target'])))<1.e-7
    assert len(g.bin)==len(h.bin) and b['beat']==6 and book['beat']==8
    for key in ['buffers','bufferViews','accessors','animations','nodes','meshes','images','materials','skins','textures']:
        assert g.doc[key]==h.doc[key]
    allowed=np.zeros(len(g.bin),bool)
    for act in g.clips.values():
        for ch in act['channels']:
            target=ch['target'];j=target['node']
            if (target['path']=='rotation' and b['groups'][j] in ['Wing','Veins','Folds']) or (
               target['path']=='translation' and g.names[j]=='Root'):
                out=act['samplers'][ch['sampler']]['output']
                v=g.doc['bufferViews'][g.doc['accessors'][out]['bufferView']]
                allowed[v['byteOffset']:v['byteOffset']+v['byteLength']]=True
    changed=np.frombuffer(g.bin,'u1')!=np.frombuffer(h.bin,'u1')
    assert changed.any() and not np.any(changed & ~allowed)
    result={'sha':b['sha'],'previous':book['sha'],'protected':int((~allowed).sum()),'keyCount':sum(b['keys'].values())}
    for model,d,period in [(g,data,6),(h,parts,8)]:
        poses=A.frames(model,'Hover',np.arange(144)/60.)
        for side in ['L','R']:
            xyz=[]
            for m in poses:
                body=m[1]
                x=A.locate(d['Membrane.'+side],m)
                xyz.append((x-body[:3,3])@body[:3,:3])
            y=np.stack(xyz)[:,:,1]
            track=y[:,np.argmax(np.ptp(y,axis=0))]
            peaks=np.where((track>np.roll(track,1))&(track>np.roll(track,-1)))[0]
            assert np.all(np.diff(np.r_[peaks,peaks[0]+len(track)])==period)
            result[f'{period}{side}']={'hz':len(peaks)/2.4,'beats':len(peaks),'travelMM':float(np.ptp(track))}
    largest=0.
    for name,length in b['clips'].items():
        t=np.arange(length+1)/60.
        newRoot=A.frames(g,name,t)[:,0,:3,3]
        oldRoot=A.frames(h,name,t)[:,0,:3,3]
        diff=newRoot-oldRoot
        assert np.max(abs(diff[:,[0,2]]))<.001
        largest=max(largest,float(np.max(abs(diff[:,1]))))
    result['maxYDiffMM']=largest
    assert largest<3.21
    assert b['sha']==sha(work/'Trident11.glb')
    dump(new/'cadence.json',result)
    print(result)
if __name__=='__main__':verify(*map(Path,sys.argv[1:4]))
