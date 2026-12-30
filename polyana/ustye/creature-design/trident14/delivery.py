"""Verify every encoded frame and the independent offline player, then check the package."""
import sys,json,hashlib,zipfile
from pathlib import Path
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'trident10'))
from verify import surface,movie,sha,dump,load

def media(root,out):
    cv2.setNumThreads(1)
    report=dict(browser=surface(root,out,'Trident14'),
                flight=movie(root/'film',out/'Trident14.mp4',1486),
                tactics=movie(root/'tactic',out/'Tactics.mp4',562))
    # No changes to the tactical placement after capture. Compare fresh decoded stills too.
    for s in report['tactics']['cuts']:
        assert s['cam'] in ('tact16','tact32')
    dump(root/'media.json',report)

def seal(root,out):
    check=load(root.parent/'reopen/verified.json')
    proof=load(root/'native/difference.json')
    report=load(root/'media.json')
    files=['Trident14.glb','Trident14.blend','index.html','Trident14.mp4','Tactics.mp4',
           'Comparison.png','Preview.png','Strike.png','Blender.png','Readme.txt']
    manifest={k:sha(out/k) for k in files}
    assert manifest[files[0]]==check['sha']==proof['sha']==report['browser']['sha']
    assert manifest[files[1]]==check['blender']['sha']
    assert manifest[files[2]]==sha(root.parent/'final.html')
    assert manifest[files[3]]==report['flight']['sha'] and manifest[files[4]]==report['tactics']['sha']
    assert manifest['Blender.png']==sha(root/'independent/Blender.png')
    for f in ['Preview.png','Strike.png']:assert manifest[f]==sha(root/'sheet'/f)
    assert len(proof['measure'])==8 and all(v['mae']<1.5 and v['alphaDelta']==0 for v in proof['measure'].values())
    assert len(load(root/'sheet/cuts.json'))==7 and all(s['worst'][0]<.95 for s in load(root/'sheet/cuts.json'))
    assert np.array_equal(cv2.imread(str(out/'Preview.png')),cv2.imread(str(root/'sheet/Preview.png')))
    assert cv2.imread(str(out/'Comparison.png')).shape[:2]==(1980,2200)
    zpath=out/'Trident14.zip'
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name in files:z.write(out/name,name)
    with zipfile.ZipFile(zpath) as z:
        assert z.namelist()==files and z.testzip() is None
        for name in files:assert hashlib.sha256(z.read(name)).hexdigest()==manifest[name]
    manifest[zpath.name]=sha(zpath)
    dump(root/'verified.json',manifest)
    print(len(files),'files',zpath.stat().st_size,manifest[zpath.name])
if __name__=='__main__':
    dict(media=media,seal=seal)[sys.argv[1]](*map(Path,sys.argv[2:4]))
