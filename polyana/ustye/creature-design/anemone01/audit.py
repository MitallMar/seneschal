"""Final proof over the closed files in the local study."""
import sys,json,hashlib,zipfile
from pathlib import Path
import cv2 as cv,numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plates import sha,load,save,frame
def audit(d):
    summary=load(d/'verified.json')
    summary['between']=load(d/'between.json')
    assert all(not c['errors'] for c in summary['between'].values())
    summary['screens']={}
    for mode in ('Game','Body','Face'):
        folder=d/'Full'/mode
        info=load(folder/'verified.json')
        assert info['count']==1950 and info['pairs']==1380 and info['previous']==285
        summary['screens'][mode]=info
        assert len(list(folder.glob('*.png')))==1950
        if mode!='Face':
            x,y,r,b=info['bounds']
            rect=(126,0,666,808) if mode=='Body' else (73,107,439,393)
            assert x>=rect[0] and y>=rect[1] and r<=rect[2] and b<=rect[3]
    movies=summary['movies']={}
    for name in ['Compare','Game','Mouth']:
        p=d/(name+'.mp4')
        item=load(p.with_suffix('.json'))
        assert sha(p)==item['sha256'] and item['max_mae']<4
        v=cv.VideoCapture(str(p))
        assert round(v.get(cv.CAP_PROP_FPS),4)==60 and v.get(cv.CAP_PROP_FRAME_COUNT)==1380
        v.release()
        movies[name]=item
    origin=d.parent/'Input/Spitter01/v02'
    summary['origin']=sha(origin/'Spitter.glb')
    summary['files']={k:sha(d/k) for k in ['Anemone.blend','Spitter.glb','Stage.zip']}
    summary['fps']=60
    assert sha(d/'Spitter.glb')==sha(d/'Stage/stage/Spitter/Spitter.glb')
    assert 'CONTROLS OK' in (d/'Stage/test.out').read_text('utf8')
    assert not (d/'Stage/test.err').read_bytes() and (d/'Stage/test.exit').read_text().strip()=='0'
    with zipfile.ZipFile(d/'Stage.zip') as z,zipfile.ZipFile(origin/'Stage.zip') as original:
        for f in original.namelist():
            if f.startswith('Spitter/') and f!='Spitter/Spitter.glb':
                assert z.read(f)==original.read(f)
    # Activity at the game scale. Compare fixed lighting, identical timing.
    folder=d/'Full/Game'
    def read(c,t):
        p=folder/('%s-O-%03d.png'%(c,t))
        return cv.imdecode(np.fromfile(p,'u1'),-1)
    def overlaps(a,b):
        x,y=a[:,:,3]>127,b[:,:,3]>127
        return float(np.sum(x^y)/np.sum(x|y))
    summary['silhouette']={}
    for clip,ref,n in [('Anemone','Idle',1080),('Attend','Watch',300)]:
        rest=read(ref,0)
        pairs=np.array([[overlaps(rest,read(clip,t)),overlaps(rest,read(ref,t%(270 if ref=='Idle' else 300)))] for t in range(n)])
        summary['silhouette'][clip]=dict(mean=pairs.mean(axis=0).tolist(),peak=pairs.max(axis=0).tolist())
    print(summary['silhouette'])
    save(d/'Review.json',summary)
if __name__=='__main__':audit(Path(sys.argv[1]))