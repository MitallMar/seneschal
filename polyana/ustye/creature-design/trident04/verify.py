"""One review movie, two poses per end and all sampled positions in the page."""
from pathlib import Path
import numpy as np
import cv2,json,sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit

def read(f):return json.loads(f.read_text('utf8'))

def verify(root,out):
    g=audit.GLB(out/'Trident04.glb')
    assert all(audit.sha(out/name)==audit.sha(root/'r4'/name) for name in ['Trident04.glb','Mirror.glb'])
    report=read(root/'r4/audit4.json')
    assert not any(any(r) for r in report['topology'].values())
    assert not any(clip['hits'] for clip in report['clips'].values())
    assert report['loopError']<.001 and 'Lid/Long' in report['fault']
    errors=[]
    samples=read(root/'ui01/sample.json')
    assert len(samples)==16
    for s in samples:
        matrix=(g.forward(s['clip'],[s['f']/60])@g.bind)[0]
        for tag,ref in s['positions'].items():
            node=next(n for n in g.nodes if n['name']==tag)
            a=g.doc['meshes'][node['mesh']]['primitives'][0]['attributes']
            x=g.array(a['POSITION'])
            j=g.array(a['JOINTS_0'])[:,0]
            idx=[0,len(x)//2,len(x)-1]
            v=audit.w.k.act(matrix[j[idx],:3,:3],x[idx])+matrix[j[idx],:3,3]
            errors.append(float(audit.w.k.norm(v-ref).max()*1000))
    assert max(errors)<.001,max(errors)
    cv2.setNumThreads(1)
    movie=out/'Trident04.mp4'
    shots=read(root/'movie/cuts.json')
    cap=cv2.VideoCapture(str(movie))
    assert cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-30)<.001
    diffs=[]
    for cut in shots['cuts']:
        assert len(diffs)==cut['offset']
        changes=[]
        for i in range(cut['count']):
            ok,x=cap.read()
            y=cv2.imread(str(root/'movie'/('%04d.jpg'%len(diffs))))
            assert ok and x.shape==y.shape==(900,1600,3)
            d=cv2.absdiff(x,y)
            diffs.append([d.mean(),d[140:812,220:1390].mean()])
            if i:changes.append(cv2.absdiff(prev,x)[140:812,220:1390].mean())
            prev=x
        assert max(changes)>.02
    assert len(diffs)==shots['total']==643 and not cap.read()[0] and np.max(diffs)<3.
    cap.release()
    summary=dict(frames=len(diffs),worst=float(np.max(diffs)),browserDeviationMM=max(errors),movie=audit.sha(movie))
    (root/'verified.json').write_text(json.dumps(summary,indent=2))
    print(summary)

if __name__=='__main__':verify(Path(sys.argv[1]),Path(sys.argv[2]))
