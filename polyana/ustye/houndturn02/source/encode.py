"""Encode chapters from numbered Godot frames, then decode and verify every frame."""
from pathlib import Path
import cv2 as cv
import sys,json,hashlib,subprocess as sp
import numpy as np
cv.setNumThreads(2)
home=Path(__file__).resolve().parents[1]
label=sys.argv[1]
assert label in ('jumps','audit')
source=Path(sys.argv[2])
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
review=home/'review'
meta=read(home/'50-trials'/label/'shots.json')
assert not meta['errors'] and meta['mode']==label
assert not (home/'40-stage/logs'/(label+'-capture.err')).stat().st_size
assert read(home/'40-stage/logs'/(label+'-capture.json'))['code']==0
cards=read(home/'40-stage/Stand/cases.json')
jumps=label=='jumps'
book=cards[:6] if jumps else cards[6:17]
motion=read(home/'v02/motion.json')['clips']
rows=meta['frames']
out=[home/'Развороты 4К.mp4',home/'Развороты.mp4'] if jumps else [home/'Проверка лап.mp4']
def indices(id,view):return [i for i,v in enumerate(rows) if v[0]==id and v[1]==view]
def pose(ids,t):
    return min(ids,key=lambda x:abs(rows[x][2]-t))
seq=[];cuts=[]
for card in book:
    name=card['id']
    n=len(motion[name]['root'])-1
    key=card['samples'][0][0]
    ids=indices(name,'full' if jumps else 'inspect')
    assert len(ids)==n*2+1 and all(rows[t][2]==i*.5 for i,t in enumerate(ids))
    start=len(seq)
    if jumps:
        close=indices(name,'close')
        assert len(close)==n*2-31
        seq.extend([ids[0]]*14+ids[::2]+[ids[-1]]*16)
        slow=len(seq)
        seq.extend([ids[0]]*9+ids+[ids[-1]]*14)
        detail=len(seq)
        peak=pose(close,key)
        assert abs(rows[peak][2]-key)<.001 and abs(rows[peak][4]-12)<.2
        seq.extend(close[:close.index(peak)])
        stop=len(seq)
        seq.extend([peak]*47+close[close.index(peak):]+[close[-1]]*13)
    else:
        slow=start
        detail=start
        peak=pose(ids,key)
        seq.extend([ids[0]]*10+ids[:ids.index(peak)])
        stop=len(seq)
        seq.extend([peak]*44+ids[ids.index(peak):]+[ids[-1]]*12)
    cuts.append(dict(id=name,title=card['title'],begin=start,slow=slow,detail=detail,still=stop,end=len(seq)))
assert set(seq)==set(range(len(rows)))
print(label,len(rows),'frames to',len(seq),round(len(seq)/60,2),'seconds',flush=True)
files=[source/('%05d.jpg'%i) for i in range(len(rows))]
assert set(files)==set(source.iterdir())
for p in files:assert p.is_file() and not p.is_symlink() and p.stat().st_size>10000
if not any(p.exists() for p in out):
    graph='[0:v]scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p'
    if jumps:graph+=',split=2[master][s];[s]scale=1920:1080:flags=lanczos[hd]'
    else:graph+='[hd]'
    cmd=['ffmpeg','-n','-loglevel','error','-threads','3','-filter_complex_threads','3','-f','image2pipe','-c:v','mjpeg','-framerate','60','-i','-','-filter_complex',graph]
    opts=['-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','h264_nvenc','-preset','p6','-tune','hq','-rc','vbr','-b:v','0','-profile:v','high','-an','-movflags','+faststart']
    if jumps:cmd+=['-map','[master]',*opts,'-cq','17',str(out[0])]
    cmd+=['-map','[hd]',*opts,'-cq','17',str(out[-1])]
    with (review/(label+'-encode.log')).open('wb') as log:
        proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.DEVNULL,stderr=log,creationflags=sp.CREATE_NO_WINDOW)
        try:
            prev=-1
            for i in seq:
                if prev!=i:buf=files[i].read_bytes()
                proc.stdin.write(buf);prev=i
        finally:
            proc.stdin.close()
            assert proc.wait()==0
    assert (review/(label+'-encode.log')).stat().st_size==0
print('encoded',label,flush=True)
def tiny(frame):return cv.resize(frame,(160,90),interpolation=cv.INTER_AREA)
manifest=[];ref=[]
for i,p in enumerate(files):
    a=cv.imdecode(np.fromfile(p,np.uint8),1)
    h,w=a.shape[:2]
    assert (w,h)==((3840,2160) if jumps else (1920,1080))
    assert np.std(a[h//5:h*4//5,w//20:w*9//20])>9 and np.std(a[h//5:h*4//5,w*11//20:w*19//20])>9
    ref.append(tiny(a).astype('i2'))
    manifest.append([p.name,p.stat().st_size,sha(p)])
result=dict(cuts=cuts,frames=len(seq),duration=len(seq)/60,sequence=seq,files=manifest,outputs=[])
for path,w in zip(out,([3840,1920] if jumps else [1920])):
    meta_v=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,avg_frame_rate,duration,nb_frames','-of','json',str(path)]))['streams'][0]
    assert int(meta_v['nb_frames'])==len(seq) and meta_v['width']==w and meta_v['height']==w*9//16 and meta_v['avg_frame_rate']=='60/1'
    cap=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,4])
    errors=[]
    for i in seq:
        ok,img=cap.read()
        assert ok
        errors.append(float(np.abs(ref[i]-tiny(img)).mean()))
    assert not cap.read()[0] and max(errors)<6
    cap.release()
    result['outputs'].append(dict(path=path.name,sha256=sha(path),video=meta_v,max_mean_error=max(errors),worst=int(np.argmax(errors))))
    print('PASS',path.name,len(errors),max(errors),flush=True)
(review/(label+'-video.json')).write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')
