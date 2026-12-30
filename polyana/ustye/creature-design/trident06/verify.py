"""One side-by-side video, two regions per frame, four segments from the same page."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
import cv2

def check(root):
    cv2.setNumThreads(1)
    movie=root/'Trident06.mp4'
    cuts=json.loads((root/'film/cuts.json').read_text('utf8'))
    cap=cv2.VideoCapture(str(movie))
    assert cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-30)<.001
    diffs=[]
    regions=[np.s_[140:820,40:790],np.s_[140:820,810:1560]]
    for s in cuts:
        assert len(diffs)==s['start']
        moving=[]
        for i in range(s['start'],s['end']+1):
            ok,x=cap.read()
            y=cv2.imread(str(root/'film'/('%04d.jpg'%i)))
            assert ok and x.shape==y.shape==(960,1600,3)
            d=cv2.absdiff(x,y)
            diffs.append([d.mean(),*(d[q].mean() for q in regions)])
            if i>s['start']:
                moving.append([cv2.absdiff(prev[q],x[q]).mean() for q in regions])
            prev=x
        s['peakMotion']=np.max(moving,axis=0).tolist()
        s['meanMotion']=np.mean(moving,axis=0).tolist()
        assert min(s['peakMotion'])>.5
    assert len(diffs)==584 and not cap.read()[0] and np.max(diffs)<3.
    cap.release()
    summary=dict(frames=len(diffs),worst=float(np.max(diffs)),worstFrame=int(np.argmax(np.max(diffs,axis=1))),
                 sha=hashlib.sha256(movie.read_bytes()).hexdigest(),cuts=cuts)
    (root/'verified.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    print(summary)
if __name__=='__main__':check(Path(sys.argv[1]))
