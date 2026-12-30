"""Independent browser and MP4 checks for the exact flight data."""
import sys,json,hashlib,base64,zipfile
from pathlib import Path
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import motion as M
from motion import A,GLB,sha,dump

def load(p):return json.loads(p.read_text('utf8'))

def surface(root,out,stem='Trident10'):
    file=out/(stem+'.glb')
    page=(out/'index.html').read_text('utf8')
    data=page.split('const RAW=',1)[1].split(';\n',1)[0]
    asset=json.loads(data)
    assert asset['sha']==sha(file) and base64.b64decode(asset['data'])==file.read_bytes()
    g=GLB(file);rows=load(root/'controls/positions.json')
    worst={}
    for row in rows:
        key=row['clip'];f=row['f']
        if key=='All':
            key='Takeoff' if f<84 else 'Hover' if f<228 else 'Dive'
            f-={'Takeoff':0,'Hover':84,'Dive':228}[key]
        m=A.frames(g,key,[f/60.])[0]
        for node in g.nodes:
            if 'mesh' not in node:continue
            name=node['name']
            a=g.doc['meshes'][node['mesh']]['primitives'][0]['attributes']
            p=g.array(a['POSITION']).astype(float)*1000.
            ix=[0,len(p)//4,len(p)//2,len(p)-1]
            pos=A.skin_subset(p[ix],g.array(a['JOINTS_0'])[ix],g.array(a['WEIGHTS_0'])[ix],m)
            err=np.linalg.norm(pos-1000*np.array(row['results'][name]),axis=1).max()
            if err>worst.get(name,[-1])[0]:worst[name]=[float(err),row['clip'],row['f']]
    peak=max(v[0] for v in worst.values())
    print('Browser',len(rows),'max mm',peak,flush=True)
    assert len(rows)==43 and len(worst)==14 and peak<.003
    return dict(sha=sha(file),count=len(rows),peakMM=peak,parts=worst)

def movie(folder,file,n):
    cuts=load(folder/'cuts.json')
    cap=cv2.VideoCapture(str(file))
    assert cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-60)<.001
    diffs=[]
    for s in cuts:
        assert len(diffs)==s['start']
        assert s['end']-s['start']==s.get('lead',0)+s.get('tail',0)+(18 if 'pause' in s else 0)+(s['b']-s['a'])/s['speed']
        moving=[]
        zone=np.s_[120:980,158:1740] if not s['cam'].startswith('tact') else np.s_[354:746,730:1190]
        for i in range(s['start'],s['end']+1):
            ok,x=cap.read()
            y=cv2.imread(str(folder/('%04d.jpg'%i)))
            assert ok and x.shape==y.shape==(1080,1920,3)
            diff=cv2.absdiff(x,y)
            diffs.append(float(max(diff.mean(),diff[zone].mean())))
            if i>s['start']:moving.append(float(cv2.absdiff(prev[zone],x[zone]).mean()))
            prev=x
        s['peakMotion']=max(moving);s['meanMotion']=float(np.mean(moving))
        print(s['cam'],s['end'],round(max(moving),3),round(s['meanMotion'],4),flush=True)
        assert s['peakMotion']>.02
    assert len(diffs)==n and not cap.read()[0] and max(diffs)<3.
    cap.release()
    summary=dict(frames=len(diffs),worst=float(np.max(diffs)),worstFrame=int(np.argmax(diffs)),sha=sha(file),cuts=cuts)
    print(file.name,summary['frames'],summary['worst'],summary['worstFrame'],flush=True)
    return summary

def seal(root,out,stem='Trident10'):
    b=load(root/'flight2/model.json')
    ff=out/(stem+'.glb')
    assert b['sha']==sha(ff)==sha(root/'studio'/ff.name)
    files=[stem+'.glb',stem+'.blend','index.html',stem+'.mp4','Tactics.mp4','Readme.txt','Preview.png']
    if stem=='Trident11':files.append('Compare.mp4')
    manifest={k:sha(out/k) for k in files}
    assert sha(root/'studio'/(stem+'.blend'))==manifest[stem+'.blend']
    assert load(root/'studio/read/deviation.json')['peakMM']<.01
    media=load(root/'media.json')
    assert media['browser']['sha']==b['sha'] and media['flight']['sha']==manifest[stem+'.mp4']
    if stem=='Trident11':assert media['pair']['sha']==manifest['Compare.mp4']
    assert media['tactics']['sha']==manifest['Tactics.mp4']
    count=0
    for name in M.LENGTHS:
        d=load(root/'flight2'/(name+'4.json'))
        assert d['sha']==b['sha'] and not d['faults'] and d['faultTest'][0]>0
        assert all(j[0]==d['count'] for j in d['joins'].values())
        assert not any(row[1] for samples in d['cgal'].values() for row in samples)
        count+=d['count']
    assert count==1427 and load(root/'stats.json')['sha']==b['sha']
    zpath=out/(stem+'.zip')
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name in files:z.write(out/name,name)
    with zipfile.ZipFile(zpath) as z:
        assert z.namelist()==files and z.testzip() is None
        for name in files:assert hashlib.sha256(z.read(name)).hexdigest()==manifest[name]
    manifest[zpath.name]=sha(zpath)
    dump(root/'verified.json',manifest)
    print(count,len(files),'files',zpath.stat().st_size,manifest[zpath.name])

if __name__=='__main__':
    root,out=map(Path,sys.argv[1:3])
    cv2.setNumThreads(1)
    stem=load(root/'flight2/model.json')['stem']
    assert stem in ('Trident10','Trident11')
    if sys.argv[3]=='media':
        report=dict(browser=surface(root,out,stem),flight=movie(root/'film',out/(stem+'.mp4'),1439),
                    tactics=movie(root/'tactic',out/'Tactics.mp4',562))
        if stem=='Trident11':report['pair']=movie(root/'pair',out/'Compare.mp4',432)
        dump(root/'media.json',report)
    elif sys.argv[3]=='seal':seal(root,out,stem)
    else:raise ValueError(sys.argv[3])
