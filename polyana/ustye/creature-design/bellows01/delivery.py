"""Audit the delivered scale video, camera evidence and recorded outputs."""
import cv2 as cv,numpy as np,json,hashlib,sys
from pathlib import Path
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src.parents[2]/'tools'/'capture01'))
import camera
cv.setNumThreads(3)
def bounds(img):
    b,g,r=img.astype('f').transpose(2,0,1)
    mask=(r>1.6*g)&(b>.82*g)&(r>55)
    data=cv.connectedComponentsWithStats(mask.astype('uint8'),8)[2][1:]
    return list(map(int,data[np.argmax(data[:,4])]))
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def audit(root):
    folder=root/'Review'
    paths=['Review/Bellows-scale.mp4','Review/Bellows-folds.mp4','Player/Compare.html',
        'P17/Pressure-driver.blend','Art03/Bellows.blend','Art03/Compact4.blend','Review/Bellows-200.gif']
    out=dict(sha={f:digest(root/f)for f in paths})
    for movie in ('scale','folds'):
        proof=json.loads((folder/(movie+'.json')).read_text())
        assert out['sha']['Review/Bellows-'+movie+'.mp4']==proof['sha256']
        assert proof['fps']==60 and max(proof['peak'])<3.0
    trace=[]
    cap=cv.VideoCapture(str(folder/'Bellows-scale.mp4'))
    for tick in range(540):
        ok,x=cap.read()
        assert ok
        if tick in [0,38,76,145,153,161,168,174,186,213,269,270,415,444]:
            grid={}
            for i,size in enumerate([150,200,250,300]):
                a=960*(i%2);b=352+411*(i//2)
                grid[size]=[bounds(x[b-130:b+130,a+c-126:a+c+126]) for c in [485,775]]
            trace.append(dict(f=tick,data=grid))
    assert not cap.read()[0]
    cap.release()
    out['mask']=trace
    for i in [150,200,250,300]:
        h=[[z[3] for z in rec['data'][i]] for rec in trace if rec['f'] in [0,145,174]]
        assert all(h[1][k]>h[0][k]>h[2][k] for k in [0,1])
        print(i,'heights',h)
    cams={}
    for take in ('front','between','compressed'):
        folder=root/'Art03'/take
        poses=list(sorted(folder.glob('*.png.frame.json')))
        ref,_=camera.decode(Path(str(poses[0])[:-11]))
        checks=[]
        for p in poses:
            entry,_=camera.decode(Path(str(p)[:-11]))
            info=camera.compare(ref,entry)
            assert info['same_pixel_map']
            checks.append(p.name[:4])
        cams[take]=checks
    out['cameras']=cams
    print('Camera checks', {k:len(v)for k,v in cams.items()})
    (root/'delivery.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':audit(Path(sys.argv[1]))
