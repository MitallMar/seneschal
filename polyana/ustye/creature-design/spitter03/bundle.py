"""One selected layout, no comparison UI. Validate the standalone B+ project."""
import sys,json,hashlib,zipfile,shutil
import cv2 as cv,numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PLUS=HERE.parent/'spitterplus01'
FLOW=HERE.parent/'anemone01'
sys.path[:0]=[str(PLUS),str(FLOW)]
from pack import engine,load,save,h,frame,camera,write_launcher
def master(root):
    ref=root.parent/'Anemone01/Drift'
    assert h(ref/'Spitter.glb')==load(FLOW/'checks.json')['files']['Spitter.glb']
    report={}
    for key in ('Game','Full'):
        folder=root/key
        lab=folder/'lab'
        src=ref/'lab'
        base=load(src/'imported.json')
        current=load(lab/'imported.json')
        assert base['bones']==current['bones'] and base['meshes']==current['meshes']
        assert len(current['clips'])==8 and len(current['meshes'])==6
        names={'Idle':'Anemone','Watch':'Attend'}
        for name,c in current['clips'].items():
            assert base['clips'][names.get(name,name)]==c
        for model in current['meshes']:assert all(model['maps'])
        for p in lab.glob('*.bin'):
            assert h(p)==h(src/(names.get(p.stem,p.stem)+'.bin')),p
        assert len(list(lab.glob('*.bin')))==14
        assert sum(c['ticks']+1 for c in current['clips'].values())==2438
        paths=json.loads(next(l.split('SENESCHAL_PATHS ')[1]for l in (root/(key+'-paths.log')).read_text('utf8').splitlines()if l.startswith('SENESCHAL_PATHS ')))
        assert paths['total']==0 and not paths['manual'] and not paths['missing']
        report[key]=dict(glb=h(folder/'Spitter.glb'),source=h(folder/'Spitter.blend'),poses=2438,
               source_clips=names,matched_meshes=6,matched_clips=8)
    for f in ['curves.json','Markers.json','glb.json']:assert h(root/'Game'/f)==h(root/'Full'/f)
    return report
def bundle(root):
    src=root.parent/'Anemone01/Input/Spitter01/v02/Stage.zip'
    assert h(src)=='baddd76640e3c7002f0f7965c7163683aca8e96361afcc1e17dacf09d57f8bfd'
    guide=(PLUS/'INSTALL.md').read_text('utf8').replace('spitter02','spitter03').replace('1 — покой, 2 — осмотр','1 — покой «Актиния» (18 с), 2 — осмотр (5 с)')
    (root/'README.md').write_text(guide,'utf8')
    with zipfile.ZipFile(src) as z,zipfile.ZipFile(root/'Stage.zip','x',zipfile.ZIP_DEFLATED) as out:
        for name in z.namelist():
            if name=='Spitter/Spitter.glb':out.write(root/'Game/Spitter.glb',name)
            elif name=='README.md':out.write(root/'README.md',name)
            elif name=='Markers.json':out.write(root/'Game/Markers.json',name)
            elif name=='project.godot':out.writestr(name,z.read(name).decode().replace('Плевун · Б+ · 1К','Плевун · Актиния · Б+ 1К'))
            else:out.writestr(name,z.read(name))
def test(root,exe,src,tag):
    folder=root/tag
    stage=folder/'stage'
    stage.mkdir(exist_ok=False,parents=True)
    (folder/'tmp').mkdir()
    with zipfile.ZipFile(src) as z:
        assert not z.testzip() and all((stage/name).resolve().is_relative_to(stage.resolve()) for name in z.namelist())
        z.extractall(stage)
    assert h(stage/'Spitter/Spitter.glb')==h(root/'Game/Spitter.glb')
    assert load(stage/'Markers.json')==load(root/'Game/Markers.json')
    print(engine(exe,folder,'init',['--headless','--import']),flush=True)
    proof=(PLUS/'proof.gd').read_text('utf8').replace('morphs!=10 or anim.get_track_count()!=40','morphs!=20 or anim.get_track_count()!=50').replace('1628','2438')
    (stage/'proof.gd').write_text(proof,'utf8')
    engine(exe,folder,'motion',['--headless','--quit-after','300','--script','res://proof.gd','--',(folder/'weights.json').as_posix()],'MATERIAL OK')
    ref=root/'Game/lab'
    data=load(ref/'imported.json')
    order=[(m['name'],k)for m in data['meshes']for k in m['keys']]
    poses={c:np.fromfile(ref/(c+'.bin'),'<f').reshape(-1,140)[:,120:]for c in data['clips']}
    rows=load(folder/'weights.json')
    err=0
    assert len({(n,t)for n,t,_ in rows})==2438
    for name,t,states in rows:
        assert set(states)=={'Bellows_L','Bellows_R'}
        for side,value in states.items():
            f,g,e,r=[poses[name][t,order.index((side,key))]for key in ('Inflate','Gather','Empty','Unfold')]
            err=max(err,float(np.max(abs(np.array(value)-[f,.54*g+e+.32*r]))))
    assert err<1e-6
    engine(exe,folder,'ui',['--windowed','--single-window','--position','-3800,-2400','--resolution','1280x800',
           '--quit-after','600','--script','res://test_ui.gd'],'CONTROLS OK')
    write_launcher(exe,folder)
    print(tag,'MATERIAL OK',len(rows),err,'CONTROLS OK')
    return dict(imported=2438,materials=err,independent=True,ui=True)
def cameras(root,exe):
    folder=root/'Ready'
    stage=folder/'stage'
    reference=root.parent/'Anemone01/Drift'
    shutil.copyfile(reference/'Play/stage/record.gd',stage/'record.gd')
    result={}
    for angle,res in [('Body','768x808'),('Face','672x512'),('Game','512x448')]:
        dest=folder/angle
        dest.mkdir()
        original=reference/'Full'/angle
        jobs=load(original/'jobs.json')
        copy=[]
        for clip,source,ticks in [('Idle','Anemone',[0,65,180,387,438,717,922,1079]),('Watch','Attend',[10,77,168,292])]:
            job=next(j for j in jobs if j['clip']==source)
            copy.append(dict(job,id=source,clip=clip,ticks=ticks))
        save(dest/'jobs.json',copy)
        engine(exe,folder,angle,['--windowed','--single-window','--position','-3800,-2400','--resolution',res,
           '--disable-vsync','--quit-after','600','--script','res://record.gd','--',dest.as_posix()],'CAPTURE OK 12')
        errors=[]
        for pic in dest.glob('*.png'):
            p=original/pic.name
            a,b=frame.read(pic),frame.read(p)
            assert camera.compare(a,b)['same_pixel_map'] and a['frame']==b['frame']
            read=lambda f:cv.imdecode(np.fromfile(f,'u1'),-1)
            diff=cv.absdiff(read(pic),read(p))
            assert not diff[:,:,3].any() and diff.mean()<.012,(pic.name,diff.mean())
            errors.append(float(diff.mean()))
        assert len(errors)==12
        result[angle]=dict(frames=len(errors),max_mean=max(errors))
        print(angle,result[angle],flush=True)
    return result
if __name__=='__main__':
    root,exe=map(Path,sys.argv[1:3])
    if len(sys.argv)==3:
        report=master(root)
        bundle(root)
        report['stage']=test(root,exe,root/'Stage.zip','Ready')
        save(root/'technical.json',report)
    else:save(root/'visual.json',cameras(root,exe))
