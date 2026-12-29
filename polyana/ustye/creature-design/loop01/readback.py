"""Private Workshop01 import and CPU skin read-back in Godot 4.8 (Dummy sound)."""
from pathlib import Path
import sys,shutil,json,hashlib,time,os
import numpy as np
from scipy.spatial import cKDTree
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'workshop'))
sys.path.insert(0,str(HERE))
from engine import engine
from spine import CLIPS,RATE
def ingest(exe,out):
    base=out.parent
    stage=out/'stage';stage.mkdir(parents=True,exist_ok=False)
    (out/'tmp').mkdir()
    shutil.copyfile(base/'Petlya.glb',stage/'Petlya.glb')
    shutil.copyfile(HERE.parents[1]/'workshop/project.godot',stage/'project.godot')
    shutil.copyfile(HERE/'readback.gd',stage/'readback.gd')
    version=engine(exe,out,'import',['--headless','--import'])
    cfg=stage/'Petlya.glb.import'
    rules=cfg.read_text('utf8')
    assert rules.count('_subresources={}')==1
    rules=rules.replace('_subresources={}','_subresources={\n"nodes": {\n"PATH:AnimationPlayer": {\n"optimizer/enabled": false\n}\n}\n}')
    for k,v in (('animation/fps','60'),('meshes/force_disable_compression','true'),('meshes/generate_lods','false'),('animation/remove_immutable_tracks','false')):
        import re
        rules=re.sub('^'+k+'=.*$',k+'='+v,rules,flags=re.MULTILINE)
    cfg.write_text(rules,encoding='utf8')
    old=int(time.time())-60
    os.utime(cfg,(old,old));os.utime(stage/'Petlya.glb',(old,old))
    engine(exe,out,'preserve',['--headless','--import'])
    return version

def read(exe,out):
    engine(exe,out,'sample',['--headless','--script','res://readback.gd','--',out.as_posix()],'READBACK OK')

def compare(out, *, vertex_colors=True):
    base=out.parent
    info=json.loads((out/'imported.json').read_text('utf8'))
    print(info,flush=True)
    assert set(CLIPS)==set(info['clips'])
    assert info['albedo'] and info['normal'] and info['vertex_colors']==vertex_colors
    assert info['triangles']==json.loads((base/'build.json').read_text())['triangles']
    size=info['vertices'];n=info['weights']
    with (out/'binding.bin').open('rb') as f:
        v=np.fromfile(f,'<f4',size*3).reshape(size,3)
        ji=np.fromfile(f,'<i4',n).reshape(size,-1)
        w=np.fromfile(f,'<f4',n).reshape(size,-1)
        assert not f.read(1)
    assert np.abs(w.sum(1)-1.).max()<.0001
    v=np.column_stack((v,np.ones(len(v),'f')))
    report={}
    for clip,count in CLIPS.items():
        ticks=info['clips'][clip][0]
        assert ticks==2*count+1
        a=np.fromfile(out/(clip+'.bin'),'<f4').reshape(ticks,info['bones'],4,3)
        worst=0.;worst_frame=0;worst_idx=0;mins=[];diff=[];anchors=[];match=None
        first=None
        for i,m in enumerate(a):
            p=np.zeros((size,3),dtype='f')
            for j in range(ji.shape[1]):
                ix=w[:,j]>0
                p[ix]+=w[ix,j,None]*np.einsum('ij,ijk->ik',v[ix],m[ji[ix,j]])
            assert np.isfinite(p).all()
            xyz=p[:,[0,2,1]]*[1.,-1.,1.]
            if match is None:
                first=xyz
                rest=np.load(base/'surfaces'/(clip+'_000.npy'))
                dis,match=cKDTree(rest).query(xyz)
                assert dis.max()<.0003,dis.max()
                assert len(set(match.tolist()))>=.998*len(rest)
                heel=match>=json.loads((base/'parts.json').read_text())['pad'][0]
            mins.append(float(xyz[:,2].min()))
            anchors.append(float(np.linalg.norm(xyz[heel]-first[heel],axis=1).max()))
            if i%12==0:
                target=np.load(base/'surfaces'/f'{clip}_{i//2:03}.npy')
                dist=np.linalg.norm(xyz-target[match],axis=1)
                diff.append(float(dist.max()))
                if diff[-1]>worst: worst=diff[-1];worst_frame=i;worst_idx=int(match[dist.argmax()])
        report[clip]=dict(ticks=ticks,comparisons=len(diff),lowest_m=min(mins),lowest_tick=int(np.argmin(mins)),
            peak_diff_m=worst,peak_tick=worst_frame,peak_vertex=worst_idx,max_anchor_shift_m=max(anchors),
            seam_m=float(np.linalg.norm(xyz-first,axis=1).max()))
        print(clip,report[clip],flush=True)
    data={'file':hashlib.sha256((base/'Petlya.glb').read_bytes()).hexdigest(),'import':info,
        'godot':(out/'import.out').read_text('utf8').splitlines()[0],'actions':report}
    (out/'checked.json').write_text(json.dumps(data,indent=2))
    for key,test in report.items():
        assert test['peak_diff_m']<.0005 and test['lowest_m']>=0 and test['seam_m']<.0001 and test['max_anchor_shift_m']<.0001,key
if __name__=='__main__':
    exe=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
    mode=sys.argv[3] if len(sys.argv)>3 else 'all'
    if mode=='all':ingest(exe,out)
    if mode in ['all','read']:read(exe,out)
    compare(out)
