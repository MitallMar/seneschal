"""Lossless frame ordering, held poses and two H.264 deliveries from the same 60 Hz render."""
import sys,json,subprocess as sp,hashlib
from pathlib import Path
import cv2 as cv
import numpy as np
cv.setNumThreads(2)
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1])
label=sys.argv[2] if len(sys.argv)>2 else 'pairfilm'
name='Гончая — 180°' if label=='pairfilm' else 'Гончая — 180° с отведением'
report=root/'review'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def info(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
meta=info(root/'50-trials'/label/'shots.json')
assert not meta['proof'] and not meta['errors'] and len(meta['frames'])==684
assert info(root/'40-stage/logs'/(label+'-capture.json'))['code']==0
assert not (root/'40-stage/logs'/(label+'-capture.err')).stat().st_size
seq=[];cuts=[]
def chapter(title,ids):
    cuts.append([title,len(seq)])
    seq.extend(ids)
def hold(i,n):return [i]*n
chapter('В обычном темпе',hold(0,28)+list(range(0,181,4))+hold(180,30))
chapter('Замедление в 4 раза',hold(0,13)+list(range(181))+hold(180,22))
chapter('Как на снимке',list(range(306,355))+hold(355,118)+list(range(355,407)))
chapter('Профиль целиком',list(range(181,242))+hold(242,50)+list(range(242,306)))
chapter('Облёт на паузе',hold(407,25)+list(range(407,498))+hold(497,35))
chapter('Правая лапа',list(range(498,547))+hold(547,60)+list(range(547,591)))
chapter('Левая лапа',list(range(591,640))+hold(640,60)+list(range(640,684)))
chapter('Повтор',hold(0,12)+list(range(181))+hold(180,35))
assert set(seq)==set(range(684))
print('frames',len(seq),cuts,flush=True)
files=[src/('%05d.jpg'%i) for i in range(684)]
assert all(f.is_file() and not f.is_symlink() and f.stat().st_size>50000 for f in files)
out=[root/(name+tag+'.mp4') for tag in [' 4К','']]
ref={}
def image(path):return cv.imdecode(np.fromfile(path,np.uint8),1)
def tiny(frame):return cv.resize(frame,(192,108),interpolation=cv.INTER_AREA)
for idx in (89,355,242,547,640):
    print(idx,meta['frames'][idx],flush=True)
    assert abs(meta['frames'][idx][1]-22.25)<1e-4
if not any(p.exists() for p in out):
    graph='[0:v]scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,split=2[master][s];[s]scale=1920:1080:flags=lanczos[hd]'
    options=['-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','h264_nvenc','-preset','p6','-tune','hq','-rc','vbr','-b:v','0','-profile:v','high','-an','-movflags','+faststart']
    cmd=['ffmpeg','-n','-loglevel','error','-threads','3','-filter_complex_threads','3','-f','image2pipe','-c:v','mjpeg','-framerate','60','-i','-','-filter_complex',graph,
          '-map','[master]',*options,'-cq','16',str(out[0]),'-map','[hd]',*options,'-cq','17',str(out[1])]
    with (report/(label+'-encode.log')).open('wb') as log:
        proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.DEVNULL,stderr=log,creationflags=sp.CREATE_NO_WINDOW)
        try:
            prev=-1
            for i in seq:
                if prev!=i:buf=files[i].read_bytes()
                proc.stdin.write(buf)
                prev=i
        finally:
            proc.stdin.close()
            assert proc.wait()==0
    assert (report/(label+'-encode.log')).stat().st_size==0
    for i,stem in ((89,'Разворот'),(355,'Лапы'),(242,'Профиль'),(547,'Правая'),(640,'Левая'),(542,'Складка')):
        target=root/((stem if label=='pairfilm' else stem+' Б')+'.png')
        cv.imencode('.png',cv.resize(image(files[i]),(1920,1080),interpolation=cv.INTER_LANCZOS4))[1].tofile(target)
manifest=[]
for i,p in enumerate(files):
    a=image(p)
    assert a.shape==(2160,3840,3) and np.std(a[400:1800,100:1800])>12 and np.std(a[400:1800,2000:3700])>12
    ref[i]=tiny(a).astype('i2')
    manifest.append([p.name,p.stat().st_size,sha(p)])
result=dict(cuts=cuts,frames=len(seq),duration=len(seq)/60,sequence=seq,files=manifest,outputs=[])
for path,w in zip(out,(3840,1920)):
    meta_v=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,avg_frame_rate,duration,nb_frames','-of','json',str(path)]))['streams'][0]
    assert int(meta_v['nb_frames'])==len(seq) and meta_v['width']==w and meta_v['height']==w*9//16 and meta_v['avg_frame_rate']=='60/1'
    cap=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,3])
    errors=[]
    for i in seq:
        ok,img=cap.read()
        assert ok
        errors.append(float(np.abs(ref[i]-tiny(img)).mean()))
    assert not cap.read()[0] and max(errors)<6
    cap.release()
    result['outputs'].append(dict(path=path.name,sha256=sha(path),video=meta_v,max_mean_error=max(errors),worst=int(np.argmax(errors))))
    print('PASS',path.name,len(errors),max(errors),flush=True)
(report/(label+'-video.json')).write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')
