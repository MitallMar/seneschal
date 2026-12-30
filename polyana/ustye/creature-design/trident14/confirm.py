"""Verify the comparison in both halves, including the projected tip through the stroke."""
from pathlib import Path
import numpy as np,sys,cv2,hashlib,zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'trident10'))
from verify import surface,movie,GLB,A,dump,load,sha

def test(work,out):
    base=out/'Trident14.glb'
    trial=out/'Sting/Sting.glb'
    capture=work/'film'
    points=load(capture/'points.json')
    assert points['sha']==[sha(base),sha(trial)]
    assert sha(work/'b/Sting.glb')==sha(trial)==load(work/'b/results.json')['sha']
    assert load(work/'b/study.json')['source']==sha(base)
    assert sha(capture/'macro56.png')==sha(out/'Sting/Extension.png')
    assert sha(capture/'contact56.png')==sha(out/'Sting/Contact.png')
    browser=surface(work,out/'Sting','Sting')
    raw=points['samples']
    frames=np.array([r['f'] for r in raw])
    assert len(raw)==633
    errors=[]
    for i,src in enumerate([base,trial]):
        g=GLB(src)
        p,j,w,_=g.geometry()
        assert g.names[j[25099,0]]=='Sting' and w[25099,0]==1
        m=A.frames(g,'Dive',frames/60.)[:,7]
        expected=m[:,:3,:3]@(p[25099]*1000)+m[:,:3,3]
        err=np.linalg.norm(expected-1000*np.array([r['tip'][i] for r in raw]),axis=1)
        errors.append(float(err.max()))
    assert max(errors)<.001
    tips=np.array([r['xy'] for r in raw])
    for i,r in enumerate(raw):
        if r['shot']==1:
            assert tips[i,:,0].min()>0 and tips[i,:,0].max()<960
            assert tips[i,:,1].min()>0 and tips[i,:,1].max()<880
            if r['f']==56:delta=float(tips[i,1,1]-tips[i,0,1])
        elif r['f']==56:assert np.max(abs(tips[i,1]-tips[i,0]))<.01
    print('tip mm',errors,'macro px',delta,flush=True)
    assert 126<delta<130
    report=movie(capture,out/'Sting/Sting.mp4',681)
    cap=cv2.VideoCapture(str(out/'Sting/Sting.mp4'))
    halves=[]
    for i in range(681):
        ok,x=cap.read()
        assert ok
        d=cv2.absdiff(x,cv2.imread(str(capture/('%04d.jpg'%i))))
        halves.append([float(d[155:1035,a:a+960].mean()) for a in [0,960]])
    cap.release()
    result=np.max(halves,axis=0).tolist()
    assert max(result)<3.
    print('max per side',result)
    dump(work/'verified.json',dict(browser=browser,tipMM=errors,macroPixels=delta,halfMAE=result,film=report))
def seal(work,out):
    dest=out/'Sting'
    names=['Sting.glb','Sting.blend','Sting.mp4','index.html','Extension.png','Contact.png','Direction.png','Sting.txt']
    manifest={n:sha(dest/n) for n in names}
    study=load(work/'read/verified.json')
    movie=load(work/'verified.json')
    sweep=load(work/'b/sweep.json')
    assert manifest['Sting.glb']==sweep['sha']==study['sha']==movie['browser']['sha']
    assert manifest['Sting.blend']==study['blender']['sha'] and manifest['Sting.mp4']==movie['film']['sha']
    assert all(not x['faults'] for x in sweep['clips'].values())
    assert sum(x['count'] for x in sweep['clips'].values())==1427
    assert manifest['Direction.png']==sha(work/'Direction.png')
    assert manifest['Sting.txt']==sha(Path(__file__).with_name('Sting.txt'))
    zpath=dest/'Sting.zip'
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for n in names:z.write(dest/n,n)
    with zipfile.ZipFile(zpath) as z:
        assert z.namelist()==names and z.testzip() is None
        for n in names:assert hashlib.sha256(z.read(n)).hexdigest()==manifest[n]
    manifest[zpath.name]=sha(zpath)
    dump(work/'manifest.json',manifest)
    print(len(names),'files',zpath.stat().st_size,manifest[zpath.name])
if __name__=='__main__':
    cv2.setNumThreads(1)
    (seal if sys.argv[-1]=='seal' else test)(*map(Path,sys.argv[1:3]))
