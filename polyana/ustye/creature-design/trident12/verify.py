"""Read back the immutable model, sample the six material views, then check both film halves."""
from pathlib import Path
import cv2,numpy as np
import sys,json,hashlib,base64,zipfile

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def verify(root,src,out):
    original=src/'Trident11.glb'
    page=(out/'index.html').read_text('utf8')
    data=json.loads(page.split('const RAW=',1)[1].split(';\n',1)[0])
    assert sha(original)==data['sha']=='e585368a65d9f81987ed7171fc3cc5d52234de8605724a484eba357b602b4b01'
    assert base64.b64decode(data['data'])==original.read_bytes()
    checks=json.loads((root/'qa/checks.json').read_text('utf8'))
    assert len(checks['views'])==8
    for i in [0,1]:
        views=[r for r in checks['views'] if r['k']==i]
        assert [r['skin'] for r in views]==[0,1,2,3]
        assert all(r['points']==views[0]['points'] for r in views)
    diffs={}
    for name in ['Sheet','Front','Dusk','Rest','Spread']:
        path=out/(name+'.png')
        assert sha(path)==sha(root/'boards'/path.name)
        pic=cv2.imread(str(path))
        assert pic.shape in [(1650,2160,3),(1050,2400,3)]
        rows=2 if pic.shape[0]==1650 else 1
        for j,row in enumerate(np.array_split(pic[110:-55],rows)):
            tiles=np.split(row[80:-25],3,axis=1)
            diff=[float(cv2.absdiff(a,b).mean()) for a,b in zip(tiles,tiles[1:]+tiles[:1])]
            assert min(diff)>1
            diffs[name+str(j)]=diff
    film=out/'Chitin.mp4'
    cap=cv2.VideoCapture(str(film))
    assert cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-30)<.001
    err=[];travel=[]
    for i in range(288):
        ok,x=cap.read();y=cv2.imread(str(root/'film'/('%04d.jpg'%i)))
        assert ok and x.shape==y.shape==(1080,1920,3)
        err.append([float(b.mean()) for b in np.split(cv2.absdiff(x,y)[174:900],3,axis=1)])
        if i%144!=0:travel.append([float(b.mean()) for b in np.split(cv2.absdiff(prev,x)[174:900],3,axis=1)])
        prev=x
    assert not cap.read()[0] and np.max(err)<3 and np.min(np.mean(travel,0))>.12
    cap.release()
    summary=dict(sha=data['sha'],frames=len(err),maxDiff=float(np.max(err)),peakFrame=int(np.argmax(np.max(err,axis=1))),moves=np.mean(travel,0).tolist(),boards=diffs)
    print(summary['frames'],summary['maxDiff'],summary['peakFrame'],summary['moves'])
    files=['index.html','Sheet.png','Rest.png','Spread.png','Front.png','Dusk.png','Chitin.mp4']
    hashes={k:sha(out/k) for k in files}
    dest=out/('Trident13.zip' if data.get('mineral') else 'Trident12.zip')
    with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name in files:z.write(out/name,name)
    with zipfile.ZipFile(dest) as z:
        assert z.namelist()==files and z.testzip() is None
        for name in files:assert hashlib.sha256(z.read(name)).hexdigest()==hashes[name]
    hashes[dest.name]=sha(dest)
    print(dest.stat().st_size,hashes[dest.name][:12])
    with (root/'verified.json').open('x') as fp:json.dump(dict(hashes=hashes,**summary),fp,indent=2)
if __name__=='__main__':
    cv2.setNumThreads(1)
    verify(*map(Path,sys.argv[1:4]))
