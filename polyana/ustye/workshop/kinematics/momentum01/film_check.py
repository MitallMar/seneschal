"""Validate the custom two-view timeline against every original movie frame."""
from pathlib import Path
import sys
import argparse
import cv2
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import dump,read,sha


def sample(x):
    return cv2.resize(x,(320,180),interpolation=cv2.INTER_AREA).astype(float)


def check(frames,movie):
    cv2.setNumThreads(1)
    story=read(frames/"cuts.json")
    cap=cv2.VideoCapture(str(movie))
    assert cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-30)<.001
    assert len(list(frames.glob("*.jpg")))==story["total"]
    measures=[]
    prev=None
    for part in story["cuts"]:
        assert len(measures)==part["start"]
        activity=[]
        positions=[]
        for i in range(part["count"]):
            ok,frame=cap.read()
            assert ok and frame.shape==(900,1600,3)
            reference=cv2.imread(str(frames/f"{len(measures):05d}.jpg"))
            assert reference.shape==frame.shape
            x,y=sample(reference),sample(frame)
            fields=[]
            for j in (0,160):
                a=x[26:153,j+10:j+150]
                b=y[26:153,j+10:j+150]
                assert np.std(b)>10
                fields.append(float(np.abs(a-b).mean()))
            measures.append([float(np.abs(x-y).mean()), *fields])
            if prev is not None and i>0:
                activity.append(float(np.abs(y[28:148]-prev[28:148]).mean()))
            prev=y
            positions.append(len(measures)-1)
        if part["speed"]>0:
            assert max(activity)>.05,part
        part["peak_frame_change"]=max(activity)
    cap.release()
    assert len(measures)==story["total"]
    peak=np.array(measures).max(axis=0)
    assert max(peak)<3
    return dict(sha256=sha(movie),count=len(measures),worst_mean_difference_255=peak,
                peak_at=np.argmax(measures,axis=0),cuts=story["cuts"])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("folder",type=Path)
    cli.add_argument("--frames",default="frames01")
    a=cli.parse_args()
    record=check(a.work/a.frames,a.folder/"Comparison.mp4")
    dump(a.work/"movie-verified.json",record)
    print("Verified",record["count"],"frames. Peak mean absolute differences",record["worst_mean_difference_255"])
