"""Verify the comparison switch and every exported frame, then seal the standalone result."""
from pathlib import Path
import sys,hashlib,zipfile,json
import numpy as np, cv2
from scipy.spatial.transform import Rotation
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'trident10'))
from verify import surface,GLB,A,sha,load,dump

def sample_tip(g,frames,tip):
    matrices=A.frames(g,'Dive',np.asarray(frames)/60.)
    p,j,w,_=g.geometry()
    assert j[tip,0]==7 and w[tip,0]==1
    return matrices[:,7,:3,:3]@(p[tip]*1000)+matrices[:,7,:3,3]

def switch(root,assets,tip):
    rows=load(root/'switch/tracks.json')
    result=[]
    for old,g in zip([True,False],assets):
        selection=[r for r in rows if r['old']==old]
        frames=[r['f'] for r in selection]
        assert np.array_equal(frames,np.arange(64,153)/2.)
        measured=1000*np.asarray([r['tip'] for r in selection])
        err=np.linalg.norm(sample_tip(g,frames,tip)-measured,axis=1)
        world=g.forward('Dive',np.asarray(frames)/60.)
        local=np.linalg.inv(world[:,[1,4,5,6]])@world[:,[4,5,6,7]]
        q=Rotation.from_quat(np.array([r['q'] for r in selection]).reshape(-1,4))
        rotation=float(np.max(abs(q.as_matrix()-local[:,:,:3,:3].reshape(-1,3,3))))
        assert err.max()<.001 and rotation<.00001
        result.append(dict(old=old,count=len(selection),tipMM=float(err.max()),rotation=rotation))
    return result

def movie(folder,file,n,mode,assets,tip):
    trace=load(folder/(mode+'.json'))
    cuts=load(folder/'cuts.json')
    samples=trace['rows']
    assert len(samples)==n
    for k,g in enumerate(assets):
        subset=[r for r in samples if k or len(r['poses'])==2]
        if not subset:continue
        pos=sample_tip(g,[r['f'] for r in subset],tip)
        measured=1000*np.array([r['poses'][min(k,len(r['poses'])-1)]['tip'] for r in subset])
        assert np.max(np.linalg.norm(pos-measured,axis=1))<.001
    cap=cv2.VideoCapture(str(file))
    assert cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-60)<.001
    diffs=[]
    for idx,cut in enumerate(cuts):
        pair=mode=='pair' or 'zoom' in cut
        assert len(diffs)==cut['start'] and cut['end']-cut['start']==(cut['b']-cut['a'])/cut['speed']
        moving=[]
        for i in range(cut['start'],cut['end']+1):
            frame=cut['a']+(i-cut['start'])*cut['speed']
            assert samples[i]['index']==idx and samples[i]['f']==frame
            ok,q=cap.read()
            p=cv2.imread(str(folder/('%04d.jpg'%i)))
            assert ok and q.shape==p.shape==(1080,1920,3)
            d=cv2.absdiff(q,p)
            value=float(d.mean())
            assert len(samples[i]['poses'])==(2 if pair else 1)
            for k,pose in enumerate(samples[i]['poses']):
                u,v=pose['uv']
                if pair:
                    if 'zoom' in cut:
                        z=cut['zoom']
                        u=.5+(u-.5)*2*z
                        v=((v-.5)*1080+np.floor(459/z))*z/920.
                    x,y=round(960*(k+u)),round(155+920*v)
                    value=max(value,float(d[155:1075,k*960:(k+1)*960].mean()))
                else:
                    x=round(960+(u-.5)*1920*cut.get('zoom',1))
                    y=round(540+(v-.5)*1080*cut.get('zoom',1))
                assert .015<u<.985 and .015<v<.985,(k,i,u,v)
                radius=65 if mode=='tactic' else 125
                roi=d[max(0,y-radius):y+radius,max(0,x-radius):x+radius]
                assert roi.size>0
                value=max(value,float(roi.mean()))
            diffs.append(value)
            if i>cut['start']:moving.append(float(cv2.absdiff(q[270:900,320:1600],prev).mean()))
            prev=q[270:900,320:1600].copy()
        cut['peakMovement']=max(moving)
        assert cut['peakMovement']>.005
    assert len(diffs)==n and not cap.read()[0]
    cap.release()
    summary=dict(sha=sha(file),frames=n,worstFrame=int(np.argmax(diffs)),worst=max(diffs),cuts=cuts)
    print(mode,summary['frames'],summary['worstFrame'],summary['worst'],flush=True)
    assert max(diffs)<6.
    return summary

def media(root,out,old,refined=False):
    b=load(root/'action/model.json')
    src=old/'Trident15.glb'
    file=out/'Trident16.glb'
    assert b['source']==sha(src) and b['sha']==sha(file)
    models=[GLB(src),GLB(file)]
    result=load(root/'media.json') if refined else dict(sha=b['sha'],browser=surface(root,out,'Trident16'),toggles=switch(root,models,b['rawTip']))
    print(result['toggles'],flush=True)
    for mode,name,n in [('pair','Compare',678),('attack','Attack',829),('tactic','Tactics',741)]:
        if refined and mode=='pair':
            assert result[mode]['sha']==sha(out/'Compare.mp4')
            continue
        d=root/'refined' if refined else root
        assert load(d/mode/(mode+'.json'))['sha']==b['sha']
        result[mode]=movie(d/mode,(d if refined else out)/(name+'.mp4'),n,mode,models,b['rawTip'])
    dump((root/'refined' if refined else root)/'media.json',result)

def seal(root,out):
    inputs=load(root/'action/motion.json')
    media=load((root/'refined' if (root/'refined/media.json').is_file() else root)/'media.json')
    blend=load(root/'read/verified.json')
    names=['Trident16.glb','Trident16.blend','index.html','Attack.mp4','Tactics.mp4','Compare.mp4',
           'Windup.png','Contact.png','Recoil.png','Readme.txt']
    manifest={k:sha(out/k) for k in names}
    assert manifest[names[0]]==inputs['sha']==media['sha']==blend['sha']==media['browser']['sha']
    assert manifest[names[1]]==blend['blender']['sha'] and blend['blender']['peakMM']<.005
    assert inputs['poses']==177 and inputs['all']==1427 and inputs['injected']>0
    assert inputs['tipMM']<.001 and inputs['needleErrorMM']<.0001 and not any(inputs['selfCheck'].values())
    assert all(v==177 for v in inputs['joins'].values())
    for i,k in enumerate(['attack','tactic','pair']):assert media[k]['sha']==manifest[names[i+3]]
    for i,f in enumerate(['pair1.png','phase56.png','phase61.png']):assert sha(root/'sheet'/f)==manifest[names[i+6]]
    assert sha(HERE/'Readme.txt')==manifest['Readme.txt']
    zpath=out/'Trident16.zip'
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name in names:z.write(out/name,name)
    with zipfile.ZipFile(zpath) as z:
        assert z.namelist()==names and z.testzip() is None
        for name in names:assert hashlib.sha256(z.read(name)).hexdigest()==manifest[name]
    manifest[zpath.name]=sha(zpath)
    dump(root/'verified.json',manifest)
    print(len(names),zpath.stat().st_size,manifest[zpath.name])
if __name__=='__main__':
    cv2.setNumThreads(1)
    if sys.argv[1]=='refined':media(*map(Path,sys.argv[2:]),refined=True)
    else:dict(media=media,seal=seal)[sys.argv[1]](*map(Path,sys.argv[2:]))
