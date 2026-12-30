"""Check the encoded single movie against every original, including two viewing regions."""
import argparse
import hashlib
import json
from pathlib import Path
import cv2
import numpy as np

def verify(folder):
    frames = folder / 'frames'
    timing = json.loads((frames / 'shots.json').read_text('utf8'))
    path = folder / 'Trident.mp4'
    cap = cv2.VideoCapture(str(path))
    assert cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-30)<.001
    assert len(list(frames.glob('*.jpg')))==len(timing)==584
    diffs=[]
    last=None
    changes = {name:[0.,0.] for name in ['00','01','10','11']}
    for i,rec in enumerate(timing):
        ok,actual=cap.read()
        orig=cv2.imread(str(frames/f'{i:04d}.jpg'))
        assert ok and orig.shape==actual.shape==(900,1600,3)
        delta=cv2.absdiff(actual,orig)
        parts=(np.s_[210:620,50:1000],np.s_[195:679,1020:1540])
        diffs.append([delta.mean(),*[delta[s].mean() for s in parts]])
        if last is not None and 0<rec['t']<1:
            change=cv2.absdiff(actual,last)
            key=str(int(rec['fast']))+str(rec['dir'])
            changes[key]=[max(v,float(change[s].mean())) for s,v in zip(parts,changes[key])]
        last=actual
    assert not cap.read()[0]
    cap.release()
    errors=np.asarray(diffs).max(axis=0)
    assert max(errors)<3 and min(min(p) for p in changes.values())>.1
    return dict(frames=len(timing),duration=len(timing)/30,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                peak_mean_difference=errors.tolist(),movement=changes)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    cv2.setNumThreads(1)
    print(json.dumps(verify(parser.parse_args().folder),indent=2))
