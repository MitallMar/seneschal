"""One abdominal stroke in Dive. No translation or scale of the sting or of the animal."""
import sys,json
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'trident10'))
from motion import A,GLB,dump,sha

SOURCE='88eca9fbcfef92c0981df1a96a17d37546e10b7c02fe82619b480544480acf50'
JOINTS=['Abdomen','Belly','Sheath']
# The proximal segment leads both the windup and recoil. The sheath catches up last.
# Positive values swing the chain down and back under the chest in its own frame.
CURVE=[
    (0,0,0,0),(32,0,0,0),(35,.27,.12,0),(39,1.30,1.56,1.34),
    (43,2.38,4.40,6.35),(45,2.65,6.00,9.35),(47,2.44,6.85,12.85),
    (48,2.20,6.74,14.53),(49,1.88,6.23,15.59),(50,1.42,5.40,15.15),
    (51,.91,4.16,12.12),(52,.44,2.44,7.77),(53,.14,1.02,3.77),
    (54,.02,.22,.93),(55,0,0,0),(56,0,0,0),
    (57,.20,.30,.20),(58,.75,1.50,2.20),(59,1.30,2.80,5.40),
    (60,1.53,3.63,8.35),(61,1.39,3.81,10.05),(62,1.09,3.56,10.43),
    (65,.25,1.21,6.09),(68,-.10,.01,1.65),(70,-.06,-.23,-.33),
    (72,0,-.12,-.78),(76,0,0,0),(128,0,0,0)
]

def read(f):return json.loads(f.read_text('utf8'))

def channels(g):
    a=g.clips['Dive']
    return {(g.names[ch['target']['node']],ch['target']['path']):a['samplers'][ch['sampler']]
            for ch in a['channels']}

def check_delta(old,new):
    assert old.doc==new.doc and len(old.bin)==len(new.bin)
    allowed=np.zeros(len(old.bin),bool)
    tracks=channels(old)
    assert ('Sting','translation') not in tracks
    changed={}
    for name in JOINTS:
        s=tracks[name,'rotation']
        a=old.doc['accessors'][s['output']]
        v=old.doc['bufferViews'][a['bufferView']]
        off=v['byteOffset']
        q1,q2=(g.array(s['output']) for g in (old,new))
        keys=np.flatnonzero(np.any(q1!=q2,axis=1))
        assert np.all((keys>32)&(keys<76)&(keys!=55)&(keys!=56)) and len(keys)>20
        assert np.max(abs(np.linalg.norm(q2,axis=1)-1))<.000001
        assert np.min(np.sum(q2[:-1]*q2[1:],axis=1))>.99
        allowed[off:off+v['byteLength']]=True
        changed[name]=len(keys)
    assert np.array_equal(np.frombuffer(old.bin,'u1')[~allowed],np.frombuffer(new.bin,'u1')[~allowed])
    return changed

def build(source,out,full=False):
    base=source/'Trident15.glb'
    book=read(source/'model.json')
    assert sha(base)==book['sha']==SOURCE and book['hit']==56 and book['beat']==6
    g=GLB(base)
    # Copy the complete GLB and patch only the pre-existing quaternion samples.
    raw=bytearray(base.read_bytes())
    header=28+int.from_bytes(raw[12:16],'little')
    assert raw[header:]==g.bin
    a=np.asarray(CURVE)
    degrees=PchipInterpolator(a[:,0],a[:,1:])(np.arange(129))
    # Keep the forward sweep, but reduce strain in the web attached to the chest.
    if not full:degrees*=[.38,.55,1.]
    reference={}
    for k,name in enumerate(JOINTS):
        s=channels(g)[name,'rotation']
        assert np.max(abs(g.array(s['input']).reshape(-1)*60.-np.arange(129)))<.0001
        view=g.doc['bufferViews'][g.doc['accessors'][s['output']]['bufferView']]
        q=g.array(s['output']).copy()
        reference[name]=q.ravel().tolist()
        ids=np.flatnonzero(abs(degrees[:,k])>1.e-8)
        # Rig X is opposed to the GLB world X axis in these three rest frames.
        assert np.allclose(g.bind[g.names.index(name),0,:3],[-1,0,0])
        rot=Rotation.from_quat(q[ids])*Rotation.from_euler('x',-degrees[ids,k,None],degrees=True)
        q[ids]=rot.as_quat()
        start=header+view['byteOffset']
        assert q.nbytes==view['byteLength']
        raw[start:start+q.nbytes]=q.astype('<f4').tobytes()
    out.mkdir()
    dest=out/'Trident16.glb'
    with dest.open('xb') as f:f.write(raw)
    h=GLB(dest)
    book.update(sha=sha(dest),stem='Trident16',source=SOURCE)
    dump(out/'model.json',book)
    dump(out/'before.json',reference)
    delta=check_delta(g,h)
    print('GLB',book['sha'],len(raw),delta,flush=True)
    return g,h,book

def screen(g,h,b,out):
    p,j,w,f=g.geometry()
    nb=sum(b['parts'][k][0] for k in ('Body','BodyInside'))
    nf=sum(b['parts'][k][1] for k in ('Body','BodyInside'))
    x,idx,inv=np.unique(p[:nb]*1000,axis=0,return_index=True,return_inverse=True)
    tri=inv[f[:nf]]
    edges=np.unique(np.sort(tri[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),1),axis=0)
    weights=w[idx];joints=j[idx]
    edge_mask=np.any(np.isin(joints,[4,5,6,7])&(weights>0),1)[edges].any(1)
    edges=edges[edge_mask]
    def norms(q):return np.linalg.norm(q[edges[:,1]]-q[edges[:,0]],axis=1)
    sample=np.arange(32,77)
    new=A.frames(h,'Dive',sample/60.)
    old=A.frames(g,'Dive',sample/60.)
    rows=[]
    for fr,r,t in zip(sample,new,old):
        a,before=[A.skin_subset(x,joints,weights,m) for m in [r,t]]
        shift=np.linalg.norm(a-before,axis=1)
        tip=a[inv[b['rawTip']]]
        # Measure actual visible skin, not the end of the last bone.
        local=(tip-r[1,:3,3])@r[1,:3,:3]
        strn=norms(a)/np.maximum(norms(before),1.e-8)
        row=dict(frame=int(fr),tipToTarget=(tip-b['target']).tolist(),relative=local.tolist(),
                 maxMM=float(shift.max()),strain=np.percentile(strn,[0,.1,1,50,99,99.9,100]).tolist())
        if fr in [39,45,48,49,50,51,52,53,54,55,56,57,58,60,62,70]:
            print(fr,'tip',local[1:].round(1),'offset',round(shift.max(),2),'clearance',round(row['tipToTarget'][1],2),
                  'edge ratios',np.round(row['strain'],3),flush=True)
        rows.append(row)
    dump(out/'trial.json',rows)
if __name__=='__main__':
    source,out=map(Path,sys.argv[1:3])
    screen(*build(source,out,'full' in sys.argv[3:]),out)
