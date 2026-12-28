"""Decode each chapter back to the exact frame sequence and inspect all saved field plates."""
from plans import *
import subprocess
from PIL import Image
import cv2 as cv
def verify(base,root):
    cv.setNumThreads(1)
    result={}
    for key in KEYS:
        raw=base/'movie'/(key+'.rgb')
        n=raw.stat().st_size//(1920*1080*3)
        clip=root/key/(key+'.mp4')
        cap=subprocess.Popen(['ffmpeg','-v','error','-xerror','-i',str(clip),'-an','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
        errors=[]
        with raw.open('rb') as f:
            for i in range(n):
                b=f.read(1920*1080*3)
                expected=np.frombuffer(b,dtype='u1')
                actual=np.frombuffer(cap.stdout.read(len(b)),dtype='u1')
                assert len(actual)==len(expected)
                errors.append(cv.norm(actual,expected,cv.NORM_L1)/len(expected))
        assert not cap.stdout.read(1) and cap.wait()==0
        assert max(errors)<5.
        masks=[]
        for name in (base/'field').glob(key+'*.png'):
            img=Image.open(name)
            if 'mask' in name.name:
                p=np.array(img)[:,:,0]
                y,x=np.nonzero(p>127)
                masks.append(int(min(y.min(),x.min(),len(p)-1-y.max(),p.shape[1]-1-x.max())))
            else:img.verify()
        assert len(masks)==32 and min(masks)>0
        result[key]=dict(frames=n,worst=int(np.argmax(errors)),mae=max(errors),movie=digest(clip),field_border=min(masks))
        print(key,n,round(max(errors),3),min(masks),flush=True)
    write(base/'films.json',result)
if __name__=='__main__':verify(*map(Path,sys.argv[1:3]))
