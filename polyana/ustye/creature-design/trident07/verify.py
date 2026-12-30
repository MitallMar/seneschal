"""Independent browser and movie checks, then seal the delivery manifest."""
import cv2,json,sys,hashlib,zipfile,base64
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as A
from export import GLB,sha,dump

def load(file):
    return json.loads(file.read_text('utf8'))

def browser(root,out,stem='Trident07'):
    file=out/(stem+'.glb')
    page=(out/'index.html').read_text('utf8')
    data=page.split('const RAW=',1)[1].split(';\n',1)[0]
    asset=json.loads(data)
    assert asset['sha']==sha(file) and base64.b64decode(asset['data'])==file.read_bytes()
    g=GLB(file)
    rows=load(root/'ui2/positions.json')
    worst={}
    for row in rows:
        m=A.frames(g,row['clip'],[row['f']/60])[0]
        for node in g.nodes:
            if 'mesh' not in node:continue
            name=node['name']
            attrs=g.doc['meshes'][node['mesh']]['primitives'][0]['attributes']
            p=g.array(attrs['POSITION']).astype(float)*1000.
            ids=[0,len(p)//3,len(p)//2,len(p)-1]
            pos=A.skin_subset(p[ids],g.array(attrs['JOINTS_0'])[ids],g.array(attrs['WEIGHTS_0'])[ids],m)
            err=np.linalg.norm(pos-1000*np.array(row['positions'][name]),axis=1).max()
            if err>worst.get(name,[-1])[0]:worst[name]=[float(err),row['clip'],row['f']]
    peak=max(v[0] for v in worst.values())
    assert len(rows)==28 and len(worst)==14 and peak<.01
    print('Browser',len(rows),'max mm',peak)
    return dict(sha=sha(file),count=len(rows),peakMM=peak,parts=worst)

def movie(root,out,stem='Trident07'):
    cv2.setNumThreads(1)
    film=out/(stem+'.mp4')
    cuts=load(root/'film/cuts.json')
    cap=cv2.VideoCapture(str(film))
    assert cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-30)<.001
    diffs=[]
    for s in cuts:
        assert len(diffs)==s['start']
        assert s['end']-s['start']==s['lead']+s['tail']+(s['b']-s['a'])/(s['speed']*2)
        regions=[np.s_[158:770,52:790],np.s_[158:770,810:1548]] if s.get('pair') else [np.s_[120:843,275:1325]]
        moving=[]
        for i in range(s['start'],s['end']+1):
            ok,x=cap.read()
            y=cv2.imread(str(root/'film'/('%04d.jpg'%i)))
            assert ok and x.shape==y.shape==(960,1600,3)
            d=cv2.absdiff(x,y)
            diffs.append(float(max(d.mean(),*(d[q].mean() for q in regions))))
            if i>s['start']:
                moving.append([cv2.absdiff(prev[q],x[q]).mean() for q in regions])
            prev=x
        s['peakMotion']=np.max(moving,axis=0).tolist()
        s['meanMotion']=np.mean(moving,axis=0).tolist()
        assert min(s['peakMotion'])>.35,(s['head'],s['peakMotion'])
    assert len(diffs)==850 and not cap.read()[0] and max(diffs)<3.
    cap.release()
    summary=dict(frames=len(diffs),worst=float(np.max(diffs)),worstFrame=int(np.argmax(diffs)),sha=sha(film),cuts=cuts)
    print('Film',summary['frames'],summary['worst'],summary['worstFrame'],flush=True)
    return summary

def seal(root,out,stem='Trident07'):
    g=out/(stem+'.glb');h=sha(g)
    a=root/'a2';ready=root/'ready'
    assert h==sha(a/g.name)
    files=[stem+'.glb',stem+'.blend','Pose.blend','index.html',stem+'.mp4','Readme.txt','Preview.png']
    manifest={name:sha(out/name) for name in files}
    for name in files[:3]:assert sha(ready/name)==manifest[name]
    total=0
    for name in ['Unfurl','Guard','Left','Right']:
        s=load(a/(name+'4.json'))
        assert s['sha']==h and s['hz']==240 and not s['faults'] and s['loop']<.001 and s['faultTest'][0]>0
        assert all(j[0]==s['count'] for j in s['joins'].values())
        assert not any(row[1] for samples in s['cgal'].values() for row in samples)
        total+=s['count']
    assert total==3220
    assert load(a/'gaps1.json')['sha']==load(a/'measures.json')['sha']==h
    for part in ['hand','read']:
        report=load(ready/part/'deviation.json')
        assert report['sha']==h and report['peakMM']<.1
    assert load(ready/'hand/hand.json')['delta']['Membrane.L']>15.
    record=load(root/'media.json')
    assert record['browser']['sha']==h and record['film']['sha']==manifest[stem+'.mp4']
    zipname=out/(stem+'.zip')
    with zipfile.ZipFile(zipname,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name in files:z.write(out/name,name)
    with zipfile.ZipFile(zipname) as z:
        assert z.namelist()==files and z.testzip() is None
        for name in files:assert hashlib.sha256(z.read(name)).hexdigest()==manifest[name]
    manifest[zipname.name]=sha(zipname)
    dump(root/'verified.json',manifest)
    print(total,'poses',len(files),'files',zipname.stat().st_size,manifest[zipname.name])

if __name__=='__main__':
    root,out=map(Path,sys.argv[1:3])
    stem='Trident09' if load(root/'a2/model.json').get('stem')=='Trident09' else 'Trident07'
    if sys.argv[3]=='media':dump(root/'media.json',dict(browser=browser(root,out,stem),film=movie(root,out,stem)))
    elif sys.argv[3]=='seal':seal(root,out,stem)
    else:raise ValueError(sys.argv[3])
