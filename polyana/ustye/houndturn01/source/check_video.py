"""Decode both comparison cuts. Match every frame against its corresponding source and check every panel."""
from pathlib import Path
import cv2 as cv,numpy as np,sys,json,subprocess
from PIL import Image
cv.setNumThreads(2)
root=Path(__file__).parent.parent
label=sys.argv[1]
title={'turns':'Гончая — развороты','combo':'Гончая — повторная атака'}[sys.argv[2]]
folder=root/'50-trials'/label
frames=sorted((folder/'frames').iterdir())
shots=json.loads((folder/'shots.json').read_text())
assert not shots['errors'] and not shots['proof'] and len(frames)==shots['frames']==sum(r[2] for r in shots['shots'])
def decode(path):
    cmd=['ffmpeg','-nostdin','-hide_banner','-v','error','-xerror','-threads','3','-i',str(path),'-filter_threads','2','-vf','scale=256:144:flags=area:in_color_matrix=bt709,format=bgr24','-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as p:
        size=256*144*3
        while raw:=p.stdout.read(size):
            assert len(raw)==size
            yield np.frombuffer(raw,'uint8').reshape((144,256,3))
        assert p.wait()==0
def panels(a):
    for x in (2,130):
        for y in (16,):
            yield a[y:y+117,x:x+124]
def check(file,width,cache):
    video=decode(file)
    worst=(-1,-1)
    minstd=(999999,-1)
    err=[]
    for i,f in enumerate(frames):
        assert f.name==f'{i:05d}.jpg' and f.is_file() and not f.is_symlink()
        if width==3840:
            with Image.open(f) as im:assert im.size==(3840,2160)
            a=cv.imdecode(np.fromfile(f,np.uint8),cv.IMREAD_REDUCED_COLOR_4)
            assert a.shape==(540,960,3)
            cache[i]=cv.resize(a,(256,144),interpolation=cv.INTER_AREA)
        z=next(video)
        delta=cv.absdiff(z,cache[i])
        mae=float(delta.mean())
        worst=max(worst,(max(float(p.mean()) for p in panels(delta)),i))
        minstd=min(minstd,(min(float(p.std()) for p in panels(z)),i))
        assert mae<5 and worst[0]<7 and minstd[0]>3,(i,mae,worst,minstd)
        err.append(mae)
    assert next(video,None) is None
    return dict(width=width,frames=len(err),mean=float(np.mean(err)),worst=int(np.argmax(err)),peak=max(err),worst_panel=worst,min_panel_std=minstd)
cache=np.empty((len(frames),144,256,3),np.uint8)
report={'files':len(frames),'bytes':sum(f.stat().st_size for f in frames)}
for suffix,width in [(' 4К',3840),('',1920)]:
    result=check(root/(title+suffix+'.mp4'),width,cache)
    report[str(width)]=result
    print('DECODED',result,flush=True)
(root/'review'/(label+'-decode.json')).write_text(json.dumps(report,indent=2))
