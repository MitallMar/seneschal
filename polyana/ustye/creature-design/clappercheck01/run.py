"""Read the locked DI-0017 GLB, inspect winding and make a fixed-camera control."""
import sys,json,hashlib,shutil,time,os,re
from pathlib import Path
import cv2 as cv,numpy as np
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[2]/'tools/capture01'
sys.path[:0]=[str(HERE.parents[1]/'workshop'),str(TOOLS),str(HERE.parent/'spitterlook01')]
from engine import engine
import frame,camera
from mesh import read,view
def inspect(p):
    g,b=read(p)
    assert 'TEXCOORD_0' not in g['meshes'][0]['primitives'][0]['attributes']
    v=np.frombuffer(view(g,b,0),'<f').reshape(-1,3).astype(float)
    t=np.frombuffer(view(g,b,5),'<u2').reshape(-1,3)
    skin=np.frombuffer(view(g,b,3),'u1').reshape(-1,4)
    pts,idx=np.unique(v,axis=0,return_inverse=True)
    f=idx.flatten()[t]
    r=f.ravel();u=np.roll(f,-1,1).ravel()
    num,l=connected_components(coo_matrix((np.ones(len(r)),(r,u)),shape=(len(pts),)*2),directed=False)
    assert num==41 and len(set(zip(r,u)))==len(r) and set(zip(r,u))==set(zip(u,r))
    a,b,c=v[t].transpose(1,0,2)
    vol=(a*np.cross(b-a,c-a)).sum(axis=1)/6
    neg=[]
    for i in range(num):
        mask=l[f[:,0]]==i
        if vol[mask].sum()<0:
            assert mask.sum()==704
            neg.append([int(skin[t[mask][0,0],0]),float(vol[mask].sum())])
    assert sorted(k for k,_ in neg)==list(range(1,6))
    print('GLB',sorted(neg),flush=True)
    return sorted(neg)
def setup(src,out,exe):
    assert hashlib.sha256(src.read_bytes()).hexdigest()=='0683e98d75e6e92b9798d2a3d507e98ea29b4ffb8cc134545359d0170f02be6a'
    neg=inspect(src)
    (out/'winding.json').write_text(json.dumps(neg))
    stage=out/'stage';stage.mkdir()
    (out/'tmp').mkdir()
    shutil.copyfile(src,stage/'M6.glb')
    shutil.copyfile(HERE.parents[1]/'workshop/project.godot',stage/'project.godot')
    print(engine(exe,out,'init',['--headless','--import']),flush=True)
    cfg=stage/'M6.glb.import'
    txt=cfg.read_text('utf8').replace('_subresources={}','_subresources={\n"nodes": {\n"PATH:AnimationPlayer": {\n"optimizer/enabled": false\n}\n}\n}')
    for k,value in [('animation/fps','30'),('meshes/force_disable_compression','true'),('meshes/generate_lods','false'),('animation/remove_immutable_tracks','false')]:
        txt,n=re.subn('^'+k+'=.*$',k+'='+value,txt,flags=re.MULTILINE)
        assert n==1
    cfg.write_text(txt,'utf8')
    for p in (cfg,stage/'M6.glb'):os.utime(p,(time.time()-50,)*2)
    engine(exe,out,'precise',['--headless','--import'])
def show(out,exe,tag):
    folder=out/tag;folder.mkdir()
    for f in (HERE/'check.gd',TOOLS/'godot_capture.gd'):shutil.copyfile(f,out/'stage'/f.name)
    print(engine(exe,out,tag,['--windowed','--single-window','--position','-3800,-2400','--resolution','688x616',
       '--disable-vsync','--quit-after','600','--script','res://check.gd','--',folder.as_posix()],'CHECK OK'))
    report=json.loads((folder/'check.json').read_text('utf8'))
    assert np.allclose(sorted(report['volumes']),sorted(v for k,v in json.loads((out/'winding.json').read_text())),atol=.000001)
    readpic=lambda p:cv.imdecode(np.fromfile(p,'u1'),-1)
    control=[]
    for i in [0,15,27,30,33,45,75,90]:
        pics=[folder/('%s-%02d.png'%(k,i))for k in ('import','before','after')]
        ref=frame.read(pics[0])
        for p in pics[1:]:
            b=frame.read(p)
            assert camera.compare(ref,b)['same_pixel_map'] and ref['conditions']==b['conditions'] and ref['frame']==b['frame']
        original,source,flipped=map(readpic,pics)
        delta=cv.absdiff(original,source)
        control.append([i,float(delta.mean()),int(delta.max()),float(cv.absdiff(source,flipped).mean())])
    print(control)
    assert all(r[1]<.02 and r[3]>1. for r in control)
    report['control']=control
    (folder/'summary.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
    src,out,exe=map(Path,sys.argv[1:4])
    if not (out/'stage').exists():setup(src,out,exe)
    show(out,exe,sys.argv[4])