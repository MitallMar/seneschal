"""Confirm identical topology, skin and animation data, then evaluate the new playback."""
import sys,json,hashlib
import numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'trident10'))
sys.path.insert(0,str(here))
from atlas import PIN,PANEL
from motion import A, GLB, sha, dump
import transfer

def read(f):return json.loads(f.read_text('utf8'))

def extract(g,v):
    a=g.doc['bufferViews'][v]
    return g.bin[a['byteOffset']:a['byteOffset']+a['byteLength']]

def check(base,folder,trace):
    book=read(folder/'model.json')
    target=folder/'Trident14.glb'
    assert sha(target)==book['sha'] and book['source']==PIN==sha(base/'Trident11.glb')
    g,old=GLB(target),GLB(base/'Trident11.glb')
    for k in ['nodes','skins','animations','samplers']:assert old.doc[k]==g.doc[k]
    assert len(g.names)==130 and len(g.doc['meshes'])==14
    assert g.doc['materials'][1:3]==old.doc['materials'][1:]
    assert g.doc['images'][3]==old.doc['images'][3] and extract(g,3)==extract(old,3)
    assert len(g.doc['images'])==12 and len(g.doc['materials'])==5
    allowed=set()
    for i,(before,after) in enumerate(zip(old.doc['meshes'],g.doc['meshes'])):
        if i not in PANEL:
            assert before==after
            continue
        p,q=before['primitives'][0],after['primitives'][0]
        assert p['indices']==q['indices'] and before['name']==after['name']
        assert q['material']==(0 if i==0 else 4 if 'Inside' in before['name'] else 3)
        assert set(q['attributes'])==set(p['attributes'])|{'TANGENT','TEXCOORD_0'}
        for key,j in p['attributes'].items():
            assert q['attributes'][key]==j
            if key in ['TEXCOORD_0','TANGENT','NORMAL'] or (key=='COLOR_0' and i in (3,9)):allowed.add(j)
        for k in ['TANGENT','NORMAL']:
            v=g.array(q['attributes'][k])
            assert np.max(abs(np.linalg.norm(v[:,:3],axis=1)-1))<.0001
        uv=g.array(q['attributes']['TEXCOORD_0'])
        assert np.isfinite(uv).all() and uv.min()>=0 and uv.max()<=1
    protected=0
    for j,a in enumerate(old.doc['accessors']):
        assert a==g.doc['accessors'][j]
        if j in allowed:continue
        x=extract(g,a['bufferView'])
        assert x==extract(old,a['bufferView']),j
        protected+=len(x)
    xyz,joints,weights,faces=g.geometry()
    assert len(xyz)==book['vertices'] and len(faces)==book['triangles']
    assert all(np.array_equal(a,b) for a,b in zip(g.geometry(),old.geometry()))
    report=dict(sha=book['sha'],previous=PIN,vertices=len(xyz),triangles=len(faces),
                bones=len(g.names),protectedBytes=protected,poses={},keys={},beats={},seams={})
    # Prior contact evidence is reusable only for identical source mesh, weights and transforms.
    for name,n in book['clips'].items():
        clock=np.arange(n*4+1)/240.
        m=A.frames(g,name,clock)
        assert np.array_equal(m,A.frames(old,name,clock))
        tests=read(base/(name+'4.json'))
        assert tests['sha']==PIN and tests['count']==len(m) and not tests['faults'] and tests['faultTest'][0]>0
        assert all(v[0]==len(m) for v in tests['joins'].values()) and tests['hz']==240
        assert not any(row[1] for samples in tests['cgal'].values() for row in samples)
        count=sum(g.doc['accessors'][a['output']]['count'] for a in g.clips[name]['samplers'])
        assert count==book['keys'][name]
        report['keys'][name]=count
        report['poses'][name]=len(m)
    assert sum(report['poses'].values())==1427
    def locate(name,m):
        mesh=next(x for x in g.doc['meshes'] if x['name']==name)
        a=mesh['primitives'][0]['attributes']
        p,j,w=[g.array(a[k]) for k in ['POSITION','JOINTS_0','WEIGHTS_0']]
        return A.skin_subset(p.astype(float)*1000,j,w,m)
    ms=A.frames(g,'Hover',np.arange(144)/60.)
    for side in ['L','R']:
        track=np.stack([(locate('Membrane.'+side,m)-m[1,:3,3])@m[1,:3,:3] for m in ms])[:,:,1]
        z=track[:,np.argmax(np.ptp(track,axis=0))]
        peaks=np.flatnonzero((z>np.roll(z,1))&(z>np.roll(z,-1)))
        assert len(peaks)==24 and np.all(np.diff(np.r_[peaks,peaks[0]+144])==6)
        report['beats'][side]=dict(count=len(peaks),hz=len(peaks)/2.4,travelMM=float(np.ptp(z)))
    def allpts(m):return A.skin_subset(xyz.astype(float)*1000,joints,weights,m)
    hover=allpts(ms[0])
    for name,f in [('Takeoff',84),('Hover',144),('Dive',0),('Dive',128)]:
        other=allpts(A.frames(g,name,[f/60.])[0])
        delta=float(np.max(np.linalg.norm(hover-other,axis=1)))
        assert delta<.001
        report['seams'][name+str(f)]=delta
    assert book['hit']==56 and book['beat']==6
    pos=locate('Body',A.frames(g,'Dive',[56/60.])[0])
    # The contact ID indexes the welded Body + BodyInside in trident07.audit.parts.
    n=sum(book['parts'][tag][0] for tag in ['Body','BodyInside'])
    raw=int(np.unique(xyz[:n],axis=0,return_index=True)[1][book['point']])
    assert g.names[joints[raw,0]]=='Sting'
    tip=pos[raw]
    report['rawStingIndex']=raw
    report['contactMM']=float(np.linalg.norm(tip-book['target']))
    assert report['contactMM']<.001 and abs(pos[:,1].min()-tip[1])<.001
    blender(folder/'Trident14.blend',g,book,trace,report)

def blender(path,g,book,trace,report):
    blend=read(trace/'blender.json')
    assert blend['sha']==sha(path)
    for img in g.doc['images']:
        assert hashlib.sha256(extract(g,img['bufferView'])).hexdigest()==blend['images'][img['name']]
    sample=np.load(trace/'samples.npz')
    frame=sample['frames']
    matrices=transfer.times(g,frame,{'Takeoff':0,'Hover':84,'Dive':228},book['clips'])
    errors={}
    for name in book['parts']:
        measured=sample[name].astype(float)*1000
        mesh=next(x for x in g.doc['meshes'] if x['name']==name)
        a=mesh['primitives'][0]['attributes']
        p,j,w=[g.array(a[k]) for k in ['POSITION','JOINTS_0','WEIGHTS_0']]
        d=[float(np.linalg.norm(A.skin_subset(p.astype(float)*1000,j,w,m)-v,axis=1).max()) for m,v in zip(matrices,measured)]
        errors[name]=[max(d),float(frame[np.argmax(d)])]
    peak=max(v[0] for v in errors.values())
    assert len(frame)==52 and len(errors)==14 and peak<.005
    report['blender']=dict(sha=blend['sha'],poseCount=len(frame),vertexPairs=len(frame)*book['vertices'],
                          peakMM=peak,contactMM=blend['contactMM'],parts=errors)
    dump(trace/'verified.json',report)
    print(json.dumps(report,indent=2))
if __name__=='__main__':
    if sys.argv[1]=='shape':
        model,trace=map(Path,sys.argv[2:])
        file=model/'Trident15.glb'
        blender(model/'Trident15.blend',GLB(file),read(model/'model.json'),trace,dict(sha=sha(file)))
    elif sys.argv[1]=='sting':
        model,study,trace=map(Path,sys.argv[2:])
        file=study/'Sting.glb'
        blender(study/'Sting.blend',GLB(file),read(model/'model.json'),trace,dict(sha=sha(file)))
    else:check(*map(Path,sys.argv[1:]))
